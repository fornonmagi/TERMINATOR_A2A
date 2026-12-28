import sqlite3
import tempfile
from pathlib import Path
from types import SimpleNamespace
from contextlib import closing

import buddy_workload_coordinator as coordinator


def main():
    with tempfile.TemporaryDirectory() as temp_dir:
        test_db = Path(temp_dir) / "test_workload.sqlite3"

        original_db_path = coordinator.DB_PATH
        coordinator.DB_PATH = test_db

        try:
            coordinator.initialize_database()

            request = SimpleNamespace(
                request_id="missing-record-test",
            )

            with closing(sqlite3.connect(test_db)) as conn:
                conn.execute(
                    """
                    INSERT INTO workload_requests (
                        request_id,
                        agent_id,
                        task_id,
                        priority,
                        status,
                        submitted_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        request.request_id,
                        "test-agent",
                        "test-task",
                        0,
                        "QUEUED",
                        coordinator.utc_timestamp(),
                    ),
                )
                conn.commit()

                conn.execute(
                    "DELETE FROM workload_requests WHERE request_id = ?",
                    (request.request_id,),
                )
                conn.commit()

            workload = coordinator.BuddyWorkloadQueue(
                lambda system_prompt, user_prompt: "unused"
            )

            try:
                workload._persist_status(request, "RUNNING")
            except RuntimeError as exc:
                if "Expected to update one request record" not in str(exc):
                    raise

                print("PASS: Missing database record was detected.")
                print("PASS: _persist_status raised the expected RuntimeError.")
            else:
                raise AssertionError(
                    "_persist_status silently accepted a missing record."
                )

        finally:
            coordinator.DB_PATH = original_db_path

    print("ALL MISSING-RECORD TESTS PASSED.")


if __name__ == "__main__":
    main()