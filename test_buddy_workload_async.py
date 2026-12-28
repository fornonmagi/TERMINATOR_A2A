
import asyncio
import tempfile
import threading
from pathlib import Path

import buddy_workload_coordinator as coordinator


async def main():
    original_db_path = coordinator.DB_PATH

    with tempfile.TemporaryDirectory() as temp_dir:
        coordinator.DB_PATH = Path(temp_dir) / "async_test.sqlite3"
        coordinator.initialize_database()

        inference_started = threading.Event()
        allow_inference_to_finish = threading.Event()

        def fake_inference(system_prompt, user_prompt):
            inference_started.set()

            if not allow_inference_to_finish.wait(timeout=5):
                raise TimeoutError("Test inference was not released.")

            return "Test response"

        workload = coordinator.BuddyWorkloadQueue(fake_inference)

        try:
            await workload.start()

            request_id = await workload.submit_job(
                agent_id="TEST_AGENT",
                task_id="ASYNC_TEST_001",
                system_prompt="Test system prompt",
                user_prompt="Test user prompt",
            )

            assert isinstance(request_id, str)
            assert request_id

            started = await asyncio.to_thread(
                inference_started.wait, 5
            )
            assert started, "Inference did not start."

            request = workload.requests[request_id]

            assert request.status == "RUNNING"
            assert not request.result.done()

            print("PASS: Job submission returned a request ID.")
            print("PASS: Submission did not wait for inference.")
            print("PASS: Inference was running independently.")

            allow_inference_to_finish.set()

            result = await asyncio.wait_for(
                request.result, timeout=5
            )

            assert result == "Test response"
            assert request.status == "COMPLETED"

            print("PASS: Job completed successfully.")
            print("ALL ASYNC SUBMISSION TESTS PASSED.")

        finally:
            allow_inference_to_finish.set()
            await workload.close()
            coordinator.DB_PATH = original_db_path


if __name__ == "__main__":
    asyncio.run(main())
