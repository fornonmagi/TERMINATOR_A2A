
import asyncio
import threading

import pytest

from buddy_workload_coordinator import BuddyWorkloadQueue


@pytest.mark.asyncio
async def test_supervisor_tracks_active_inference():
    started = threading.Event()
    release = threading.Event()

    def fake_inference(system_prompt, user_prompt):
        started.set()
        release.wait(timeout=10)
        return "test response"

    workload = BuddyWorkloadQueue(fake_inference)
    await workload.start()

    try:
        await workload.submit_job(
            "test-agent", "first-task", "system", "first"
        )

        assert await asyncio.to_thread(started.wait, 3)
        assert workload.inference_task is not None
        assert not workload.inference_task.done()

        print("PASS: Supervisor tracks active inference.")

    finally:
        release.set()
        await workload.queue.join()
        await workload.close()


@pytest.mark.asyncio
async def test_inference_survives_worker_cancellation():
    started = threading.Event()
    release = threading.Event()

    def fake_inference(system_prompt, user_prompt):
        started.set()
        release.wait(timeout=10)
        return "test response"

    workload = BuddyWorkloadQueue(fake_inference)
    await workload.start()

    worker = workload.worker_task

    try:
        await workload.submit_job(
            "test-agent", "first-task", "system", "first"
        )

        assert await asyncio.to_thread(started.wait, 3)

        worker.cancel()

        await asyncio.sleep(0.2)

        assert not worker.done()
        assert workload.inference_task is not None
        assert not workload.inference_task.done()

        print("PASS: Inference survives worker cancellation.")

    finally:
        release.set()

        try:
            await worker
        except asyncio.CancelledError:
            pass

        workload.worker_task = None
        await workload.start()
        await workload.close()


@pytest.mark.asyncio
async def test_inference_execution_is_sequential():
    first_started = threading.Event()
    release_first = threading.Event()
    second_started = threading.Event()

    lock = threading.Lock()
    active_count = 0
    max_active = 0
    execution_order = []

    def fake_inference(system_prompt, user_prompt):
        nonlocal active_count, max_active

        with lock:
            active_count += 1
            max_active = max(max_active, active_count)
            execution_order.append(user_prompt)

        try:
            if user_prompt == "first":
                first_started.set()
                release_first.wait(timeout=10)
                return "first response"

            second_started.set()
            return "second response"

        finally:
            with lock:
                active_count -= 1

    workload = BuddyWorkloadQueue(fake_inference)
    await workload.start()

    try:
        await workload.submit_job(
            "test-agent", "first-task", "system", "first"
        )

        assert await asyncio.to_thread(first_started.wait, 3)

        await workload.submit_job(
            "test-agent", "second-task", "system", "second"
        )

        await asyncio.sleep(0.3)

        assert not second_started.is_set()
        print("PASS: Second inference waits for first.")

        release_first.set()

        assert await asyncio.to_thread(second_started.wait, 3)

        await asyncio.wait_for(workload.queue.join(), timeout=5)

        assert max_active == 1
        assert execution_order == ["first", "second"]

        print("PASS: Maximum concurrency remained 1.")
        print("PASS: FIFO execution order preserved.")

    finally:
        release_first.set()
        await workload.queue.join()
        await workload.close()
