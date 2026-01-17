import os
import pickle
import threading
import fcntl
import uuid
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager
import concurrent.futures
from common_lib import *

# Import the APIResponse from the main module
# from azure_openai_client import APIResponse  # Uncomment when using as separate file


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


class ResponseStorage:
    """Thread-safe pickle file storage for API responses"""

    def __init__(self, storage_file: str = "responses.pkl"):
        """
        Initialize storage with pickle file

        Args:
            storage_file: Path to pickle file for storing responses
        """
        self.storage_file = Path(storage_file)
        self._lock = threading.Lock()
        self._responses = {}

        # Create directory if it doesn't exist
        self.storage_file.parent.mkdir(parents=True, exist_ok=True)

        # Load existing data
        self._load_data()

    @contextmanager
    def _file_lock(self):
        """Context manager for file locking (process-safe)"""
        lock_file = self.storage_file.with_suffix('.lock')
        try:
            with open(lock_file, 'w') as f:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                yield
        finally:
            if lock_file.exists():
                lock_file.unlink()

    def _load_data(self):
        """Load data from pickle file"""
        if self.storage_file.exists():
            try:
                with self._file_lock():
                    with open(self.storage_file, 'rb') as f:
                        self._responses = pickle.load(f)
            except (EOFError, pickle.PickleError, FileNotFoundError):
                # File is empty or corrupted, start fresh
                self._responses = {}

    def _save_data(self):
        """Save data to pickle file"""
        with self._file_lock():
            # Create backup before writing
            backup_file = self.storage_file.with_suffix('.pkl.backup')
            if self.storage_file.exists():
                import shutil
                shutil.copy2(self.storage_file, backup_file)

            try:
                with open(self.storage_file, 'wb') as f:
                    pickle.dump(self._responses, f, protocol=pickle.HIGHEST_PROTOCOL)

                # Remove backup on success
                if backup_file.exists():
                    backup_file.unlink()

            except Exception as e:
                # Restore backup on failure
                if backup_file.exists():
                    import shutil
                    shutil.move(backup_file, self.storage_file)
                raise e

    def save_response(self,
                      api_response: 'APIResponse',
                      tags: List[str] = None,
                      metadata: Dict[str, Any] = None,
                      custom_id: str = None) -> str:
        """
        Save an API response with optional tags and metadata

        Args:
            api_response: The APIResponse object to save
            tags: Optional list of tags for categorization
            metadata: Optional metadata dictionary
            custom_id: Optional custom ID (otherwise UUID will be generated)

        Returns:
            The ID of the saved response
        """
        response_id = custom_id or str(uuid.uuid4())

        stored_response = StoredResponse(
            id=response_id,
            api_response=api_response,
            stored_at=datetime.now().isoformat(),
            tags=tags or [],
            metadata=metadata or {}
        )

        with self._lock:
            self._responses[response_id] = stored_response
            self._save_data()

        return response_id

    def get_response(self, response_id: str) -> Optional[StoredResponse]:
        """Retrieve a response by ID"""
        with self._lock:
            return self._responses.get(response_id)

    def get_all_responses(self) -> List[StoredResponse]:
        """Get all stored responses, sorted by storage time (newest first)"""
        with self._lock:
            responses = list(self._responses.values())

        return sorted(responses, key=lambda x: x.stored_at, reverse=True)

    def search_responses(self, **criteria) -> List[StoredResponse]:
        """
        Search responses by criteria

        Available criteria:
        - model: Filter by model name
        - tag: Filter by tag (response must contain this tag)
        - tags: Filter by multiple tags (response must contain ALL tags)
        - prompt_contains: Filter by prompt content (case-insensitive)
        - response_contains: Filter by response content (case-insensitive)
        - min_tokens: Minimum total token count
        - max_tokens: Maximum total token count
        - min_input_tokens: Minimum input token count
        - max_input_tokens: Maximum input token count
        - min_output_tokens: Minimum output token count
        - max_output_tokens: Maximum output token count
        - after_date: Responses stored after this date (ISO format)
        - before_date: Responses stored before this date (ISO format)
        - temperature_min: Minimum temperature used
        - temperature_max: Maximum temperature used
        - metadata_key: Filter by metadata key existence
        - metadata_value: Filter by metadata key-value pair (use with metadata_key)
        """
        all_responses = self.get_all_responses()
        filtered = []

        for response in all_responses:
            match = True
            api_resp = response.api_response

            # Model filter
            if 'model' in criteria and api_resp.model != criteria['model']:
                match = False

            # Tag filters
            if 'tag' in criteria and criteria['tag'] not in response.tags:
                match = False

            if 'tags' in criteria:
                required_tags = criteria['tags'] if isinstance(criteria['tags'], list) else [criteria['tags']]
                if not all(tag in response.tags for tag in required_tags):
                    match = False

            # Content filters
            if 'prompt_contains' in criteria:
                if criteria['prompt_contains'].lower() not in api_resp.user_prompt.lower():
                    match = False

            if 'response_contains' in criteria:
                if criteria['response_contains'].lower() not in api_resp.response.lower():
                    match = False

            # Token filters
            if 'min_tokens' in criteria and api_resp.total_tokens < criteria['min_tokens']:
                match = False
            if 'max_tokens' in criteria and api_resp.total_tokens > criteria['max_tokens']:
                match = False
            if 'min_input_tokens' in criteria and api_resp.input_tokens < criteria['min_input_tokens']:
                match = False
            if 'max_input_tokens' in criteria and api_resp.input_tokens > criteria['max_input_tokens']:
                match = False
            if 'min_output_tokens' in criteria and api_resp.output_tokens < criteria['min_output_tokens']:
                match = False
            if 'max_output_tokens' in criteria and api_resp.output_tokens > criteria['max_output_tokens']:
                match = False

            # Date filters
            if 'after_date' in criteria and response.stored_at < criteria['after_date']:
                match = False
            if 'before_date' in criteria and response.stored_at > criteria['before_date']:
                match = False

            # Temperature filters
            if 'temperature_min' in criteria and api_resp.parameters.temperature < criteria['temperature_min']:
                match = False
            if 'temperature_max' in criteria and api_resp.parameters.temperature > criteria['temperature_max']:
                match = False

            # Metadata filters
            if 'metadata_key' in criteria:
                key = criteria['metadata_key']
                if key not in response.metadata:
                    match = False
                elif 'metadata_value' in criteria:
                    if response.metadata[key] != criteria['metadata_value']:
                        match = False

            if match:
                filtered.append(response)

        return filtered

    def delete_response(self, response_id: str) -> bool:
        """Delete a response by ID"""
        with self._lock:
            if response_id in self._responses:
                del self._responses[response_id]
                self._save_data()
                return True
        return False

    def update_response_tags(self, response_id: str, tags: List[str]) -> bool:
        """Update tags for a specific response"""
        with self._lock:
            if response_id in self._responses:
                self._responses[response_id].tags = tags
                self._save_data()
                return True
        return False

    def update_response_metadata(self, response_id: str, metadata: Dict[str, Any]) -> bool:
        """Update metadata for a specific response"""
        with self._lock:
            if response_id in self._responses:
                self._responses[response_id].metadata.update(metadata)
                self._save_data()
                return True
        return False

    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive storage statistics"""
        all_responses = self.get_all_responses()

        if not all_responses:
            return {
                "total_responses": 0,
                "file_size": 0,
                "file_path": str(self.storage_file)
            }

        # Token statistics
        total_input_tokens = sum(r.api_response.input_tokens for r in all_responses)
        total_output_tokens = sum(r.api_response.output_tokens for r in all_responses)
        total_tokens = sum(r.api_response.total_tokens for r in all_responses)

        # Model usage
        models = {}
        for response in all_responses:
            model = response.api_response.model
            models[model] = models.get(model, 0) + 1

        # Tag usage
        tag_counts = {}
        for response in all_responses:
            for tag in response.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1

        # Temperature statistics
        temperatures = [r.api_response.parameters.temperature for r in all_responses]
        avg_temperature = sum(temperatures) / len(temperatures)

        # Date range
        earliest = min(r.stored_at for r in all_responses)
        latest = max(r.stored_at for r in all_responses)

        # File size
        file_size = self.storage_file.stat().st_size if self.storage_file.exists() else 0

        return {
            "total_responses": len(all_responses),
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_tokens": total_tokens,
            "average_input_tokens": total_input_tokens / len(all_responses),
            "average_output_tokens": total_output_tokens / len(all_responses),
            "average_total_tokens": total_tokens / len(all_responses),
            "models_used": models,
            "most_used_model": max(models.items(), key=lambda x: x[1])[0] if models else None,
            "tag_usage": dict(sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)),
            "most_used_tag": max(tag_counts.items(), key=lambda x: x[1])[0] if tag_counts else None,
            "average_temperature": round(avg_temperature, 3),
            "min_temperature": min(temperatures),
            "max_temperature": max(temperatures),
            "earliest_response": earliest,
            "latest_response": latest,
            "file_size_bytes": file_size,
            "file_size_mb": round(file_size / (1024 * 1024), 2),
            "file_path": str(self.storage_file)
        }

    def export_to_json(self, output_file: str = None) -> str:
        """
        Export all responses to JSON file

        Args:
            output_file: Output JSON file path (default: responses_export.json)

        Returns:
            Path to exported file
        """
        import json

        if output_file is None:
            output_file = self.storage_file.with_suffix('.json')

        all_responses = self.get_all_responses()

        # Convert to JSON-serializable format
        export_data = {
            "export_timestamp": datetime.now().isoformat(),
            "total_responses": len(all_responses),
            "responses": []
        }

        for response in all_responses:
            response_data = {
                "id": response.id,
                "stored_at": response.stored_at,
                "tags": response.tags,
                "metadata": response.metadata,
                "api_response": {
                    "user_prompt": response.api_response.user_prompt,
                    "system_prompt": response.api_response.system_prompt,
                    "response": response.api_response.response,
                    "input_tokens": response.api_response.input_tokens,
                    "output_tokens": response.api_response.output_tokens,
                    "total_tokens": response.api_response.total_tokens,
                    "model": response.api_response.model,
                    "timestamp": response.api_response.timestamp,
                    "request_id": response.api_response.request_id,
                    "finish_reason": response.api_response.finish_reason,
                    "parameters": {
                        "temperature": response.api_response.parameters.temperature,
                        "max_tokens": response.api_response.parameters.max_tokens,
                        "top_p": response.api_response.parameters.top_p,
                        "frequency_penalty": response.api_response.parameters.frequency_penalty,
                        "presence_penalty": response.api_response.parameters.presence_penalty
                    }
                }
            }
            export_data["responses"].append(response_data)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

        return str(output_file)

    def clear_all(self) -> int:
        """
        Clear all stored responses

        Returns:
            Number of responses that were deleted
        """
        with self._lock:
            count = len(self._responses)
            self._responses.clear()
            self._save_data()
            return count

    def backup(self, backup_file: str = None) -> str:
        """
        Create a backup of the storage file

        Args:
            backup_file: Backup file path (default: original_name_backup_timestamp.pkl)

        Returns:
            Path to backup file
        """
        if backup_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = self.storage_file.with_name(f"{self.storage_file.stem}_backup_{timestamp}.pkl")

        import shutil
        with self._file_lock():
            shutil.copy2(self.storage_file, backup_file)

        return str(backup_file)

    def __len__(self) -> int:
        """Return number of stored responses"""
        return len(self._responses)

    def __contains__(self, response_id: str) -> bool:
        """Check if response ID exists in storage"""
        return response_id in self._responses

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        # No explicit cleanup needed for pickle storage
        pass


# Utility functions for concurrent operations
def batch_save_responses(storage: ResponseStorage,
                         responses_with_metadata: List[tuple],
                         max_workers: int = 4) -> List[str]:
    """
    Save multiple responses concurrently to the same storage file

    Args:
        storage: ResponseStorage instance
        responses_with_metadata: List of (api_response, tags, metadata) tuples
        max_workers: Maximum number of concurrent workers

    Returns:
        List of response IDs
    """

    def save_single(response_data):
        api_response, tags, metadata = response_data
        return storage.save_response(api_response, tags, metadata)

    # Use ThreadPoolExecutor for pickle file storage (process-safe via file locking)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        return list(executor.map(save_single, responses_with_metadata))


# Example usage
def example_usage():
    """Example of how to use the simplified ResponseStorage system"""

    print("=== Pickle File Storage Example ===\n")

    # Create storage (will create 'example_responses.pkl')
    with ResponseStorage("example_responses.pkl") as storage:

        print(f"Storage file: {storage.storage_file}")
        print(f"Initial response count: {len(storage)}")

        # Simulate some API responses
        for i in range(5):
            # Mock API response (in real usage, this would be an actual APIResponse object)
            mock_api_response = type('APIResponse', (), {
                'user_prompt': f"What is example topic {i}?",
                'system_prompt': "You are a helpful assistant",
                'response': f"This is a detailed explanation of topic {i}...",
                'input_tokens': 15 + i,
                'output_tokens': 30 + (i * 2),
                'total_tokens': 45 + (i * 3),
                'model': "gpt-4o" if i % 2 == 0 else "gpt-35-turbo",
                'timestamp': datetime.now().isoformat(),
                'request_id': f"req-{uuid.uuid4()}",
                'finish_reason': "stop",
                'parameters': type('Parameters', (), {
                    'temperature': 0.7 + (i * 0.1),
                    'max_tokens': 500,
                    'top_p': 1.0,
                    'frequency_penalty': 0.0,
                    'presence_penalty': 0.0
                })()
            })()

            response_id = storage.save_response(
                api_response=mock_api_response,
                tags=[f"example", f"topic-{i}", "test"],
                metadata={"category": "example", "iteration": i, "test_run": True}
            )

            print(f"Saved response {i + 1} with ID: {response_id[:8]}...")

        print(f"\nTotal responses after saving: {len(storage)}")

        # Search examples
        print("\n=== Search Examples ===")

        # Find all GPT-4o responses
        gpt4_responses = storage.search_responses(model="gpt-4o")
        print(f"GPT-4o responses: {len(gpt4_responses)}")

        # Find responses with specific tag
        topic_responses = storage.search_responses(tag="example")
        print(f"Responses with 'example' tag: {len(topic_responses)}")

        # Find responses with high token count
        high_token_responses = storage.search_responses(min_tokens=50)
        print(f"High token responses (>50): {len(high_token_responses)}")

        # Find responses by prompt content
        topic_responses = storage.search_responses(prompt_contains="topic")
        print(f"Responses mentioning 'topic': {len(topic_responses)}")

        # Find responses with multiple criteria
        complex_search = storage.search_responses(
            model="gpt-4o",
            tag="example",
            min_tokens=45,
            temperature_min=0.7
        )
        print(f"Complex search results: {len(complex_search)}")

        # Statistics
        print("\n=== Statistics ===")
        stats = storage.get_statistics()
        print(f"Total responses: {stats['total_responses']}")
        print(f"Total tokens: {stats['total_tokens']}")
        print(f"Average tokens per response: {stats['average_total_tokens']:.1f}")
        print(f"Most used model: {stats['most_used_model']}")
        print(f"File size: {stats['file_size_mb']} MB")
        print(f"Models used: {stats['models_used']}")

        # Export to JSON
        json_file = storage.export_to_json("example_export.json")
        print(f"\nExported to JSON: {json_file}")

        # Create backup
        backup_file = storage.backup()
        print(f"Created backup: {backup_file}")

        # Show individual response
        all_responses = storage.get_all_responses()
        if all_responses:
            first_response = all_responses[0]
            print(f"\n=== Sample Response ===")
            print(f"ID: {first_response.id}")
            print(f"Prompt: {first_response.api_response.user_prompt}")
            print(f"Response: {first_response.api_response.response[:100]}...")
            print(f"Tags: {first_response.tags}")
            print(f"Metadata: {first_response.metadata}")


if __name__ == "__main__":
    example_usage()