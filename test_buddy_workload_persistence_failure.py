import asyncio
import tempfile
from pathlib import Path

import buddy_workload_coordinator as coordinator


async def run_test():
    original_db_path = coordinator.DB_PATH
    inference_calls = []

    def fake_inference(system_prompt, user_prompt):
        inference_calls.append(user_prompt)
        return "Unexpected inference execution"

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            coordinator.DB_PATH = Path(temp_dir) / "missing" / "test.sqlite3"

            workload = coordinator.BuddyWorkloadQueue(fake_inference)
            await workload.start()

            try:
                try:
                    await workload.submit(
                        agent_id="test-agent",
                        task_id="database-failure-test",
                        system_prompt="Test system",
                        user_prompt="This request must not execute.",
                    )
                except Exception:
                    pass
                else:
                    raise AssertionError("Expected database persistence failure.")

                assert workload.queue.empty(), "Request entered queue despite database failure."
                assert not inference_calls, "Inference ran despite database failure."

                print("PASS: Database failure prevented request submission.")
                print("PASS: Failed request never entered the queue.")
                print("PASS: Inference was never called.")
                print("ALL DATABASE FAILURE TESTS PASSED.")

            finally:
                await workload.close()

    finally:
        coordinator.DB_PATH = original_db_path


if __name__ == "__main__":
    asyncio.run(run_test())