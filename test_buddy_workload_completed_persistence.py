import asyncio

from buddy_workload_coordinator import BuddyWorkloadQueue


async def main():
    inference_calls = []

    def fake_inference(system_prompt, user_prompt):
        inference_calls.append(user_prompt)
        return "Successful inference response"

    workload = BuddyWorkloadQueue(fake_inference)
    await workload.start()

    original_persist_status = workload._persist_status

    def failing_persist_status(request, status, error=None):
        if status == "COMPLETED":
            raise RuntimeError("Simulated COMPLETED persistence failure")

        return original_persist_status(request, status, error)

    workload._persist_status = failing_persist_status

    request_id = await workload.submit_job(
        agent_id="test-agent",
        task_id="completed-persistence-test",
        system_prompt="Test system prompt",
        user_prompt="Test user prompt",
    )

    await workload.queue.join()

    request = workload.requests[request_id]

    assert len(inference_calls) == 1
    print("PASS: Inference completed successfully.")

    assert request.status == "RUNNING"
    print("PASS: Request was not falsely marked COMPLETED.")

    assert request.result.done()
    print("PASS: Result future received an error.")

    assert isinstance(request.result.exception(), RuntimeError)
    print("PASS: Completion persistence error was delivered.")

    assert workload.worker_task is not None
    assert not workload.worker_task.done()
    print("PASS: Worker remained alive after persistence failure.")

    workload._persist_status = original_persist_status

    await workload.close()

    print("ALL COMPLETED PERSISTENCE TESTS PASSED.")


if __name__ == "__main__":
    asyncio.run(main())