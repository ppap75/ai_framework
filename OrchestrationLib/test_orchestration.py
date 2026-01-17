from orchestration_worker import JobExecutor
import time
from orchestration_base_classes import *
from orchestration_job import Job


# Example task implementations
class DataProcessingTask(MyTaskBase):

    def execute(self):
        dataset = self.config.get("dataset", "unknown")
        processing_time = self.config.get("processing_time", 1)


        print(f"Processing dataset: {dataset}")
        time.sleep(processing_time)

        return f"Processed {dataset} successfully"





class ValidationTask(MyTaskBase):
    def execute(self):
        data_source = self.config.get("data_source", "unknown")
        validation_time = self.config.get("validation_time", 0.5)

        print(f"Validating data from: {data_source}")
        time.sleep(validation_time)

        return f"Validation passed for {data_source}"


class ReportTask(MyTaskBase):
    def execute(self):
        report_type = self.config.get("report_type", "summary")
        generation_time = self.config.get("generation_time", 2)

        print(f"Generating {report_type} report")
        time.sleep(generation_time)

        return f"{report_type} report generated"


def main2():
    # Create executor
    executor = JobExecutor(max_processes=4, verbose=False)

    try:
        # Start executor
        executor.start()

        # Create a complex job with mixed sequential and parallel execution
        job = Job("Data Processing Pipeline")

        # Stage 1: Data ingestion (parallel)
        ingestion_tasks = [
            DataProcessingTask({"dataset": "sales_data", "processing_time": 2}, "IngestSales"),
            DataProcessingTask({"dataset": "customer_data", "processing_time": 10}, "IngestCustomers"),
            DataProcessingTask({"dataset": "product_data", "processing_time": 2}, "IngestProducts")
        ]

        ingestion_tasks[0].add_dependency(ingestion_tasks[2].task_id)

        job.add_parallel_tasks(ingestion_tasks, "Data Ingestion")
        #
        # # Stage 2: Data validation (sequential, depends on ingestion)
        # validation_task = ValidationTask({"data_source": "all_data", "validation_time": 1}, "ValidateAll")
        # validation_task.add_dependencies([t.task_id for t in ingestion_tasks])
        # job.add_sequential_task(validation_task)

        # # Stage 2.5: Various (parallel, does not depend on anything)
        # various_tasks = [
        #     DataProcessingTask({"dataset": "variousdf1", "processing_time": 4}, "Various1"),
        #     DataProcessingTask({"dataset": "variousdf2", "processing_time": 20}, "Various2")
        # ]
        #
        # job.add_parallel_tasks(various_tasks, "Various Analysis")
        #
        # # Stage 3: Analysis (parallel, depends on validation)
        # analysis_tasks = [
        #     DataProcessingTask({"dataset": "sales_analysis", "processing_time": 3}, "AnalyzeSales"),
        #     DataProcessingTask({"dataset": "customer_analysis", "processing_time": 2}, "AnalyzeCustomers")
        # ]
        # for task in analysis_tasks:
        #     task.add_dependency(validation_task.task_id)
        # job.add_parallel_tasks(analysis_tasks, "Data Analysis")
        #
        # # Stage 4: Final report (sequential, depends on analysis)
        # report_task = ReportTask({"report_type": "executive_summary", "generation_time": 2}, "FinalReport")
        # report_task.add_dependencies([t.task_id for t in analysis_tasks])
        # job.add_sequential_task(report_task)

        # Submit the job
        executor.submit_job(job)

        # Wait for completion
        print("Waiting for job completion...")
        result = executor.wait_for_job_completion(job.job_id, timeout=30)

        print(f"\nJob completed with status: {result.status.value}")
        print(f"Tasks completed: {result.completed_tasks}/{result.total_tasks}")

    except KeyboardInterrupt:
        print("\nInterrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        print("Shutting down executor...")
        executor.stop()

if __name__ == '__main__':
    main2()