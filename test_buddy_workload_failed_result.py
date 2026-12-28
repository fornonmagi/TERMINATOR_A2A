
import asyncio
import tempfile
from pathlib import Path

import buddy_workload_coordinator as coordinator


async def main():
    original_db_path = coordinator.DB_PATH

    with tempfile.TemporaryDirectory() as temp_dir:
        coordinator.DB_PATH = Path(temp_dir) / "failed_result_test.sqlite3"
        coordinator.initialize_database()

        workload = coordinator.BuddyWorkloadQueue(
            lambda system, user: "unused"
        )

        try:
            loop = asyncio.get_running_loop()

            pending_request = coordinator.WorkloadRequest(
                request_id="PENDING_FAILURE_TEST",
                agent_id="TEST_AGENT",
                task_id="PENDING_FAILURE",
                system_prompt="Test",
                user_prompt="Test",
                priority=0,
                submitted_at=coordinator.utc_timestamp(),
                result=loop.create_future(),
                status="FAILED",
            )

            workload.requests[pending_request.request_id] = pending_request

            result = await workload.get_result(
                pending_request.request_id
            )

            assert result is None
            print("PASS: Unfinished failed future returns safely.")

            failed_request = coordinator.WorkloadRequest(
                request_id="COMPLETED_FAILURE_TEST",
                agent_id="TEST_AGENT",
                task_id="COMPLETED_FAILURE",
                system_prompt="Test",
                user_prompt="Test",
                priority=0,
                submitted_at=coordinator.utc_timestamp(),
                result=loop.create_future(),
                status="FAILED",
            )

            failed_request.result.set_exception(
                RuntimeError("Expected test failure")
            )

            workload.requests[failed_request.request_id] = failed_request

            result = await workload.get_result(
                failed_request.request_id
            )

            assert isinstance(result, RuntimeError)
            assert str(result) == "Expected test failure"

            print("PASS: Completed failed future returns its exception.")

            unknown_result = await workload.get_result("UNKNOWN_REQUEST")
            assert unknown_result is None

            print("PASS: Unknown request returns None.")
            print("ALL FAILED-RESULT TESTS PASSED.")

        finally:
            coordinator.DB_PATH = original_db_path


if __name__ == "__main__":
    asyncio.run(main())
