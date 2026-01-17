import time
from enum import Enum
from typing import Dict, Any, Optional, List, Set
import threading
import uuid

from OrchestrationLib.orchestration_base_classes import TaskStatus,JobStatus,TaskResult,JobResult



class JobMonitor:
    def __init__(self):
        self.task_status: Dict[str, TaskResult] = {}
        self.job_status: Dict[str, JobResult] = {}
        self.task_callbacks = {
            TaskStatus.PENDING: [],
            TaskStatus.RUNNING: [],
            TaskStatus.COMPLETED: [],
            TaskStatus.FAILED: [],
            TaskStatus.BLOCKED: []
        }
        self.job_callbacks = {
            JobStatus.PENDING: [],
            JobStatus.RUNNING: [],
            JobStatus.COMPLETED: [],
            JobStatus.FAILED: [],
            JobStatus.CANCELLED: []
        }

    def add_task_callback(self, status: TaskStatus, callback):
        self.task_callbacks[status].append(callback)

    def add_job_callback(self, status: JobStatus, callback):
        self.job_callbacks[status].append(callback)

    def update_task_status(self, task_result: TaskResult):
        self.task_status[task_result.task_id] = task_result

        # Trigger task callbacks
        for callback in self.task_callbacks[task_result.status]:
            try:
                callback(task_result)
            except Exception as e:
                print(f"Task callback error: {e}")

    def update_job_status(self, job_result: JobResult):
        self.job_status[job_result.job_id] = job_result

        # Trigger job callbacks
        for callback in self.job_callbacks[job_result.status]:
            try:
                callback(job_result)
            except Exception as e:
                print(f"Job callback error: {e}")

    def get_task_status(self, task_id: str) -> Optional[TaskResult]:
        return self.task_status.get(task_id)

    def get_job_status(self, job_id: str) -> Optional[JobResult]:
        return self.job_status.get(job_id)

    def get_tasks_by_status(self, status: TaskStatus) -> List[TaskResult]:
        return [result for result in self.task_status.values() if result.status == status]
