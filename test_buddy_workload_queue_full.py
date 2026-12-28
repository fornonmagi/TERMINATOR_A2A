import asyncio
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import buddy_workload_coordinator as coordinator


async def run_test():
    original_db_path = coordinator.DB_PATH
    original_queue_size = coordinator.MAX_QUEUE_SIZE

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            coordinator.DB_PATH = Path(temp_dir) / "test.sqlite3"
            coordinator.MAX_QUEUE_SIZE = 1

            coordinator.initialize_database()

            def fake_inference(system_prompt, user_prompt):
                return "Test response"

            workload = coordinator.BuddyWorkloadQueue(fake_inference)

            # Fill the queue without starting the worker.
            first_request = coordinator.WorkloadRequest(
                request_id="queue-fill-test",
                agent_id="test-agent",
                task_id="first-request",
                system_prompt="Test system",
                user_prompt="First request",
                priority=0,
                submitted_at=coordinator.utc_timestamp(),
                result=asyncio.get_running_loop().create_future(),
            )

            workload.queue.put_nowait(first_request)

            # Start the worker task so submit() accepts the request.
            workload.worker_task = asyncio.create_task(asyncio.sleep(3600))

            try:
                try:
                    await workload.submit(
                        agent_id="test-agent",
                        task_id="queue-full-test",
                        system_prompt="Test system",
                        user_prompt="This request should be rejected.",
                    )
                except RuntimeError as exc:
                    assert "queue is full" in str(exc).lower()
                    print("PASS: Full queue rejected the additional request.")
                else:
                    raise AssertionError("Expected queue-full rejection.")

                assert workload.queue.qsize() == 1
                print("PASS: Existing queued request remained untouched.")

                with closing(sqlite3.connect(coordinator.DB_PATH)) as conn:
                    row = conn.execute(
                        """
                        SELECT status
                        FROM workload_requests
                        WHERE task_id = ?
                        """,
                        ("queue-full-test",),
                    ).fetchone()

                assert row is not None, "Rejected request was not recorded."
                assert row[0] == "FAILED", f"Unexpected status: {row[0]}"

                print("PASS: Rejected request recorded as FAILED.")
                print("ALL QUEUE-FULL TESTS PASSED.")

            finally:
                workload.worker_task.cancel()
                try:
                    await workload.worker_task
                except asyncio.CancelledError:
                    pass

    finally:
        coordinator.DB_PATH = original_db_path
        coordinator.MAX_QUEUE_SIZE = original_queue_size


if __name__ == "__main__":
    asyncio.run(run_test())