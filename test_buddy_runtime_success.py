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


def simulated_ollama(system_prompt, user_prompt):
    ollama_calls.append(True)
    print("\nSIMULATED OLLAMA CALLED")
    return (
        "DOCUMENTATION REVIEW\n"
        "1. Clarity: The submission is understandable.\n"
        "2. Consistency: Terminology is consistent.\n"
        "3. Recommendation: Define any technical terms "
        "that may be unfamiliar to readers."
    )


r.core.detect_sensitive_input = lambda p: []
r.core.ollama_chat = simulated_ollama

buddy = {
    "name": "DocQualityBuddy",
    "specialty": "Documentation Review",
    "system_prompt": "Review documentation for clarity and consistency."
}


async def main():
    q = Q()

    message = Message(
        role=Role.ROLE_USER,
        parts=[
            Part(
                text="Review this procedure: "
                "The operator must verify the equipment "
                "before beginning the maintenance process."
            )
        ]
    )

    context = SimpleNamespace(
        message=message,
        current_task=None
    )

    await r.BuddyRuntimeExecutor(buddy).execute(context, q)

    print("\nEVENT SEQUENCE:")

    for event in q.events:
        print(event)

    print("\nSIMULATED OLLAMA CALL COUNT:", len(ollama_calls))


asyncio.run(main())