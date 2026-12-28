
"""Tests for the Buddy Workload Coordinator FIFO engine."""

import asyncio
import sqlite3
import tempfile
import threading
import time

from pathlib import Path
from contextlib import closing
import buddy_workload_coordinator as coordinator


active_count = 0
maximum_active = 0
execution_order = []
tracking_lock = threading.Lock()


def simulated_inference(system_prompt, user_prompt):
    """Simulate model inference without using Ollama."""

    global active_count, maximum_active

    with tracking_lock:
        active_count += 1
        maximum_active = max(maximum_active, active_count)
        execution_order.append(user_prompt)

    time.sleep(0.25)

    with tracking_lock:
        active_count -= 1

    return f"SIMULATED RESPONSE: {user_prompt}"


async def main():
    global active_count, maximum_active

    with tempfile.TemporaryDirectory() as temp_dir:
        coordinator.DB_PATH = Path(temp_dir) / "test_workload.sqlite3"
        coordinator.initialize_database()

        workload = coordinator.BuddyWorkloadQueue(
            simulated_inference
        )

        await workload.start()

        try:
            requests = [
                asyncio.create_task(
                    workload.submit(
                        agent_id=f"TestBuddy{i}",
                        task_id=f"TestTask{i}",
                        system_prompt="Test system prompt",
                        user_prompt=f"Request {i}",
                    )
                )
                for i in range(1, 4)
            ]

            results = await asyncio.gather(*requests)

        finally:
            await workload.close()

        expected_order = [
            "Request 1",
            "Request 2",
            "Request 3",
        ]

        expected_results = [
            f"SIMULATED RESPONSE: {item}"
            for item in expected_order
        ]

        if execution_order != expected_order:
            raise AssertionError(
                f"FIFO order incorrect: {execution_order}"
            )

        print("PASS: Requests executed in FIFO order.")

        if maximum_active != 1:
            raise AssertionError(
                f"Expected one active inference; got {maximum_active}"
            )

        print("PASS: Only one inference ran at a time.")

        if results != expected_results:
            raise AssertionError(
                f"Unexpected results: {results}"
            )

        print("PASS: All three responses returned correctly.")

        with closing(sqlite3.connect(coordinator.DB_PATH)) as conn:
            completed = conn.execute(
                "SELECT COUNT(*) FROM workload_requests "
                "WHERE status = 'COMPLETED'"
            ).fetchone()[0]

        if completed != 3:
            raise AssertionError(
                f"Expected 3 completed records; found {completed}"
            )

        print("PASS: All three requests recorded as COMPLETED.")
        print("ALL FIFO TESTS PASSED.")


if __name__ == "__main__":
    asyncio.run(main())
