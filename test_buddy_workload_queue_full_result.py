
import asyncio
import tempfile
import threading
from pathlib import Path

import buddy_workload_coordinator as coordinator


async def main():
    original_db_path = coordinator.DB_PATH
    original_queue_size = coordinator.MAX_QUEUE_SIZE

    with tempfile.TemporaryDirectory() as temp_dir:
        coordinator.DB_PATH = Path(temp_dir) / "queue_full_test.sqlite3"
        coordinator.initialize_database()

        coordinator.MAX_QUEUE_SIZE = 1

        inference_started = threading.Event()
        release_inference = threading.Event()

        def fake_inference(system_prompt, user_prompt):
            inference_started.set()

            if not release_inference.wait(timeout=10):
                raise TimeoutError("Test inference timed out.")

            return "Test response"

        workload = coordinator.BuddyWorkloadQueue(fake_inference)

        try:
            await workload.start()

            first_id = await workload.submit_job(
                "TEST_AGENT", "QUEUE_001", "System", "FIRST"
            )

            started = await asyncio.to_thread(
                inference_started.wait, 5
            )
            assert started, "First inference did not start."

            second_id = await workload.submit_job(
                "TEST_AGENT", "QUEUE_002", "System", "SECOND"
            )

            assert workload.get_status(first_id) == "RUNNING"
            assert workload.get_status(second_id) == "QUEUED"

            try:
                await workload.submit_job(
                    "TEST_AGENT", "QUEUE_003", "System", "THIRD"
                )
                raise AssertionError("Full queue accepted another job.")

            except RuntimeError as exc:
                assert str(exc) == "Workload queue is full."

            failed_requests = [
                request
                for request in workload.requests.values()
                if request.task_id == "QUEUE_003"
            ]

            assert len(failed_requests) == 1

            failed_request = failed_requests[0]

            assert failed_request.status == "FAILED"
            assert failed_request.result.done()
            assert isinstance(
                failed_request.result.exception(), RuntimeError
            )
            assert str(failed_request.result.exception()) == (
                "Workload queue is full."
            )

            result = await workload.get_result(
                failed_request.request_id
            )

            assert isinstance(result, RuntimeError)
            assert str(result) == "Workload queue is full."

            print("PASS: Full queue rejected the third job.")
            print("PASS: Rejected job was recorded as FAILED.")
            print("PASS: Rejected job future was completed.")
            print("PASS: Failure reason was retrievable.")

            release_inference.set()

            await asyncio.wait_for(workload.queue.join(), timeout=10)

            assert workload.get_status(first_id) == "COMPLETED"
            assert workload.get_status(second_id) == "COMPLETED"

            print("PASS: Existing queued jobs completed normally.")
            print("ALL QUEUE-FULL RESULT TESTS PASSED.")

        finally:
            release_inference.set()
            await workload.close()
            coordinator.DB_PATH = original_db_path
            coordinator.MAX_QUEUE_SIZE = original_queue_size


if __name__ == "__main__":
    asyncio.run(main())
