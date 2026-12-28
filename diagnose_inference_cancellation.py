
import asyncio
import threading

from buddy_workload_coordinator import BuddyWorkloadQueue


async def main():
    started = threading.Event()
    release = threading.Event()

    def fake_inference(system_prompt, user_prompt):
        started.set()
        release.wait(timeout=30)
        return "diagnostic response"

    workload = BuddyWorkloadQueue(fake_inference)

    await workload.start()

    await workload.submit_job(
        "diagnostic-agent",
        "diagnostic-task",
        "system",
        "first"
    )

    await asyncio.to_thread(started.wait, 3)

    print("Inference started:", started.is_set())
    print("Inference task:", workload.inference_task)
    print("Worker task:", workload.worker_task)

    worker = workload.worker_task
    worker.cancel()

    await asyncio.sleep(0.2)

    print("\nAFTER CANCELLATION")
    print("Worker done:", worker.done())
    print("Inference task:", workload.inference_task)
    print(
        "Inference still running:",
        workload.inference_task is not None
        and not workload.inference_task.done()
    )

    release.set()

    await asyncio.sleep(0.5)

    print("\nAFTER RELEASE")
    print("Worker done:", worker.done())
    print("Inference task:", workload.inference_task)

    if worker.done():
        try:
            await worker
        except asyncio.CancelledError:
            print("Worker cancellation confirmed.")

    workload.worker_task = None

    await workload.start()

    print("Replacement worker started:", not workload.worker_task.done())

    await workload.close()


if __name__ == "__main__":
    asyncio.run(main())
