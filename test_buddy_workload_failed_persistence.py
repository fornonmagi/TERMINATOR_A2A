import asyncio

from buddy_workload_coordinator import BuddyWorkloadQueue


async def main():
    def failing_inference(system_prompt, user_prompt):
        raise ValueError("Simulated inference failure")

    workload = BuddyWorkloadQueue(failing_inference)
    await workload.start()

    original_persist_status = workload._persist_status

    def failing_persist_status(request, status, error=None):
        if status == "FAILED":
            raise RuntimeError("Simulated FAILED persistence failure")

        return original_persist_status(request, status, error)

    workload._persist_status = failing_persist_status

    request_id = await workload.submit_job(
        agent_id="test-agent",
        task_id="failed-persistence-test",
        system_prompt="Test system prompt",
        user_prompt="Test user prompt",
    )

    await workload.queue.join()

    request = workload.requests[request_id]

    assert request.status == "RUNNING"
    print("PASS: Request was not falsely marked FAILED.")

    assert request.result.done()
    print("PASS: Result future received an error.")

    error = request.result.exception()
    assert isinstance(error, RuntimeError)
    assert "could not be persisted" in str(error).lower()
    print("PASS: Persistence failure was reported.")

    assert workload.worker_task is not None
    assert not workload.worker_task.done()
    print("PASS: Worker remained alive after both failures.")

    workload._persist_status = original_persist_status

    await workload.close()

    print("ALL FAILED PERSISTENCE TESTS PASSED.")


if __name__ == "__main__":
    asyncio.run(main())