
import asyncio
import threading

from buddy_workload_coordinator import BuddyWorkloadQueue


async def main():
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
                release_first.wait(timeout=30)
                return "first response"

            second_started.set()
            return "second response"

        finally:
            with lock:
                active_count -= 1

    workload = BuddyWorkloadQueue(fake_inference)

    await workload.start()

    await workload.submit_job(
        "agent-1", "task-1", "system", "first"
    )

    await asyncio.to_thread(first_started.wait, 3)

    assert first_started.is_set()
    print("PASS: First inference started.")

    original_worker = workload.worker_task
    original_worker.cancel()

    await asyncio.sleep(0.2)

    assert workload.inference_task is not None
    assert not workload.inference_task.done()
    print("PASS: Original inference survived cancellation.")

    assert not original_worker.done()
    print("PASS: Original worker is waiting for inference.")

    release_first.set()

    try:
        await original_worker
    except asyncio.CancelledError:
        pass

    workload.worker_task = None
    await workload.start()

    print("PASS: Replacement worker started.")

    await workload.submit_job(
        "agent-2", "task-2", "system", "second"
    )

    await asyncio.to_thread(second_started.wait, 3)

    assert second_started.is_set()
    print("PASS: Second inference started.")

    await asyncio.wait_for(workload.queue.join(), timeout=5)

    assert max_active == 1
    print("PASS: Maximum concurrent inference count was 1.")

    assert execution_order == ["first", "second"]
    print("PASS: Execution order preserved.")

    print("\nALL CONCURRENT RECOVERY TESTS PASSED!")

    await workload.close()


if __name__ == "__main__":
    asyncio.run(main())
