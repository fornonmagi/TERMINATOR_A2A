import asyncio
import tempfile
from contextlib import closing
from pathlib import Path

import buddy_workload_coordinator as coordinator


async def main():
    with tempfile.TemporaryDirectory() as temp_dir:
        test_db = Path(temp_dir) / "test_workload.sqlite3"

        original_db_path = coordinator.DB_PATH
        coordinator.DB_PATH = test_db

        workload = None

        try:
            coordinator.initialize_database()

            workload = coordinator.BuddyWorkloadQueue(
                lambda system_prompt, user_prompt: "unused"
            )

            await workload.start()

            request_id = await workload.submit_job(
                "test-agent",
                "test-task",
                "system prompt",
                "user prompt",
            )

            request = workload.requests[request_id]

            # Simulate a database failure during cancellation.
            original_persist_status = workload._persist_status

            def failing_persist_status(request, status, error=None):
                if status == "CANCELED":
                    raise sqlite3.OperationalError(
                        "Simulated database write failure."
                    )
                return original_persist_status(request, status, error)

            import sqlite3
            workload._persist_status = failing_persist_status

            try:
                await workload.cancel_request(request_id)
            except sqlite3.OperationalError:
                print("PASS: Database failure was raised.")
            else:
                raise AssertionError(
                    "Cancellation unexpectedly succeeded."
                )

            assert request.status == "QUEUED"
            print("PASS: Request remained QUEUED.")

            assert not request.result.done()
            print("PASS: Result future remained unfinished.")

        finally:
            if workload is not None:
                await workload.close()

            coordinator.DB_PATH = original_db_path

    print("ALL CANCELLATION PERSISTENCE TESTS PASSED.")


if __name__ == "__main__":
    asyncio.run(main())