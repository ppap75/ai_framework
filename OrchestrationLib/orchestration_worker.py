import multiprocessing as mp
from abc import ABC, abstractmethod
import queue
import time
from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List, Set
import threading
import uuid
from dataclasses import dataclass, field

from OrchestrationLib.orchestration_base_classes import TaskGroup,MyTaskBase,JobStatus,TaskResult,TaskStatus,JobResult
from OrchestrationLib.orchestration_job import Job, JobStatus
from OrchestrationLib.orchestration_monitor import JobMonitor


def get_current_time() -> str:
    """Get current time formatted as hh:mm:ss"""
    return datetime.now().strftime("%H:%M:%S")


def worker_process(task_queue: mp.Queue, result_queue: mp.Queue, worker_id: int, verbose: bool = True):
    """Worker process function that processes tasks from the queue"""
    if verbose:
        print(f"Worker {worker_id} started")

    while True:
        try:
            task = task_queue.get(timeout=1)

            if task is None:  # Poison pill to stop worker
                if verbose:
                    print(f"Worker {worker_id} received stop signal")
                break

            if verbose:
                print(f"[{get_current_time()}] Worker {worker_id} processing task: {task.task_name} (ID: {task.task_id[:8]})")

            # Update status to running
            result_queue.put(TaskResult(task.task_id, TaskStatus.RUNNING))

            try:
                # Execute the task
                result = task.execute()
                # Send success result
                result_queue.put(TaskResult(task.task_id, TaskStatus.COMPLETED, result=result))
                if verbose:
                    print(f"[{get_current_time()}] Worker {worker_id} completed task: {task.task_name} (ID: {task.task_id[:8]})")

            except Exception as e:
                # Send error result
                error_msg = f"{type(e).__name__}: {str(e)}"
                result_queue.put(TaskResult(task.task_id, TaskStatus.FAILED, error=error_msg))
                if verbose:
                    print(f"[{get_current_time()}] Worker {worker_id} failed task: {task.task_name} (ID: {task.task_id[:8]}) - {error_msg}")

        except queue.Empty:
            continue
        except Exception as e:
            if verbose:
                print(f"Worker {worker_id} encountered unexpected error: {e}")
            break

    if verbose:
        print(f"Worker {worker_id} stopped")

class Callback_Handler:
    def __init__(self, verbose: bool = True):
        self.verbose = verbose

    def on_task_status(self, task_result: TaskResult):
        if not self.verbose:
            return
        status_symbols = {
            TaskStatus.PENDING: "📝",
            TaskStatus.BLOCKED: "🚫",
            TaskStatus.RUNNING: "⚡",
            TaskStatus.COMPLETED: "✅",
            TaskStatus.FAILED: "❌"
        }
        symbol = status_symbols.get(task_result.status, "❓")
        print(f"{symbol} Task {task_result.task_id[:8]}: {task_result.status.value}")

    def on_job_status(self, job_result: JobResult):
        if not self.verbose:
            return
        status_symbols = {
            JobStatus.PENDING: "📋",
            JobStatus.RUNNING: "🔄",
            JobStatus.COMPLETED: "🎉",
            JobStatus.FAILED: "💥",
            JobStatus.CANCELLED: "🛑"
        }
        symbol = status_symbols.get(job_result.status, "❓")
        print(
            f"{symbol} Job {job_result.job_id[:8]}: {job_result.status.value} ({job_result.completed_tasks}/{job_result.total_tasks})")


class JobExecutor:
    def __init__(self, max_processes: int = 4, verbose: bool = True):
        self.max_processes = max_processes
        self.verbose = verbose
        self.task_queue = mp.Queue()
        self.result_queue = mp.Queue()
        self.processes = []
        self.monitor = JobMonitor()

        # Set up monitoring with verbose callback handler
        callback_handler = Callback_Handler(verbose=verbose)
        for status in TaskStatus:
            self.monitor.add_task_callback(status, callback_handler.on_task_status)
        for status in JobStatus:
            self.monitor.add_job_callback(status, callback_handler.on_job_status)

        self.running = False
        self.monitor_thread = None

        self.active_jobs: Dict[str, Job] = {}
        self.job_lock = threading.Lock()

    def start(self):
        """Start the executor and worker processes"""
        if self.running:
            if self.verbose:
                print("JobExecutor already running")
            return

        if self.verbose:
            print(f"Starting JobExecutor with {self.max_processes} processes")
        self.running = True

        # Start worker processes
        for i in range(self.max_processes):
            process = mp.Process(
                target=worker_process,
                args=(self.task_queue, self.result_queue, i, self.verbose)
            )
            process.start()
            self.processes.append(process)

        # Start monitor thread
        self.monitor_thread = threading.Thread(target=self._monitor_results)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()

    def submit_job(self, job: Job):
        """Submit a job for execution"""
        if not self.running:
            raise RuntimeError("JobExecutor not started. Call start() first.")

        with self.job_lock:
            self.active_jobs[job.job_id] = job

        # Initialize job status
        job_result = JobResult(
            job_id=job.job_id,
            status=JobStatus.PENDING,
            total_tasks=job.get_total_tasks()
        )
        self.monitor.update_job_status(job_result)

        # Start job execution in a separate thread
        job_thread = threading.Thread(target=self._execute_job, args=(job,))
        job_thread.daemon = True
        job_thread.start()

        print(f"Job '{job.name}' submitted with {job.get_total_tasks()} tasks")

    def _execute_job(self, job: Job):
        """Execute a job's task groups sequentially"""
        try:
            # Mark job as running
            job_result = JobResult(
                job_id=job.job_id,
                status=JobStatus.RUNNING,
                total_tasks=job.get_total_tasks()
            )
            self.monitor.update_job_status(job_result)

            bool_cont=True


            for group_idx, group in enumerate(job.task_groups):
                print(f"Job '{job.name}': Starting group {group_idx + 1}/{len(job.task_groups)} - '{group.name}'")

                # Track which tasks have been submitted
                submitted_tasks: Set[str] = set()

                # Continuously check for ready tasks until all tasks in group are done
                while True:
                    # Check if any tasks in this group are ready (dependencies met)
                    ready_tasks = []
                    for task in group.tasks:
                        task_status = self.monitor.get_task_status(task.task_id)

                        # Skip if already submitted or completed/failed
                        if task.task_id in submitted_tasks:
                            continue

                        if self._are_dependencies_met(task):
                            ready_tasks.append(task)
                            submitted_tasks.add(task.task_id)
                            # Mark as pending
                            self.monitor.update_task_status(TaskResult(task.task_id, TaskStatus.PENDING))
                        else:
                            # Mark as blocked (only if not already processed)
                            if not task_status or task_status.status == TaskStatus.PENDING:
                                self.monitor.update_task_status(TaskResult(task.task_id, TaskStatus.BLOCKED))

                    # Submit ready tasks to worker processes (they'll run in parallel)
                    for task in ready_tasks:
                        self.task_queue.put(task)
                        print(f"[{get_current_time()}] Job '{job.name}': Submitted task '{task.task_name}' (ID: {task.task_id[:8]}) to queue")

                    # Check if all tasks in group are done (completed or failed)
                    all_done = self._is_group_complete(group)
                    if all_done:
                        break

                    # Wait 1 second before checking again for newly ready tasks
                    time.sleep(1)


                # Check if any tasks failed
                failed_tasks = [
                    task for task in group.tasks
                    if self.monitor.get_task_status(task.task_id).status == TaskStatus.FAILED
                ]

                if failed_tasks:
                    print(f"Job '{job.name}': Group '{group.name}' had {len(failed_tasks)} failed tasks")
                    # Mark job as failed
                    job_result = JobResult(
                        job_id=job.job_id,
                        status=JobStatus.FAILED,
                        total_tasks=job.get_total_tasks(),
                        failed_tasks=[t.task_id for t in failed_tasks]
                    )
                    self.monitor.update_job_status(job_result)
                    return

            # Job completed successfully
            completed_count = len([
                t for t in job.all_tasks.values()
                if self.monitor.get_task_status(t.task_id).status == TaskStatus.COMPLETED
            ])

            job_result = JobResult(
                job_id=job.job_id,
                status=JobStatus.COMPLETED,
                completed_tasks=completed_count,
                total_tasks=job.get_total_tasks()
            )
            self.monitor.update_job_status(job_result)
            print(f"[{get_current_time()}] Job '{job.name}' completed successfully!")

        except Exception as e:
            print(f"Job '{job.name}' execution error: {e}")
            job_result = JobResult(
                job_id=job.job_id,
                status=JobStatus.FAILED,
                total_tasks=job.get_total_tasks()
            )
            self.monitor.update_job_status(job_result)

        finally:
            with self.job_lock:
                self.active_jobs.pop(job.job_id, None)

    def _are_dependencies_met(self, task: MyTaskBase) -> bool:
        """Check if all task dependencies are completed"""
        if not task.dependencies:
            return True

        for dep_id in task.dependencies:
            dep_status = self.monitor.get_task_status(dep_id)
            if not dep_status or dep_status.status != TaskStatus.COMPLETED:
                return False
        return True

    def _is_group_complete(self, group: TaskGroup) -> bool:
        """Check if all tasks in a group are complete (completed or failed)"""
        done_statuses = {TaskStatus.COMPLETED, TaskStatus.FAILED}
        for task in group.tasks:
            task_status = self.monitor.get_task_status(task.task_id)
            if not task_status or task_status.status not in done_statuses:
                return False
        return True

    def _wait_for_group_completion(self, group: TaskGroup):
        """Wait for all tasks in a group to complete"""
        while True:
            statuses = [
                self.monitor.get_task_status(task.task_id).status
                for task in group.tasks
            ]

            # Check if all tasks are done (completed or failed)
            done_statuses = {TaskStatus.COMPLETED, TaskStatus.FAILED}
            if all(status in done_statuses for status in statuses):
                break

            time.sleep(0.1)

    def _monitor_results(self):
        """Monitor thread that processes results from worker processes"""
        while self.running:
            try:
                result = self.result_queue.get(timeout=0.1)
                self.monitor.update_task_status(result)
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Monitor error: {e}")

    def wait_for_job_completion(self, job_id: str, timeout: Optional[float] = None):
        """Wait for a specific job to complete"""
        start_time = time.time()

        while True:
            job_result = self.monitor.get_job_status(job_id)
            if not job_result:
                raise ValueError(f"Job {job_id} not found")

            if job_result.status in {JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED}:
                return job_result

            if timeout and (time.time() - start_time) > timeout:
                raise TimeoutError(f"Job {job_id} did not complete within {timeout} seconds")

            time.sleep(0.1)

    def wait_for_all_jobs(self, timeout: Optional[float] = None):
        """Wait for all active jobs to complete"""
        start_time = time.time()

        while True:
            with self.job_lock:
                if not self.active_jobs:
                    break

            if timeout and (time.time() - start_time) > timeout:
                active_job_names = [job.name for job in self.active_jobs.values()]
                raise TimeoutError(f"Jobs did not complete within {timeout} seconds: {active_job_names}")

            time.sleep(0.1)

    def stop(self, timeout: float = 5.0, force_kill: bool = False):
        """Stop the executor and all worker processes"""
        if not self.running:
            print("JobExecutor not running")
            return

        print("Stopping JobExecutor...")
        self.running = False

        if force_kill:
            self._kill_all_processes()
        else:
            # Send poison pills to stop workers
            for _ in range(self.max_processes):
                self.task_queue.put(None)

            # Wait for processes to finish gracefully
            for i, process in enumerate(self.processes):
                process.join(timeout=timeout)
                if process.is_alive():
                    print(f"Process {i} didn't stop gracefully, force terminating...")
                    process.terminate()
                    process.join(timeout=1.0)

                    if process.is_alive():
                        print(f"Force killing process {i}")
                        process.kill()
                        process.join()

        self.processes.clear()

        # Wait for monitor thread
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=1.0)

        if self.verbose:
            print("JobExecutor stopped")

    def _kill_all_processes(self):
        """Forcefully terminate all worker processes"""
        if self.verbose:
            print("Force killing all worker processes...")
        for i, process in enumerate(self.processes):
            if process.is_alive():
                if self.verbose:
                    print(f"Terminating worker process {i} (PID: {process.pid})")
                process.terminate()
                process.join(timeout=1.0)

                if process.is_alive():
                    if self.verbose:
                        print(f"Force killing worker process {i} (PID: {process.pid})")
                    process.kill()
                    process.join()

    def get_monitor(self) -> JobMonitor:
        return self.monitor
