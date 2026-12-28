
import asyncio
import tempfile
import threading
from pathlib import Path

import buddy_workload_coordinator as coordinator


async def main():
    original_db_path = coordinator.DB_PATH

    with tempfile.TemporaryDirectory() as temp_dir:
        coordinator.DB_PATH = Path(temp_dir) / "retrieval_test.sqlite3"
        coordinator.initialize_database()

        inference_release = threading.Event()
        inference_started = threading.Event()

        def fake_inference(system_prompt, user_prompt):
            inference_started.set()

            if not inference_release.wait(timeout=5):
                raise TimeoutError("Test inference timed out.")

            return "Retrieved test response"

        workload = coordinator.BuddyWorkloadQueue(fake_inference)

        try:
            await workload.start()

            request_id = await workload.submit_job(
                agent_id="TEST_AGENT",
                task_id="RETRIEVAL_TEST_001",
                system_prompt="Test system",
                user_prompt="Test user",
            )

            assert workload.get_status(request_id) == "QUEUED"

            started = await asyncio.to_thread(
                inference_started.wait, 5
            )
            assert started, "Inference did not start."

            assert workload.get_status(request_id) == "RUNNING"
            assert await workload.get_result(request_id) is None

            print("PASS: Status reports QUEUED and RUNNING correctly.")
            print("PASS: Unfinished result is not exposed.")

            inference_release.set()

            for _ in range(100):
                if workload.get_status(request_id) == "COMPLETED":
                    break
                await asyncio.sleep(0.05)

            assert workload.get_status(request_id) == "COMPLETED"

            result = await workload.get_result(request_id)
            assert result == "Retrieved test response"

            print("PASS: Completed result retrieved correctly.")

            assert workload.get_status("UNKNOWN_REQUEST") is None
            assert await workload.get_result("UNKNOWN_REQUEST") is None

            print("PASS: Unknown request IDs handled safely.")
            print("ALL RETRIEVAL TESTS PASSED.")

        finally:
            inference_release.set()
            await workload.close()
            coordinator.DB_PATH = original_db_path


if __name__ == "__main__":
    asyncio.run(main())
