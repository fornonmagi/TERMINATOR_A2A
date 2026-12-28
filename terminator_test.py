from __future__ import annotations

import asyncio
import sys

import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import new_text_message
from a2a.types import Role, SendMessageRequest


TERMINATOR_URL = "http://127.0.0.1:5001"


def extract_text(chunk) -> str:
    """Best-effort extraction of artifact/message text from SDK response objects."""
    obj = getattr(chunk, "root", chunk)
    pieces = []

    # SDK task response: Task.artifacts[].parts[].text
    for artifact in getattr(obj, "artifacts", []) or []:
        for part in getattr(artifact, "parts", []) or []:
            value = getattr(part, "text", None)
            if value:
                pieces.append(value)

    # Message response: Message.parts[].text
    for part in getattr(obj, "parts", []) or []:
        value = getattr(part, "text", None)
        if value:
            pieces.append(value)

    if pieces:
        return "\n".join(pieces)
    return str(obj)


async def main():
    prompt = " ".join(sys.argv[1:]).strip()
    if not prompt:
        prompt = (
            "You are receiving a task from TERMINATOR. Please introduce yourself "
            "as Buddy Two and explain three checks you would perform when reviewing "
            "a proposed software change."
        )

    print("TEST CLIENT -> discovering TERMINATOR through its A2A Agent Card...")
    async with httpx.AsyncClient(timeout=30.0) as http_client:
        resolver = A2ACardResolver(
            httpx_client=http_client,
            base_url=TERMINATOR_URL,
        )
        card = await resolver.get_agent_card()

    print(f"Discovered agent: {card.name}")
    print("Sending task using official A2A JSON-RPC client...\n")

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(600.0, connect=15.0)
    ) as message_http_client:
        client = await create_client(
            agent=card,
            client_config=ClientConfig(
                streaming=False,
                httpx_client=message_http_client,
            ),
        )

        try:
            message = new_text_message(prompt, role=Role.ROLE_USER)
            request = SendMessageRequest(message=message)
            async for response in client.send_message(request):
                print("----- BUDDY TWO RESPONSE -----")
                print(extract_text(response))
                print("------------------------------")
        finally:
            close = getattr(client, "close", None)
            if close:
                result = close()
                if asyncio.iscoroutine(result):
                    await result


if __name__ == "__main__":
    asyncio.run(main())
