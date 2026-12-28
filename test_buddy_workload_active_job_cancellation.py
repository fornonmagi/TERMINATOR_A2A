
import asyncio
import tempfile
import threading
from pathlib import Path

import buddy_workload_coordinator as coordinator


async def main():
    original_db_path = coordinator.DB_PATH

    with tempfile.TemporaryDirectory() as temp_dir:
        coordinator.DB_PATH = Path(temp_dir) / "active_cancel_test.sqlite3"
        coordinator.initialize_database()

        first_started = threading.Event()
        release_first = threading.Event()
        second_started = threading.Event()
        execution_order = []
        order_lock = threading.Lock()

        def fake_inference(system_prompt, user_prompt):
            with order_lock:
                execution_order.append(user_prompt)

            if user_prompt == "FIRST_JOB":
                first_started.set()
                if not release_first.wait(timeout=10):
                    raise TimeoutError("First inference timed out.")
                return "First response"

            if user_prompt == "SECOND_JOB":
                second_started.set()
                return "Second response"

            raise ValueError("Unexpected test prompt.")

        workload = coordinator.BuddyWorkloadQueue(fake_inference)

        try:
            await workload.start()

            first_id = await workload.submit_job(
                agent_id="TEST_AGENT",
                task_id="ACTIVE_CANCEL_001",
                system_prompt="Test system",
                user_prompt="FIRST_JOB",
            )

            started = await asyncio.to_thread(first_started.wait, 5)
            assert started, "First inference did not start."

            assert workload.get_status(first_id) == "RUNNING"

            canceled = await workload.cancel_request(first_id)
            assert canceled is True
            assert workload.get_status(first_id) == "CANCEL_REQUESTED"

            second_id = await workload.submit_job(
                agent_id="TEST_AGENT",
                task_id="ACTIVE_CANCEL_002",
                system_prompt="Test system",
                user_prompt="SECOND_JOB",
            )

            await asyncio.sleep(0.25)

            assert not second_started.is_set()
            assert execution_order == ["FIRST_JOB"]

            print("PASS: Active cancellation request was accepted.")
            print("PASS: First job entered CANCEL_REQUESTED.")
            print("PASS: Second inference remained blocked.")

            release_first.set()

            second_began = await asyncio.to_thread(
                second_started.wait, 5
            )
            assert second_began, "Second inference did not start."

            assert workload.get_status(first_id) == "CANCELED"

            for _ in range(100):
                if workload.get_status(second_id) == "COMPLETED":
                    break
                await asyncio.sleep(0.05)

            assert workload.get_status(second_id) == "COMPLETED"
            assert execution_order == ["FIRST_JOB", "SECOND_JOB"]

            assert await workload.get_result(first_id) is None
            assert await workload.get_result(second_id) == "Second response"

            print("PASS: First job finalized as CANCELED.")
            print("PASS: Second job started only after first inference ended.")
            print("PASS: Second job completed and returned its response.")
            print("ALL ACTIVE CANCELLATION TESTS PASSED.")

        finally:
            release_first.set()
            await workload.close()
            coordinator.DB_PATH = original_db_path


if __name__ == "__main__":
    asyncio.run(main())
