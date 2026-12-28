
import asyncio
import tempfile
import threading
from pathlib import Path

import buddy_workload_coordinator as coordinator


async def main():
    original_db_path = coordinator.DB_PATH

    with tempfile.TemporaryDirectory() as temp_dir:
        coordinator.DB_PATH = Path(temp_dir) / "cancel_test.sqlite3"
        coordinator.initialize_database()

        inference_started = threading.Event()

        def fake_inference(system_prompt, user_prompt):
            inference_started.set()
            return "Unexpected inference"

        workload = coordinator.BuddyWorkloadQueue(fake_inference)

        try:
            await workload.start()

            request_id = await workload.submit_job(
                agent_id="TEST_AGENT",
                task_id="CANCEL_TEST_001",
                system_prompt="Test system",
                user_prompt="Test user",
            )

            assert workload.get_status(request_id) == "QUEUED"

            canceled = await workload.cancel_request(request_id)

            assert canceled is True
            assert workload.get_status(request_id) == "CANCELED"

            await asyncio.wait_for(workload.queue.join(), timeout=5)

            assert not inference_started.is_set()

            result = await workload.get_result(request_id)
            assert result is None

            print("PASS: Queued job cancellation succeeded.")
            print("PASS: Canceled job never reached inference.")
            print("PASS: Final status is CANCELED.")
            print("PASS: Canceled job has no result.")
            print("ALL QUEUED CANCELLATION TESTS PASSED.")

        finally:
            await workload.close()
            coordinator.DB_PATH = original_db_path


if __name__ == "__main__":
    asyncio.run(main())
