import asyncio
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
    TaskState,
)


HOST = "127.0.0.1"
PORT = 5012

BUDDY = {
    "buddy_id": "LIFECYCLE_A2A_TEST_ONLY",
    "name": "DocQualityBuddy-A2A-Test",
    "specialty": "Documentation Review",
    "system_prompt": (
        "You are a documentation quality specialist. "
        "Review submitted documentation for clarity, "
        "consistency, accuracy, and readability. "
        "Explain problems and recommend improvements."
    ),
    "port": PORT,
    "status": "approved",
}


# Test tracking
status_events = []
ollama_calls = []
captured = {}
active_event = None


# Preserve the real Ollama function
real_ollama_chat = r.core.ollama_chat


def tracked_ollama(system_prompt, user_prompt):
    ollama_calls.append(True)

    print("\nREAL OLLAMA CALLED")
    print("Model: qwen3:8b")

    return real_ollama_chat(system_prompt, user_prompt)


# Capture the actual Uvicorn server
RealServer = r.uvicorn.Server


def capture_server(config):
    server = RealServer(config)
    captured["server"] = server
    return server


# Intercept registry changes
# This protects the production registry.
def capture_status(buddy_id, status):
    status_events.append((buddy_id, status))

    if status == "active" and active_event is not None:
        active_event.set()


# Extract text from the A2A response
def extract_text(response):
    obj = getattr(response, "root", response)

    nested_task = getattr(obj, "task", None)

    if nested_task is not None:
        obj = nested_task

    pieces = []

    for artifact in getattr(obj, "artifacts", []) or []:
        for part in getattr(artifact, "parts", []) or []:
            value = getattr(part, "text", None)

            if value:
                pieces.append(value)

    for part in getattr(obj, "parts", []) or []:
        value = getattr(part, "text", None)

        if value:
            pieces.append(value)

    return "\n".join(pieces), obj


# Install test instrumentation.
# Privacy screening remains REAL.
r.uvicorn.Server = capture_server
r.set_runtime_status = capture_status
r.core.ollama_chat = tracked_ollama


async def main():
    global active_event

    active_event = asyncio.Event()

    server_task = asyncio.create_task(
        r.run_buddy_server(BUDDY)
    )

    client = None

    try:
        # Wait for verified server activation
        await asyncio.wait_for(
            active_event.wait(),
            timeout=30,
        )

        print("\nPASS: Server started and became ACTIVE.")

        # Discover the agent through its real Agent Card
        async with httpx.AsyncClient(timeout=30.0) as http_client:

            resolver = A2ACardResolver(
                httpx_client=http_client,
                base_url=f"http://{HOST}:{PORT}",
            )

            card = await resolver.get_agent_card()

        print(f"PASS: Agent card discovered: {card.name}")

        # Establish the official A2A client
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(
                600.0,
                connect=15.0,
            )
        ) as message_http_client:

            client = await create_client(
                agent=card,
                client_config=ClientConfig(
                    streaming=True,
                    httpx_client=message_http_client,
                ),
            )

            prompt = (
                "Review this procedure:\n\n"
                "The operator must verify the equipment "
                "before beginning the maintenance process.\n\n"
                "Identify clarity problems, recommend "
                "improvements, and provide a revised sentence."
            )

            message = new_text_message(
                prompt,
                role=Role.ROLE_USER,
            )

            request = SendMessageRequest(
                message=message
            )

            
            # Collect every streaming event.
            responses = []
            review_parts = []
            final_obj = None
            final_state = None

            async for response in client.send_message(request):
                responses.append(response)

                event = getattr(response, "root", response)

                payload = (
                    event.WhichOneof("payload")
                    if hasattr(event, "WhichOneof")
                    else None
                )

                # Collect documentation review artifacts.
                if payload == "artifact_update":
                    update = event.artifact_update
                    artifact = update.artifact

                    for part in artifact.parts:
                        if part.text:
                            review_parts.append(part.text)

                # Track task status updates.
                elif payload == "status_update":
                    final_state = (
                        event.status_update.status.state
                    )

                # Track complete task events.
                elif payload == "task":
                    final_obj = event.task
                    final_state = final_obj.status.state

            if not responses:
                raise AssertionError(
                    "No A2A streaming response was received."
                )

            response_text = "".join(review_parts)

            print("\n========== LIVE QWEN REVIEW ==========")
            print(response_text)
            print("======================================")

            # Verify returned review.
            if not response_text.strip():
                raise AssertionError(
                    "No review text was received in artifact updates."
                )

            print("\nPASS: Review artifact received over A2A.")

            # Verify final task state.
            if final_state is None:
                raise AssertionError(
                    "No task status was received."
                )

            if final_state != TaskState.TASK_STATE_COMPLETED:
                raise AssertionError(
                    f"Unexpected task state: {final_state}"
                )

            print("PASS: A2A task reached COMPLETED.")

            # Verify real model invocation.
            if len(ollama_calls) != 1:
                raise AssertionError(
                    "Expected exactly one real Ollama call. "
                    f"Actual calls: {len(ollama_calls)}"
                )

            print("PASS: Real Ollama called exactly once.")

    finally:
        # Close the A2A client
        if client is not None:
            close = getattr(client, "close", None)

            if close:
                result = close()

                if asyncio.iscoroutine(result):
                    await result

        # Stop the actual server
        if "server" in captured:
            captured["server"].should_exit = True

        try:
            await asyncio.wait_for(
                server_task,
                timeout=15,
            )
        finally:
            print("\n========== SHUTDOWN CHECK ==========")

            if any(
                status == "inactive"
                for _, status in status_events
            ):
                print("PASS: Runtime returned to INACTIVE.")
            else:
                print("WARNING: INACTIVE transition not confirmed.")

            print("====================================")


if __name__ == "__main__":
    asyncio.run(main())