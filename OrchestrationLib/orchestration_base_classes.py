import multiprocessing as mp
from abc import ABC, abstractmethod
import queue
import time
from enum import Enum
from typing import Dict, Any, Optional, List, Set
import threading
import uuid
from dataclasses import dataclass, field


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"  # Waiting for dependencies


class JobStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskResult:
    task_id: str
    status: TaskStatus
    result: Any = None
    error: str = None
    timestamp: float = field(default_factory=time.time)


@dataclass
class JobResult:
    job_id: str
    status: JobStatus
    completed_tasks: int = 0
    total_tasks: int = 0
    failed_tasks: List[str] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)


class MyTaskBase(ABC):
    def __init__(self, config: Dict[str, Any], task_name: str = None):
        self.config = config
        self.task_id = str(uuid.uuid4())
        self.task_name = task_name or f"Task-{self.task_id[:8]}"
        self.dependencies: Set[str] = set()  # Task IDs this task depends on
        self.job_id: Optional[str] = None

    def add_dependency(self, task_id: str):
        """Add a task dependency - this task won't run until dependency completes"""
        self.dependencies.add(task_id)
        return self

    def add_dependencies(self, task_ids: List[str]):
        """Add multiple task dependencies"""
        self.dependencies.update(task_ids)
        return self

    @abstractmethod
    def execute(self) -> Any:
        """Execute the task and return the result"""
        pass

    def __repr__(self):
        deps = f", deps={len(self.dependencies)}" if self.dependencies else ""
        return f"{self.__class__.__name__}({self.task_name}{deps})"


class TaskGroup:
    """A group of tasks that can be executed in parallel"""

    def __init__(self, name: str, tasks: List[MyTaskBase] = None):
        self.name = name
        self.tasks = tasks or []
        self.group_id = str(uuid.uuid4())

    def add_task(self, task: MyTaskBase):
        self.tasks.append(task)
        return self

    def add_tasks(self, tasks: List[MyTaskBase]):
        self.tasks.extend(tasks)
        return self

