import asyncio
from types import SimpleNamespace
from a2a.types import Message, Part, Role
import buddy_runtime as r


class Q:
    def __init__(self):
        self.events = []

    async def enqueue_event(self, event):
        self.events.append(event)


ollama_calls = []


def ollama_tripwire(*args):
    ollama_calls.append(True)
    raise AssertionError("OLLAMA WAS CALLED")


r.core.detect_sensitive_input = lambda p: []
r.core.ollama_chat = ollama_tripwire

buddy = {
    "name": "DocQualityBuddy",
    "specialty": "Documentation Review",
    "system_prompt": "Test instructions"
}


async def run_case(label, prompt):
    q = Q()
    message = Message(
        role=Role.ROLE_USER,
        parts=[Part(text=prompt)]
    )
    context = SimpleNamespace(
        message=message,
        current_task=None
    )

    await r.BuddyRuntimeExecutor(buddy).execute(context, q)

    print("\nTEST:", label)
    for event in q.events:
        print(event)


async def main():
    await run_case("WHITESPACE ONLY", "   ")
    await run_case(
        "OVERSIZED",
        "X" * (r.MAX_PROMPT_CHARS + 1)
    )

    print("\nOLLAMA CALL COUNT:", len(ollama_calls))


asyncio.run(main())