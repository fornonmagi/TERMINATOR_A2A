
"""Active inference cancellation tests for Buddy Workload Coordinator."""

import asyncio
import sqlite3
import tempfile
import threading
import time

from contextlib import closing
from pathlib import Path

import buddy_workload_coordinator as coordinator


first_worker_started = threading.Event()
release_first_worker = threading.Event()
second_worker_started = threading.Event()
release_second_worker = threading.Event()

execution_order = []
active_count = 0
maximum_active = 0
tracking_lock = threading.Lock()


def simulated_inference(system_prompt, user_prompt):
    """Simulate two inference requests with controlled release."""

    global active_count, maximum_active

    with tracking_lock:
        active_count += 1
        maximum_active = max(maximum_active, active_count)
        execution_order.append(user_prompt)

    try:
        if user_prompt == "FIRST REQUEST":
            first_worker_started.set()

            if not release_first_worker.wait(timeout=10):
                raise TimeoutError("First simulated worker timed out.")

        elif user_prompt == "SECOND REQUEST":
            second_worker_started.set()

            if not release_second_worker.wait(timeout=10):
                raise TimeoutError("Second simulated worker timed out.")

        return f"SIMULATED RESPONSE: {user_prompt}"

    finally:
        with tracking_lock:
            active_count -= 1


async def main():
    with tempfile.TemporaryDirectory() as temp_dir:
        coordinator.DB_PATH = Path(temp_dir) / "active_cancel_test.sqlite3"
        coordinator.initialize_database()

        workload = coordinator.BuddyWorkloadQueue(
            simulated_inference
        )

        await workload.start()

        try:
            first_request = asyncio.create_task(
                workload.submit(
                    "TestBuddy1",
                    "FirstTask",
                    "Test system",
                    "FIRST REQUEST",
                )
            )

            if not await asyncio.to_thread(
                first_worker_started.wait, 5
            ):
                raise AssertionError("First inference did not start.")

            print("PASS: First inference entered RUNNING state.")

            first_request.cancel()

            try:
                await first_request
            except asyncio.CancelledError:
                print("PASS: Active request cancellation returned.")

            with closing(sqlite3.connect(coordinator.DB_PATH)) as conn:
                first_status = conn.execute(
                    "SELECT status FROM workload_requests "
                    "WHERE task_id = ?",
                    ("FirstTask",),
                ).fetchone()[0]

            if first_status != "CANCEL_REQUESTED":
                raise AssertionError(
                    f"Expected CANCEL_REQUESTED; got {first_status}."
                )

            print("PASS: Active request recorded as CANCEL_REQUESTED.")

            second_request = asyncio.create_task(
                workload.submit(
                    "TestBuddy2",
                    "SecondTask",
                    "Test system",
                    "SECOND REQUEST",
                )
            )

            second_started_early = await asyncio.to_thread(
                second_worker_started.wait, 0.25
            )

            if second_started_early:
                raise AssertionError(
                    "Second inference started before first worker finished."
                )

            print("PASS: Second inference waited for first worker.")

            release_first_worker.set()

            if not await asyncio.to_thread(
                second_worker_started.wait, 5
            ):
                raise AssertionError("Second inference did not start.")

            print("PASS: Second inference started after first worker finished.")

            with closing(sqlite3.connect(coordinator.DB_PATH)) as conn:
                first_status = conn.execute(
                    "SELECT status FROM workload_requests "
                    "WHERE task_id = ?",
                    ("FirstTask",),
                ).fetchone()[0]

            if first_status != "CANCELED":
                raise AssertionError(
                    f"Expected CANCELED after worker release; got {first_status}."
                )

            print("PASS: First request finalized as CANCELED.")

            if maximum_active != 1:
                raise AssertionError(
                    f"Expected one active inference; got {maximum_active}."
                )

            print("PASS: Inference concurrency never exceeded one.")

            release_second_worker.set()
            second_result = await second_request

            if second_result != "SIMULATED RESPONSE: SECOND REQUEST":
                raise AssertionError("Second request returned an incorrect result.")

            await workload.queue.join()

            if execution_order != ["FIRST REQUEST", "SECOND REQUEST"]:
                raise AssertionError(
                    f"Unexpected execution order: {execution_order}"
                )

            print("PASS: Inference requests executed in the correct order.")
            print("ALL ACTIVE CANCELLATION TESTS PASSED.")

        finally:
            release_first_worker.set()
            release_second_worker.set()
            await workload.close()


if __name__ == "__main__":
    asyncio.run(main())
