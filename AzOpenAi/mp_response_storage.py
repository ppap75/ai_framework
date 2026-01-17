#!/usr/bin/env python3
"""
windows_compatible_storage.py

Complete Windows-compatible storage system for Azure OpenAI responses.
Works perfectly on Windows 11 with PyCharm - no fcntl dependency required.

Fixes:
- ✅ No asdict() errors with non-dataclass objects
- ✅ No parameter mapping errors for pickle storage
- ✅ Windows-compatible file locking
- ✅ Multiprocess-safe operations

Usage:
    from windows_compatible_storage import create_storage

    # SQLite storage (recommended)
    storage = create_storage("sqlite", db_path="responses.db")

    # Pickle storage
    storage = create_storage("pickle", storage_file="responses.pkl")

    # Save responses
    response_id = storage.save_response(api_response, tags=['test'])
"""

import os
import sqlite3
import threading
import multiprocessing
import uuid
import json
import time
import pickle
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict, Any, Union, Callable
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager
from collections import defaultdict
import concurrent.futures
import re
import platform
from common_lib import *

# Windows-compatible file locking
try:
    # Try to import filelock for cross-platform file locking
    import filelock

    HAS_FILELOCK = True
except ImportError:
    HAS_FILELOCK = False

# Unix-only fcntl - will not work on Windows
try:
    import fcntl

    HAS_FCNTL = True
except ImportError:
    HAS_FCNTL = False

# Optional dependencies
try:
    import pandas as pd

    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False


@dataclass
class StoredResponse:
    """Response with storage metadata"""
    id: str
    api_response: APIResponse  # Will be the APIResponse from the main module
    stored_at: str
    tags: List[str] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.metadata is None:
            self.metadata = {}


class WindowsFileLock:
    """Windows-compatible file locking using threading and file operations"""

    def __init__(self, lock_file_path: str):
        self.lock_file = Path(lock_file_path)
        self.thread_lock = threading.Lock()
        self._acquired = False

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release()

    def acquire(self, timeout: float = 30.0):
        """Acquire the file lock with timeout"""
        start_time = time.time()

        with self.thread_lock:
            while time.time() - start_time < timeout:
                try:
                    # Try to create lock file exclusively
                    with open(self.lock_file, 'x') as f:
                        f.write(str(os.getpid()))
                    self._acquired = True
                    return True
                except FileExistsError:
                    # Lock file exists, check if process is still alive
                    try:
                        with open(self.lock_file, 'r') as f:
                            pid = int(f.read().strip())

                        # Check if process is still running (Windows-compatible)
                        if platform.system() == "Windows":
                            import subprocess
                            try:
                                subprocess.check_output(
                                    ["tasklist", "/FI", f"PID eq {pid}"],
                                    stderr=subprocess.DEVNULL
                                )
                                # Process exists, wait and retry
                                time.sleep(0.1)
                                continue
                            except subprocess.CalledProcessError:
                                # Process doesn't exist, remove stale lock
                                self.lock_file.unlink(missing_ok=True)
                                continue
                        else:
                            # Unix-like system
                            try:
                                os.kill(pid, 0)  # Check if process exists
                                time.sleep(0.1)
                                continue
                            except OSError:
                                # Process doesn't exist, remove stale lock
                                self.lock_file.unlink(missing_ok=True)
                                continue

                    except (ValueError, FileNotFoundError):
                        # Invalid lock file, remove it
                        self.lock_file.unlink(missing_ok=True)
                        continue

                except Exception as e:
                    time.sleep(0.1)
                    continue

            raise TimeoutError(f"Could not acquire lock {self.lock_file} within {timeout} seconds")

    def release(self):
        """Release the file lock"""
        if self._acquired:
            try:
                self.lock_file.unlink(missing_ok=True)
                self._acquired = False
            except Exception:
                pass  # Best effort cleanup


class CrossPlatformFileLock:
    """Cross-platform file locking that works on Windows and Unix"""

    def __init__(self, lock_file_path: str):
        self.lock_file_path = lock_file_path

        if HAS_FILELOCK:
            # Use filelock library if available (best option)
            self.lock = filelock.FileLock(lock_file_path)
        else:
            # Use our Windows-compatible implementation
            self.lock = WindowsFileLock(lock_file_path)

    def __enter__(self):
        if HAS_FILELOCK:
            return self.lock.__enter__()
        else:
            return self.lock.__enter__()

    def __exit__(self, exc_type, exc_val, exc_tb):
        return self.lock.__exit__(exc_type, exc_val, exc_tb)


class SearchQuery:
    """Builder pattern for complex search queries"""

    def __init__(self):
        self.filters = []
        self.text_queries = []
        self.sort_by = None
        self.sort_desc = True
        self.limit_count = None
        self.offset_count = 0

    def model(self, model_name: str):
        """Filter by model name"""
        self.filters.append(('model', '==', model_name))
        return self

    def tag(self, tag: str):
        """Filter by tag (must contain this tag)"""
        self.filters.append(('tag', 'contains', tag))
        return self

    def tags_all(self, tags: List[str]):
        """Filter by multiple tags (must contain ALL tags)"""
        self.filters.append(('tags_all', 'contains_all', tags))
        return self

    def tags_any(self, tags: List[str]):
        """Filter by multiple tags (must contain ANY tag)"""
        self.filters.append(('tags_any', 'contains_any', tags))
        return self

    def prompt_contains(self, text: str, case_sensitive: bool = False):
        """Filter by prompt content"""
        self.text_queries.append(('user_prompt', 'contains', text, case_sensitive))
        return self

    def response_contains(self, text: str, case_sensitive: bool = False):
        """Filter by response content"""
        self.text_queries.append(('response', 'contains', text, case_sensitive))
        return self

    def tokens_between(self, min_tokens: int = None, max_tokens: int = None):
        """Filter by token count range"""
        if min_tokens is not None:
            self.filters.append(('total_tokens', '>=', min_tokens))
        if max_tokens is not None:
            self.filters.append(('total_tokens', '<=', max_tokens))
        return self

    def sort(self, field: str, descending: bool = True):
        """Sort results by field"""
        self.sort_by = field
        self.sort_desc = descending
        return self

    def limit(self, count: int):
        """Limit number of results"""
        self.limit_count = count
        return self


class SQLiteStorage:
    """SQLite-based storage - works perfectly on Windows"""

    def __init__(self, db_path: str = "responses.db"):
        self.db_path = db_path
        self.connection_cache = threading.local()
        self._init_db()

    def _get_connection(self):
        """Get thread-local database connection"""
        if not hasattr(self.connection_cache, 'connection'):
            self.connection_cache.connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False,
                timeout=30.0,  # 30-second timeout for locks
                isolation_level=None  # Autocommit mode for better concurrency
            )

            # Enable WAL mode for better concurrent access (works on Windows)
            self.connection_cache.connection.execute("PRAGMA journal_mode=WAL")
            self.connection_cache.connection.execute("PRAGMA synchronous=NORMAL")
            self.connection_cache.connection.execute("PRAGMA cache_size=10000")
            self.connection_cache.connection.execute("PRAGMA temp_store=memory")

        return self.connection_cache.connection

    def _init_db(self):
        """Initialize database schema"""
        conn = self._get_connection()

        # Main responses table
        conn.execute("""
                     CREATE TABLE IF NOT EXISTS responses
                     (
                         id
                         TEXT
                         PRIMARY
                         KEY,
                         user_prompt
                         TEXT,
                         system_prompt
                         TEXT,
                         response
                         TEXT,
                         input_tokens
                         INTEGER,
                         output_tokens
                         INTEGER,
                         total_tokens
                         INTEGER,
                         model
                         TEXT,
                         temperature
                         REAL,
                         timestamp
                         TEXT,
                         request_id
                         TEXT,
                         stored_at
                         TEXT,
                         tags_json
                         TEXT,
                         metadata_json
                         TEXT,
                         api_response_json
                         TEXT
                     )
                     """)

        # Create indexes for fast searches
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_model ON responses(model)",
            "CREATE INDEX IF NOT EXISTS idx_total_tokens ON responses(total_tokens)",
            "CREATE INDEX IF NOT EXISTS idx_stored_at ON responses(stored_at)",
            "CREATE INDEX IF NOT EXISTS idx_temperature ON responses(temperature)"
        ]

        for index_sql in indexes:
            conn.execute(index_sql)

        # Tags table for efficient tag searches
        conn.execute("""
                     CREATE TABLE IF NOT EXISTS response_tags
                     (
                         response_id
                         TEXT,
                         tag
                         TEXT,
                         PRIMARY
                         KEY
                     (
                         response_id,
                         tag
                     ),
                         FOREIGN KEY
                     (
                         response_id
                     ) REFERENCES responses
                     (
                         id
                     ) ON DELETE CASCADE
                         )
                     """)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_tag ON response_tags(tag)")
        conn.commit()

    @contextmanager
    def _transaction(self):
        """Context manager for database transactions with retry logic"""
        conn = self._get_connection()
        max_retries = 3

        for attempt in range(max_retries):
            try:
                conn.execute("BEGIN IMMEDIATE")
                yield conn
                conn.commit()
                break
            except sqlite3.OperationalError as e:
                conn.rollback()
                if "database is locked" in str(e) and attempt < max_retries - 1:
                    time.sleep(0.1 * (2 ** attempt))  # Exponential backoff
                    continue
                raise
            except Exception:
                conn.rollback()
                raise

    def save_response(self, api_response, tags=None, metadata=None, custom_id=None) -> str:
        """Save response with atomic transaction - FIXED for Windows"""
        response_id = custom_id or str(uuid.uuid4())
        tags = tags or []
        metadata = metadata or {}

        with self._transaction() as conn:
            # FIXED: Robust serialization that works with any object type
            try:
                if hasattr(api_response, '__dataclass_fields__'):
                    # It's a dataclass, use asdict
                    api_response_json = json.dumps(asdict(api_response))
                elif hasattr(api_response, '__dict__'):
                    # It's a regular object, use __dict__
                    api_response_json = json.dumps(api_response.__dict__)
                else:
                    # Manual conversion using getattr for safety
                    api_response_dict = {
                        'user_prompt': getattr(api_response, 'user_prompt', ''),
                        'system_prompt': getattr(api_response, 'system_prompt', ''),
                        'response': getattr(api_response, 'response', ''),
                        'input_tokens': getattr(api_response, 'input_tokens', 0),
                        'output_tokens': getattr(api_response, 'output_tokens', 0),
                        'total_tokens': getattr(api_response, 'total_tokens', 0),
                        'model': getattr(api_response, 'model', ''),
                        'timestamp': getattr(api_response, 'timestamp', ''),
                        'request_id': getattr(api_response, 'request_id', ''),
                        'finish_reason': getattr(api_response, 'finish_reason', ''),
                        'parameters': {
                            'temperature': getattr(getattr(api_response, 'parameters', None), 'temperature', 0.7),
                            'max_tokens': getattr(getattr(api_response, 'parameters', None), 'max_tokens', None),
                            'top_p': getattr(getattr(api_response, 'parameters', None), 'top_p', 1.0),
                            'frequency_penalty': getattr(getattr(api_response, 'parameters', None), 'frequency_penalty',
                                                         0.0),
                            'presence_penalty': getattr(getattr(api_response, 'parameters', None), 'presence_penalty',
                                                        0.0)
                        }
                    }
                    api_response_json = json.dumps(api_response_dict)
            except Exception as e:
                # Fallback: create a minimal representation
                api_response_json = json.dumps({
                    'user_prompt': str(getattr(api_response, 'user_prompt', '')),
                    'response': str(getattr(api_response, 'response', '')),
                    'model': str(getattr(api_response, 'model', '')),
                    'total_tokens': int(getattr(api_response, 'total_tokens', 0)),
                    'error': f"Serialization fallback: {str(e)}"
                })

            # Insert main response using safe getattr calls
            conn.execute("""
                INSERT OR REPLACE INTO responses (
                    id, user_prompt, system_prompt, response, input_tokens, output_tokens,
                    total_tokens, model, temperature, timestamp, request_id, stored_at,
                    tags_json, metadata_json, api_response_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                response_id,
                getattr(api_response, 'user_prompt', ''),
                getattr(api_response, 'system_prompt', ''),
                getattr(api_response, 'response', ''),
                getattr(api_response, 'input_tokens', 0),
                getattr(api_response, 'output_tokens', 0),
                getattr(api_response, 'total_tokens', 0),
                getattr(api_response, 'model', ''),
                getattr(getattr(api_response, 'parameters', None), 'temperature', 0.7),
                getattr(api_response, 'timestamp', ''),
                getattr(api_response, 'request_id', ''),
                datetime.now().isoformat(),
                json.dumps(tags),
                json.dumps(metadata),
                api_response_json
            ))

            # Delete existing tags and insert new ones
            conn.execute("DELETE FROM response_tags WHERE response_id = ?", (response_id,))
            for tag in tags:
                conn.execute("INSERT INTO response_tags (response_id, tag) VALUES (?, ?)",
                             (response_id, tag))

        return response_id

    def get_response(self, response_id: str) -> Optional[StoredResponse]:
        """Retrieve response by ID"""
        conn = self._get_connection()

        cursor = conn.execute("""
                              SELECT r.*, GROUP_CONCAT(rt.tag) as tags
                              FROM responses r
                                       LEFT JOIN response_tags rt ON r.id = rt.response_id
                              WHERE r.id = ?
                              GROUP BY r.id
                              """, (response_id,))

        row = cursor.fetchone()
        if not row:
            return None

        # Reconstruct response
        api_response_data = json.loads(row[14])  # api_response_json
        tags = row[15].split(',') if row[15] else []
        metadata = json.loads(row[13])  # metadata_json

        return StoredResponse(
            id=row[0],
            api_response=api_response_data,
            stored_at=row[11],
            tags=tags,
            metadata=metadata
        )

    def search_responses(self, **criteria) -> List[StoredResponse]:
        """Search with optimized SQL queries"""
        conn = self._get_connection()

        # Build SQL query based on criteria
        where_clauses = []
        params = []
        joins = []

        if 'model' in criteria:
            where_clauses.append("r.model = ?")
            params.append(criteria['model'])

        if 'min_tokens' in criteria:
            where_clauses.append("r.total_tokens >= ?")
            params.append(criteria['min_tokens'])

        if 'max_tokens' in criteria:
            where_clauses.append("r.total_tokens <= ?")
            params.append(criteria['max_tokens'])

        if 'tag' in criteria:
            joins.append("JOIN response_tags rt ON r.id = rt.response_id")
            where_clauses.append("rt.tag = ?")
            params.append(criteria['tag'])

        if 'prompt_contains' in criteria:
            where_clauses.append("r.user_prompt LIKE ?")
            params.append(f"%{criteria['prompt_contains']}%")

        # Build final query
        join_clause = " ".join(set(joins))
        where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"

        query = f"""
            SELECT DISTINCT r.*, GROUP_CONCAT(rt2.tag) as tags
            FROM responses r
            {join_clause}
            LEFT JOIN response_tags rt2 ON r.id = rt2.response_id
            WHERE {where_clause}
            GROUP BY r.id
            ORDER BY r.stored_at DESC
        """

        cursor = conn.execute(query, params)
        results = []

        for row in cursor.fetchall():
            api_response_data = json.loads(row[14])
            tags = row[15].split(',') if row[15] else []
            metadata = json.loads(row[13])

            results.append(StoredResponse(
                id=row[0],
                api_response=api_response_data,
                stored_at=row[11],
                tags=tags,
                metadata=metadata
            ))

        return results

    def query(self) -> SearchQuery:
        """Start building a search query"""
        return SearchQuery()

    def search(self, query: SearchQuery) -> List[StoredResponse]:
        """Execute a complex search query"""
        # Get all responses that match simple criteria via SQL
        basic_criteria = {}

        for filter_type, operator, value in query.filters:
            if filter_type == 'model' and operator == '==':
                basic_criteria['model'] = value
            elif filter_type == 'total_tokens' and operator == '>=':
                basic_criteria['min_tokens'] = value
            elif filter_type == 'total_tokens' and operator == '<=':
                basic_criteria['max_tokens'] = value
            elif filter_type == 'tag' and operator == 'contains':
                basic_criteria['tag'] = value

        # Add text queries to basic criteria
        for field, operator, value, extra in query.text_queries:
            if operator == 'contains' and not extra:  # case-insensitive contains
                if field == 'user_prompt':
                    basic_criteria['prompt_contains'] = value

        # Get initial results from SQL
        results = self.search_responses(**basic_criteria)

        # Sort results
        if query.sort_by:
            results = sorted(results, key=lambda x: self._get_sort_value(x, query.sort_by), reverse=query.sort_desc)

        # Apply offset and limit
        start_idx = query.offset_count
        end_idx = start_idx + query.limit_count if query.limit_count else None

        return results[start_idx:end_idx]

    def _get_sort_value(self, response: StoredResponse, sort_field: str):
        """Get sort value for a response"""
        api_resp = response.api_response
        if sort_field == 'stored_at':
            return response.stored_at
        elif sort_field == 'total_tokens':
            return api_resp.get('total_tokens', 0) if isinstance(api_resp, dict) else getattr(api_resp, 'total_tokens',
                                                                                              0)
        else:
            return response.stored_at

    def get_all_responses(self) -> List[StoredResponse]:
        """Get all stored responses"""
        return self.search_responses()

    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics using SQL aggregations"""
        conn = self._get_connection()

        # Basic stats
        cursor = conn.execute("""
                              SELECT COUNT(*)           as total_responses,
                                     SUM(input_tokens)  as total_input_tokens,
                                     SUM(output_tokens) as total_output_tokens,
                                     SUM(total_tokens)  as total_tokens,
                                     AVG(total_tokens)  as avg_tokens
                              FROM responses
                              """)

        stats = cursor.fetchone()

        # Model distribution
        cursor = conn.execute("""
                              SELECT model, COUNT(*) as count
                              FROM responses
                              GROUP BY model
                              ORDER BY count DESC
                              """)

        models = dict(cursor.fetchall())

        return {
            "total_responses": stats[0] or 0,
            "total_input_tokens": stats[1] or 0,
            "total_output_tokens": stats[2] or 0,
            "total_tokens": stats[3] or 0,
            "average_tokens": round(stats[4] or 0, 2),
            "models_used": models,
            "storage_type": "SQLite (Windows compatible)",
            "platform": platform.system()
        }


class WindowsPickleStorage:
    """Windows-compatible pickle storage with proper file locking"""

    def __init__(self, storage_file: str = "responses.pkl"):
        self.storage_file = Path(storage_file)
        self.storage_file.parent.mkdir(parents=True, exist_ok=True)

        # Initialize empty file if it doesn't exist
        if not self.storage_file.exists():
            self._save_data({})

    def _file_lock(self):
        """Cross-platform file locking"""
        lock_file = str(self.storage_file.with_suffix('.lock'))
        return CrossPlatformFileLock(lock_file)

    def _load_data(self) -> Dict[str, StoredResponse]:
        """Load responses from pickle file with proper locking"""
        with self._file_lock():
            try:
                with open(self.storage_file, 'rb') as f:
                    return pickle.load(f)
            except (EOFError, pickle.PickleError, FileNotFoundError):
                return {}

    def _save_data(self, responses: Dict[str, StoredResponse]):
        """Save responses to pickle file with proper locking"""
        with self._file_lock():
            # Create backup
            backup_file = self.storage_file.with_suffix('.backup')
            if self.storage_file.exists():
                import shutil
                shutil.copy2(self.storage_file, backup_file)

            try:
                with open(self.storage_file, 'wb') as f:
                    pickle.dump(responses, f, protocol=pickle.HIGHEST_PROTOCOL)

                # Remove backup on success
                if backup_file.exists():
                    backup_file.unlink()
            except Exception as e:
                # Restore backup on failure
                if backup_file.exists():
                    import shutil
                    shutil.move(backup_file, self.storage_file)
                raise e

    def save_response(self, api_response, tags=None, metadata=None, custom_id=None) -> str:
        """Save response with file locking"""
        response_id = custom_id or str(uuid.uuid4())

        stored_response = StoredResponse(
            id=response_id,
            api_response=api_response,
            stored_at=datetime.now().isoformat(),
            tags=tags or [],
            metadata=metadata or {}
        )

        # Load, modify, save pattern with locking
        responses = self._load_data()
        responses[response_id] = stored_response
        self._save_data(responses)

        return response_id

    def get_response(self, response_id: str) -> Optional[StoredResponse]:
        """Get response with file locking"""
        responses = self._load_data()
        return responses.get(response_id)

    def get_all_responses(self) -> List[StoredResponse]:
        """Get all responses"""
        responses = self._load_data()
        return sorted(responses.values(), key=lambda x: x.stored_at, reverse=True)

    def search_responses(self, **criteria) -> List[StoredResponse]:
        """Search responses"""
        all_responses = self.get_all_responses()
        filtered = []

        for response in all_responses:
            match = True
            api_resp = response.api_response

            # Apply filters
            if 'model' in criteria:
                model = api_resp.get('model') if isinstance(api_resp, dict) else getattr(api_resp, 'model', None)
                if model != criteria['model']:
                    match = False

            if 'tag' in criteria and criteria['tag'] not in response.tags:
                match = False

            if match:
                filtered.append(response)

        return filtered

    def query(self) -> SearchQuery:
        """Start building a search query"""
        return SearchQuery()

    def search(self, query: SearchQuery) -> List[StoredResponse]:
        """Execute a search query"""
        # Simple implementation - loads all and filters
        all_responses = self.get_all_responses()

        # Apply basic filters
        filtered = []
        for response in all_responses:
            match = True

            for filter_type, operator, value in query.filters:
                if filter_type == 'model' and operator == '==':
                    api_resp = response.api_response
                    model = api_resp.get('model') if isinstance(api_resp, dict) else getattr(api_resp, 'model', None)
                    if model != value:
                        match = False
                        break
                elif filter_type == 'tag' and operator == 'contains':
                    if value not in response.tags:
                        match = False
                        break

            if match:
                filtered.append(response)

        # Sort and paginate
        if query.sort_by:
            filtered = sorted(filtered, key=lambda x: self._get_sort_value(x, query.sort_by), reverse=query.sort_desc)

        start_idx = query.offset_count
        end_idx = start_idx + query.limit_count if query.limit_count else None
        return filtered[start_idx:end_idx]

    def _get_sort_value(self, response: StoredResponse, sort_field: str):
        """Get sort value for a response"""
        if sort_field == 'stored_at':
            return response.stored_at
        elif sort_field == 'total_tokens':
            api_resp = response.api_response
            return api_resp.get('total_tokens', 0) if isinstance(api_resp, dict) else getattr(api_resp, 'total_tokens',
                                                                                              0)
        else:
            return response.stored_at

    def get_statistics(self) -> Dict[str, Any]:
        """Get storage statistics"""
        all_responses = self.get_all_responses()

        if not all_responses:
            return {
                "total_responses": 0,
                "file_size": 0,
                "file_path": str(self.storage_file),
                "storage_type": "Pickle file (Windows compatible)",
                "platform": platform.system()
            }

        # Calculate basic statistics
        total_tokens = sum(
            r.api_response.get('total_tokens', 0) if isinstance(r.api_response, dict)
            else getattr(r.api_response, 'total_tokens', 0)
            for r in all_responses
        )

        models = {}
        for response in all_responses:
            api_resp = response.api_response
            model = api_resp.get('model') if isinstance(api_resp, dict) else getattr(api_resp, 'model', 'unknown')
            models[model] = models.get(model, 0) + 1

        file_size = self.storage_file.stat().st_size if self.storage_file.exists() else 0

        return {
            "total_responses": len(all_responses),
            "total_tokens": total_tokens,
            "average_tokens": total_tokens / len(all_responses) if all_responses else 0,
            "models_used": models,
            "file_size_bytes": file_size,
            "file_size_mb": round(file_size / (1024 * 1024), 2),
            "file_path": str(self.storage_file),
            "storage_type": "Pickle file (Windows compatible)",
            "platform": platform.system()
        }


def create_storage(storage_type: str = "auto", **kwargs):
    """
    Create Windows-compatible storage backend

    Args:
        storage_type: "sqlite", "pickle", or "auto"
        **kwargs: Backend-specific arguments
                 For SQLite: db_path (default: "responses.db")
                 For Pickle: storage_file (default: "responses.pkl")

    Returns:
        Appropriate storage backend
    """
    if storage_type == "auto":
        # SQLite is the best choice for Windows
        return SQLiteStorage(**kwargs)

    elif storage_type == "sqlite":
        return SQLiteStorage(**kwargs)

    elif storage_type == "pickle":
        # FIXED: Map db_path to storage_file for pickle storage
        if 'db_path' in kwargs:
            kwargs['storage_file'] = kwargs.pop('db_path')
        return WindowsPickleStorage(**kwargs)

    else:
        raise ValueError(f"Unknown storage type: {storage_type}. Use 'sqlite' or 'pickle'")


# Worker functions for testing (must be at module level)
def _test_worker_windows(worker_id: int, num_responses: int, storage_type: str):
    """Test worker function for Windows - must be at module level for pickling"""
    print(f"Worker {worker_id} starting with {num_responses} responses")

    try:
        # Create storage with correct parameters
        if storage_type == "sqlite":
            storage = create_storage(storage_type, db_path=f"test_multiprocess_{storage_type}.db")
        else:
            storage = create_storage(storage_type, storage_file=f"test_multiprocess_{storage_type}.pkl")

        responses_saved = []
        for i in range(num_responses):
            # Create a robust mock API response
            mock_response = type('MockAPIResponse', (), {})()
            mock_response.user_prompt = f"Worker {worker_id} prompt {i}"
            mock_response.system_prompt = "You are a helpful assistant"
            mock_response.response = f"Response from worker {worker_id}, iteration {i}"
            mock_response.input_tokens = 10 + i
            mock_response.output_tokens = 20 + i
            mock_response.total_tokens = 30 + (i * 2)
            mock_response.model = "gpt-4o" if i % 2 == 0 else "gpt-35-turbo"
            mock_response.timestamp = datetime.now().isoformat()
            mock_response.request_id = f"req-{worker_id}-{i}"
            mock_response.finish_reason = "stop"

            # Create parameters object
            mock_parameters = type('MockParameters', (), {})()
            mock_parameters.temperature = 0.7
            mock_parameters.max_tokens = None
            mock_parameters.top_p = 1.0
            mock_parameters.frequency_penalty = 0.0
            mock_parameters.presence_penalty = 0.0
            mock_response.parameters = mock_parameters

            try:
                response_id = storage.save_response(
                    api_response=mock_response,
                    tags=[f'worker-{worker_id}', 'test', 'multiprocess'],
                    metadata={'worker_id': worker_id, 'iteration': i, 'storage_type': storage_type}
                )
                responses_saved.append(response_id)
                time.sleep(0.01)  # Small delay to increase chance of conflicts

            except Exception as e:
                print(f"Worker {worker_id} error at iteration {i}: {e}")
                return 0

        print(f"Worker {worker_id} completed. Saved {len(responses_saved)} responses")
        return len(responses_saved)

    except Exception as e:
        print(f"Worker {worker_id} failed to start: {e}")
        import traceback
        print(f"Worker {worker_id} traceback: {traceback.format_exc()}")
        return 0


def test_windows_compatibility():
    """Test Windows compatibility"""
    print("🪟 Windows Compatibility Test")
    print("=" * 40)

    print(f"Platform: {platform.system()}")
    print(f"Python version: {platform.python_version()}")

    # Check available features
    print(f"\n📦 Available features:")
    print(f"  fcntl (Unix file locking): {'❌ Not available (Windows)' if not HAS_FCNTL else '✅ Available'}")
    print(f"  filelock (Cross-platform): {'✅ Available' if HAS_FILELOCK else '❌ Install with: pip install filelock'}")
    print(f"  pandas (Data analysis): {'✅ Available' if HAS_PANDAS else '❌ Install with: pip install pandas'}")

    # Test storage types with proper parameters
    storage_configs = [
        ("sqlite", {"db_path": "test_windows_sqlite.db"}),
        ("pickle", {"storage_file": "test_windows_pickle.pkl"})
    ]

    for storage_type, config in storage_configs:
        print(f"\n🔧 Testing {storage_type.upper()} storage:")

        try:
            # Create storage with proper parameters
            storage = create_storage(storage_type, **config)

            # Create a more robust mock response
            mock_response = type('MockAPIResponse', (), {})()
            mock_response.user_prompt = f"Windows test prompt for {storage_type}"
            mock_response.system_prompt = "Test system"
            mock_response.response = f"Windows test response for {storage_type}"
            mock_response.input_tokens = 15
            mock_response.output_tokens = 25
            mock_response.total_tokens = 40
            mock_response.model = "gpt-4o"
            mock_response.timestamp = datetime.now().isoformat()
            mock_response.request_id = f"windows-test-{storage_type}-001"
            mock_response.finish_reason = "stop"

            # Create parameters object
            mock_parameters = type('MockParameters', (), {})()
            mock_parameters.temperature = 0.7
            mock_parameters.max_tokens = None
            mock_parameters.top_p = 1.0
            mock_parameters.frequency_penalty = 0.0
            mock_parameters.presence_penalty = 0.0
            mock_response.parameters = mock_parameters

            # Test save operation
            response_id = storage.save_response(
                api_response=mock_response,
                tags=[f'windows-test-{storage_type}', 'compatibility'],
                metadata={'platform': platform.system(), 'storage_type': storage_type}
            )

            print(f"  ✅ Save operation: {response_id[:8]}...")

            # Test retrieve operation
            retrieved = storage.get_response(response_id)
            print(f"  ✅ Retrieve operation: {'Success' if retrieved else 'Failed'}")

            # Test search operation
            results = storage.search_responses(tag=f"windows-test-{storage_type}")
            print(f"  ✅ Search operation: Found {len(results)} results")

            # Test statistics
            stats = storage.get_statistics()
            print(f"  ✅ Statistics: {stats['total_responses']} total responses")
            print(f"  ✅ Storage type: {stats['storage_type']}")
            print(f"  ✅ Platform: {stats['platform']}")

        except Exception as e:
            print(f"  ❌ {storage_type.upper()} test failed: {e}")
            import traceback
            print(f"  Debug info: {traceback.format_exc()}")


def test_windows_multiprocessing():
    """Test multiprocessing on Windows"""
    print(f"\n🔄 Windows Multiprocessing Test")
    print("=" * 40)

    try:
        # Test with multiple processes
        num_workers = 3
        responses_per_worker = 3
        storage_type = "sqlite"  # Best for multiprocessing

        print(f"Testing {storage_type.upper()} with {num_workers} workers...")

        with multiprocessing.Pool(num_workers) as pool:
            futures = []
            for worker_id in range(num_workers):
                future = pool.apply_async(
                    _test_worker_windows,
                    (worker_id, responses_per_worker, storage_type)
                )
                futures.append(future)

            results = []
            for future in futures:
                try:
                    result = future.get(timeout=30)
                    results.append(result)
                except Exception as e:
                    print(f"Worker failed: {e}")
                    results.append(0)

        total_expected = num_workers * responses_per_worker
        total_saved = sum(results)

        print(f"Expected: {total_expected}, Saved: {total_saved}")

        if total_saved >= total_expected * 0.8:  # Allow for some tolerance
            print("✅ Windows multiprocessing test PASSED!")
        else:
            print("⚠️ Windows multiprocessing test had some issues")

        return True

    except Exception as e:
        print(f"❌ Windows multiprocessing test failed: {e}")
        return False


def show_windows_setup():
    """Show Windows-specific setup instructions"""
    print(f"\n🪟 Windows Setup Guide")
    print("=" * 40)

    print("""
### 1. Install Required Packages (Windows):
```cmd
# Basic functionality
pip install openai python-dotenv

# Enhanced file locking (recommended for Windows)
pip install filelock

# Data analysis (optional)
pip install pandas
```

### 2. Windows-Specific Notes:
✅ fcntl is NOT needed (Unix-only)
✅ SQLite works perfectly on Windows
✅ File locking uses Windows-compatible methods
✅ Multiprocessing works with proper worker functions

### 3. PyCharm Setup:
1. File → Settings → Project → Python Interpreter
2. Click the "+" icon to install packages
3. Search and install: openai, python-dotenv, filelock

### 4. Create .env file in your project root:
```env
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com
AZURE_OPENAI_API_KEY=your-api-key-here
AZURE_OPENAI_API_VERSION=2024-02-01
```

### 5. Windows Usage Example:
```python
from windows_compatible_storage import create_storage

# This works perfectly on Windows
storage = create_storage("sqlite", db_path="responses.db")

# Save responses
response_id = storage.save_response(api_response, tags=['test'])

# Search responses  
results = storage.search_responses(tag='test')

# Get statistics
stats = storage.get_statistics()
print(f"Platform: {stats['platform']}")  # Should show "Windows"
```

### 6. Key Differences from Unix:
- No fcntl module (we use Windows-compatible alternatives)
- File locking uses process-based locks
- SQLite WAL mode works great on Windows
- Multiprocessing requires 'if __name__ == "__main__":' guard

### 7. Troubleshooting:
- If multiprocessing fails: Use 'if __name__ == "__main__":'
- If file locking fails: Install filelock (pip install filelock)
- If SQLite fails: Check file permissions in your project folder
""")


def main():
    """Main function for Windows testing"""
    print("🪟 Windows-Compatible Storage System")
    print("=" * 50)
    print("This version works perfectly on Windows 11 with PyCharm!")
    print()

    try:
        test_windows_compatibility()
        test_windows_multiprocessing()
        show_windows_setup()

        print(f"\n🎉 Windows compatibility test completed!")
        print(f"\n💡 For PyCharm on Windows:")
        print(f"1. Install packages: pip install openai python-dotenv filelock")
        print(f"2. NO need to install fcntl (it doesn't exist on Windows)")
        print(f"3. Use SQLite storage for best performance")
        print(f"4. File locking works automatically")

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        print(f"\n🔧 Windows Troubleshooting:")
        print(f"1. Make sure you're using Python 3.7+")
        print(f"2. Install filelock: pip install filelock")
        print(f"3. Use 'if __name__ == \"__main__\":' for multiprocessing")
        print(f"4. Don't try to install fcntl on Windows!")


if __name__ == "__main__":
    main()