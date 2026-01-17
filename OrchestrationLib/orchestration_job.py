import time
from enum import Enum
from typing import Dict, Any, Optional, List, Set
import threading
import uuid
from dataclasses import dataclass, field

from OrchestrationLib.orchestration_base_classes import TaskGroup,MyTaskBase,JobStatus


class Job:
    """A job contains multiple task groups that are executed sequentially,
    but tasks within each group can be executed in parallel"""

    def __init__(self, name: str, job_id: str = None):
        self.name = name
        self.job_id = job_id or str(uuid.uuid4())
        self.task_groups: List[TaskGroup] = []
        self.all_tasks: Dict[str, MyTaskBase] = {}
        self.status = JobStatus.PENDING

    def add_task_group(self, group: TaskGroup):
        """Add a group of tasks that will be executed in parallel"""
        self.task_groups.append(group)
        for task in group.tasks:
            task.job_id = self.job_id
            self.all_tasks[task.task_id] = task
        return self

    def add_sequential_task(self, task: MyTaskBase):
        """Add a single task as its own group (sequential execution)"""
        group = TaskGroup(f"Sequential-{task.task_name}", [task])
        return self.add_task_group(group)

    def add_parallel_tasks(self, tasks: List[MyTaskBase], group_name: str = None):
        """Add multiple tasks that will be executed in parallel"""
        group_name = group_name or f"Parallel-{len(self.task_groups)}"
        group = TaskGroup(group_name, tasks)
        return self.add_task_group(group)

    def get_total_tasks(self) -> int:
        return len(self.all_tasks)

    def __repr__(self):
        return f"Job({self.name}, groups={len(self.task_groups)}, tasks={self.get_total_tasks()})"
