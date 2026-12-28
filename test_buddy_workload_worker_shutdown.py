import asyncio
import sqlite3
import threading
import tempfile
from pathlib import Path
from contextlib import closing

import buddy_workload_coordinator as coordinator


async def main():
    original_db_path = coordinator.DB_PATH

    with tempfile.TemporaryDirectory() as temp_dir:
        test_db = Path(temp_dir) / "worker_shutdown_test.sqlite3"
        coordinator.DB_PATH = test_db

        try:
            coordinator.initialize_database()

            inference_started = threading.Event()

            def blocking_inference(system_prompt, user_prompt):
                inference_started.set()
                threading.Event().wait(5)
                return "test response"

            workload = coordinator.BuddyWorkloadQueue(blocking_inference)
            await workload.start()

            first_id = await workload.submit_job(
                "test-agent", "first-task", "system", "first"
            )

            await asyncio.to_thread(inference_started.wait, 3)

            assert inference_started.is_set()
            print("PASS: First request entered inference.")

            second_id = await workload.submit_job(
                "test-agent", "second-task", "system", "second"
            )

            worker = workload.worker_task
            worker.cancel()

            try:
                await worker
            except asyncio.CancelledError:
                pass

            assert worker.done()
            print("PASS: Worker terminated unexpectedly.")

            await asyncio.wait_for(workload.close(), timeout=2)
            print("PASS: Shutdown returned without hanging.")

            assert workload.worker_task is None
            print("PASS: Worker task reference was cleared.")

            second_request = workload.requests[second_id]

            assert second_request.status == "INTERRUPTED_BY_RESTART"
            print("PASS: Abandoned request marked INTERRUPTED_BY_RESTART.")

            assert second_request.result.done()
            assert isinstance(second_request.result.exception(), RuntimeError)
            print("PASS: Abandoned request received an interruption error.")

            assert workload.queue.empty()
            print("PASS: Abandoned request removed from queue.")

            with closing(sqlite3.connect(test_db)) as conn:
                row = conn.execute(
                    "SELECT status FROM workload_requests WHERE request_id = ?",
                    (second_id,),
                ).fetchone()

            assert row is not None
            assert row[0] == "INTERRUPTED_BY_RESTART"
            print("PASS: Database recorded INTERRUPTED_BY_RESTART.")

            print("ALL WORKER RECOVERY TESTS PASSED.")

            await asyncio.sleep(5)

        finally:
            coordinator.DB_PATH = original_db_path


if __name__ == "__main__":
    asyncio.run(main())