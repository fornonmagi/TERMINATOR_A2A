
import asyncio
import threading
import httpx

import buddy_runtime as r

from a2a.client import (
    A2ACardResolver,
    ClientConfig,
    create_client,
)

from a2a.helpers import new_text_message

from a2a.types import (
    Role,
    SendMessageRequest,
    CancelTaskRequest,
    GetTaskRequest,
    TaskState,
)
from a2a.utils.errors import TaskNotCancelableError

HOST = "127.0.0.1"
PORT = 5012

BUDDY = {
    "buddy_id": "CANCELLATION_TEST_ONLY",
    "name": "DocQualityBuddy-CancelTest",
    "specialty": "Documentation Review",
    "system_prompt": (
        "You are a documentation quality specialist. "
        "Review documentation for clarity and consistency."
    ),
    "port": PORT,
    "status": "approved",
}


# Test tracking
status_events = []
ollama_calls = []
captured = {}

active_event = None

# Thread-safe controls for simulated Ollama
ollama_started = threading.Event()
ollama_release = threading.Event()


# Preserve original runtime functions
RealServer = r.uvicorn.Server
real_set_runtime_status = r.set_runtime_status
real_ollama_chat = r.core.ollama_chat


# Simulated Ollama deliberately waits for cancellation.
def simulated_ollama(system_prompt, user_prompt):
    ollama_calls.append(True)

    print("\nSIMULATED OLLAMA STARTED")

    ollama_started.set()

    if not ollama_release.wait(timeout=30):
        raise TimeoutError(
            "Simulated Ollama was not released."
        )

    print("Simulated Ollama released.")

    return "Simulated documentation review completed."


# Capture the actual Uvicorn server.
def capture_server(config):
    server = RealServer(config)
    captured["server"] = server
    return server


# Intercept runtime status changes.
# Production database remains untouched.
def capture_status(buddy_id, status):
    status_events.append((buddy_id, status))

    if status == "active" and active_event is not None:
        active_event.set()


def extract_task(response):
    obj = getattr(response, "root", response)

    nested_task = getattr(obj, "task", None)

    if nested_task is not None:
        return nested_task

    return obj


# Install test instrumentation.
# Privacy screening remains REAL.
r.uvicorn.Server = capture_server
r.set_runtime_status = capture_status
r.core.ollama_chat = simulated_ollama


async def main():
    global active_event

    active_event = asyncio.Event()

    server_task = asyncio.create_task(
        r.run_buddy_server(BUDDY)
    )

    stream_task = None

    try:
        # Wait for verified server activation.
        await asyncio.wait_for(
            active_event.wait(),
            timeout=30,
        )

        print("\nPASS: Test server became ACTIVE.")

        timeout = httpx.Timeout(
            600.0,
            connect=15.0,
        )

        async with httpx.AsyncClient(
            timeout=timeout
        ) as http_client:

            # Discover the actual Agent Card.
            resolver = A2ACardResolver(
                httpx_client=http_client,
                base_url=f"http://{HOST}:{PORT}",
            )

            card = await resolver.get_agent_card()

            print(
                f"PASS: Agent card discovered: {card.name}"
            )

            # Establish streaming A2A client.
            client = await create_client(
                agent=card,
                client_config=ClientConfig(
                    streaming=True,
                    httpx_client=http_client,
                ),
            )

            prompt = (
                "Review this procedure:\n\n"
                "The operator must verify the equipment "
                "before beginning maintenance."
            )

            message = new_text_message(
                prompt,
                role=Role.ROLE_USER,
            )

            request = SendMessageRequest(
                message=message
            )

            responses = []
            task_information = {}
            task_ready = asyncio.Event()

            # Consume the streaming A2A response.
            async def consume_stream():
                async for response in client.send_message(
                    request
                ):
                    responses.append(response)

                    task = extract_task(response)

                    task_id = getattr(
                        task,
                        "id",
                        None,
                    )

                    if task_id and not task_ready.is_set():
                        task_information["id"] = task_id
                        task_ready.set()

            stream_task = asyncio.create_task(
                consume_stream()
            )

            # Wait until A2A provides a task ID.
            await asyncio.wait_for(
                task_ready.wait(),
                timeout=20,
            )

            task_id = task_information["id"]

            print(f"PASS: A2A task created: {task_id}")

            # Wait until the simulated model is actually running.
            started = await asyncio.wait_for(
                asyncio.to_thread(
                    ollama_started.wait,
                    20,
                ),
                timeout=25,
            )

            if not started:
                raise AssertionError(
                    "Simulated Ollama never started."
                )

            print(
                "PASS: Simulated Ollama is running."
            )

            # Send the real A2A cancellation request.
            print("\nSENDING A2A CANCELLATION REQUEST")

            cancelled_task = await asyncio.wait_for(
                client.cancel_task(
                    CancelTaskRequest(id=task_id)
                ),
                timeout=15,
            )

            actual_state = cancelled_task.status.state

            print(
                f"Returned task state: {actual_state}"
            )

            if actual_state != TaskState.TASK_STATE_CANCELED:
                raise AssertionError(
                    "Task did not reach CANCELED. "
                    f"Actual state: {actual_state}"
                )

            print(
                "PASS: A2A cancellation returned CANCELED."
            )

            # Release the simulated worker thread.
            ollama_release.set()

            # Allow the streaming request to finish.
            try:
                await asyncio.wait_for(
                    stream_task,
                    timeout=20,
                )

                print(
                    "PASS: A2A response stream finished."
                )

            except Exception as exc:
                print(
                    "Stream ended after cancellation:",
                    type(exc).__name__,
                )
            # Verify a second cancellation is rejected.
            try:
                await client.cancel_task(
                    CancelTaskRequest(id=task_id)
                )

                raise AssertionError(
                    "Second cancellation unexpectedly succeeded."
                )

            except TaskNotCancelableError:
                print(
                    "PASS: Second cancellation correctly rejected."
                )

            # Confirm task remains canceled.
            final_task = await client.get_task(
                GetTaskRequest(id=task_id)
            )

            if final_task.status.state != TaskState.TASK_STATE_CANCELED:
                raise AssertionError(
                    "Task state changed after second cancellation."
                )

            print(
                "PASS: Task remains CANCELED after second cancellation."
            )
            # Confirm the model was invoked exactly once.
            if len(ollama_calls) != 1:
                raise AssertionError(
                    "Expected one simulated Ollama call. "
                    f"Actual calls: {len(ollama_calls)}"
                )

            # Re-read task after worker completion.
            final_task = await client.get_task(
                GetTaskRequest(id=task_id)
            )

            final_state = final_task.status.state

            print(
                f"Task state after worker release: {final_state}"
            )

            if final_state != TaskState.TASK_STATE_CANCELED:
                raise AssertionError(
                    "Terminal-state integrity failure: "
                    "task changed after cancellation. "
                    f"Final state: {final_state}"
                )

            print(
                "PASS: Task remained CANCELED after worker release."
            )

            print(
                "PASS: Simulated Ollama called exactly once."
            )

            print("\nALL CANCELLATION TESTS PASSED.")

    finally:
        # Never leave the simulated worker waiting.
        ollama_release.set()

        # Stop the actual server.
        if "server" in captured:
            captured["server"].should_exit = True

        try:
            await asyncio.wait_for(
                server_task,
                timeout=20,
            )

        finally:
            # Restore original functions.
            r.uvicorn.Server = RealServer
            r.set_runtime_status = real_set_runtime_status
            r.core.ollama_chat = real_ollama_chat

            print("\n========== SHUTDOWN CHECK ==========")

            if any(
                status == "inactive"
                for _, status in status_events
            ):
                print(
                    "PASS: Runtime returned to INACTIVE."
                )
            else:
                print(
                    "WARNING: INACTIVE transition not confirmed."
                )

            print("====================================")


if __name__ == "__main__":
    asyncio.run(main())
