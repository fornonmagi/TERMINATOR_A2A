
"""Queued and active cancellation tests for Buddy Workload Coordinator."""

import asyncio
import sqlite3
import tempfile
import threading
import time

from contextlib import closing
from pathlib import Path

import buddy_workload_coordinator as coordinator


worker_started = threading.Event()
release_worker = threading.Event()
executed_requests = []


def simulated_inference(system_prompt, user_prompt):
    """Hold the inference worker until the test releases it."""

    executed_requests.append(user_prompt)

    if user_prompt == "BLOCKING REQUEST":
        worker_started.set()

        if not release_worker.wait(timeout=10):
            raise TimeoutError("Simulated inference timed out.")

    return f"SIMULATED RESPONSE: {user_prompt}"


async def main():
    with tempfile.TemporaryDirectory() as temp_dir:
        coordinator.DB_PATH = Path(temp_dir) / "cancel_test.sqlite3"
        coordinator.initialize_database()

        workload = coordinator.BuddyWorkloadQueue(
            simulated_inference
        )

        await workload.start()

        try:
            first_request = asyncio.create_task(
                workload.submit(
                    "TestBuddy1",
                    "BlockingTask",
                    "Test system",
                    "BLOCKING REQUEST",
                )
            )

            if not await asyncio.to_thread(
                worker_started.wait, 5
            ):
                raise AssertionError("Blocking inference did not start.")

            print("PASS: First request entered RUNNING state.")

            second_request = asyncio.create_task(
                workload.submit(
                    "TestBuddy2",
                    "CanceledTask",
                    "Test system",
                    "QUEUED REQUEST",
                )
            )

            await asyncio.sleep(0.1)

            second_request.cancel()

            try:
                await second_request
            except asyncio.CancelledError:
                print("PASS: Queued request cancellation returned.")

            with closing(sqlite3.connect(coordinator.DB_PATH)) as conn:
                status = conn.execute(
                    "SELECT status FROM workload_requests "
                    "WHERE task_id = ?",
                    ("CanceledTask",),
                ).fetchone()[0]

            if status != "CANCELED":
                raise AssertionError(
                    f"Queued request status was {status}."
                )

            print("PASS: Queued request recorded as CANCELED.")

            release_worker.set()
            first_result = await first_request

            if first_result != "SIMULATED RESPONSE: BLOCKING REQUEST":
                raise AssertionError("First request returned an incorrect result.")

            await workload.queue.join()

            if "QUEUED REQUEST" in executed_requests:
                raise AssertionError(
                    "Canceled request incorrectly reached inference."
                )

            print("PASS: Canceled request never reached inference.")
            print("ALL QUEUED CANCELLATION TESTS PASSED.")

        finally:
            release_worker.set()
            await workload.close()


if __name__ == "__main__":
    asyncio.run(main())


