from __future__ import annotations

import argparse
import asyncio
import json
import os
import sqlite3
import workspace_config as workspace
import urllib.error
import urllib.request
from pathlib import Path

import httpx
import uvicorn
from starlette.applications import Starlette

from a2a.client import (
    A2ACardResolver,
    ClientCallContext,
    ClientConfig,
    create_client,
)
from a2a.helpers import (
    get_message_text,
    get_stream_response_text,
    new_task_from_user_message,
    new_text_artifact_update_event,
    new_text_message,
    new_text_status_update_event,
)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
    Role,
    SendMessageRequest,
    TaskState,
)

ROOT = workspace.PROJECT_ROOT
WORKSPACE_DIR = workspace.WORKSPACE_DIR
DB_DIR = workspace.DB_DIR

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:8b")
OLLAMA_TIMEOUT_SECONDS = 300
A2A_TIMEOUT_SECONDS = 600
BUDDY_TWO_URL = "http://127.0.0.1:5002"

AGENTS = {
    "terminator": {
        "name": "TERMINATOR",
        "description": "Engineering coordination agent for Operation Digital Buddy.",
        "port": 5001,
        "system": (
            "You are TERMINATOR, an AI engineering and coordination agent. "
            "Help with software engineering, debugging, QA, technical planning, "
            "and regulatory research. Be accurate and distinguish verified facts "
            "from assumptions. Respect authorization boundaries. Never claim access "
            "to private systems. Do not request real beneficiary personal data."
        ),
        "skill": "engineering_coordination",
        "skill_name": "Engineering coordination",
    },
    "buddy_two": {
        "name": "BUDDY TWO",
        "description": "Independent research and code-review agent for Operation Digital Buddy.",
        "port": 5002,
        "system": (
            "You are BUDDY TWO, an independent research and code-review agent. "
            "Review proposals critically, identify defects, security issues, missing "
            "tests, and unsupported assumptions. Be constructive and explain your "
            "reasoning. Respect authorization boundaries. Do not request real "
            "beneficiary personal data."
        ),
        "skill": "independent_review",
        "skill_name": "Independent research and code review",
    },
}


def ollama_chat(system_prompt: str, user_prompt: str) -> str:
    """Call the local Ollama HTTP API; no cloud model API is used."""
    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "options": {"temperature": 0.3},
    }
    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(
            request, timeout=OLLAMA_TIMEOUT_SECONDS
        ) as response:
            result = json.loads(response.read().decode("utf-8"))
        return (
            result.get("message", {}).get("content", "").strip()
            or "(The model returned an empty response.)"
        )
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Cannot reach Ollama at {OLLAMA_URL}. "
            f"Check that Ollama is running and {OLLAMA_MODEL} is installed. "
            f"Details: {exc}"
        ) from exc


async def ask_buddy_two(prompt: str) -> str:
    """Discover Buddy Two and send it a non-streaming A2A JSON-RPC task."""
    timeout = httpx.Timeout(A2A_TIMEOUT_SECONDS, connect=15.0)

    async with httpx.AsyncClient(timeout=timeout) as http_client:
        resolver = A2ACardResolver(
            httpx_client=http_client,
            base_url=BUDDY_TWO_URL,
        )
        card = await resolver.get_agent_card()

        config = ClientConfig(
            streaming=False,
            httpx_client=http_client,
        )

        async with await create_client(
            agent=card,
            client_config=config,
        ) as client:
            message = new_text_message(prompt, role=Role.ROLE_USER)
            request = SendMessageRequest(message=message)

            responses = []
            async for chunk in client.send_message(
                request,
                context=ClientCallContext(timeout=A2A_TIMEOUT_SECONDS),
            ):
                response_text = get_stream_response_text(chunk)
                if response_text:
                    responses.append(response_text)
                else:
                    responses.append(str(chunk))

            return "\n".join(responses).strip() or (
                "(Buddy Two returned no readable text.)"
            )


class LocalOllamaExecutor(AgentExecutor):
    def __init__(self, agent_key: str):
        self.agent_key = agent_key
        self.config = AGENTS[agent_key]
        self.db_path = DB_DIR / f"{agent_key}_tasks.sqlite3"
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT,
                    prompt TEXT NOT NULL,
                    response TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )"""
            )

    async def execute(
        self, context: RequestContext, event_queue: EventQueue
    ) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            new_text_status_update_event(
                task_id=task.id,
                context_id=task.context_id,
                state=TaskState.TASK_STATE_WORKING,
                text=f"{self.config['name']} is working...",
            )
        )

        prompt = get_message_text(context.message) or ""

        try:
            if self.agent_key == "terminator":
                # Pass 1: TERMINATOR forms its own initial analysis.
                initial_analysis = await asyncio.to_thread(
                    ollama_chat,
                    self.config["system"]
                    + " First, independently analyze the assignment. "
                    + "Do not claim that another agent has reviewed it yet.",
                    prompt,
                )

                await event_queue.enqueue_event(
                    new_text_status_update_event(
                        task_id=task.id,
                        context_id=task.context_id,
                        state=TaskState.TASK_STATE_WORKING,
                        text="TERMINATOR is requesting an independent review from BUDDY TWO...",
                    )
                )

                # Pass 2: BUDDY TWO independently reviews the assignment
                # and TERMINATOR's first-pass analysis over A2A.
                reviewer_prompt = (
                    "You are BUDDY TWO, acting as an independent reviewer. "
                    "Review the original assignment and TERMINATOR's preliminary "
                    "analysis below. Identify errors, missing considerations, "
                    "security or authorization concerns, unsupported assumptions, "
                    "and practical improvements. Do not merely agree. If you "
                    "disagree, explain why. Do not claim to have accessed external "
                    "or private systems.\n\n"
                    f"ORIGINAL ASSIGNMENT:\n{prompt}\n\n"
                    f"TERMINATOR'S PRELIMINARY ANALYSIS:\n{initial_analysis}"
                )

                try:
                    buddy_review = await ask_buddy_two(reviewer_prompt)
                    review_status = "BUDDY TWO returned an independent review."
                except Exception as delegation_error:
                    buddy_review = (
                        "INDEPENDENT REVIEW UNAVAILABLE. TERMINATOR could not "
                        "complete the A2A handoff to BUDDY TWO. Do not represent "
                        "this as a completed review. Technical detail: "
                        f"{type(delegation_error).__name__}: {delegation_error}"
                    )
                    review_status = (
                        "BUDDY TWO was unavailable; TERMINATOR will disclose "
                        "that the independent review did not occur."
                    )

                await event_queue.enqueue_event(
                    new_text_status_update_event(
                        task_id=task.id,
                        context_id=task.context_id,
                        state=TaskState.TASK_STATE_WORKING,
                        text="TERMINATOR is evaluating the review and preparing its final response...",
                    )
                )

                # Pass 3: TERMINATOR synthesizes both perspectives.
                synthesis_prompt = (
                    "Prepare the final response to the user's original assignment. "
                    "You are TERMINATOR, the coordinator. Consider your preliminary "
                    "analysis and BUDDY TWO's independent review. Correct mistakes, "
                    "incorporate useful criticism, and preserve meaningful "
                    "disagreements or uncertainties. Clearly disclose if the "
                    "independent review was unavailable. Never claim external "
                    "verification that did not occur. Give a practical, organized "
                    "answer.\n\n"
                    f"ORIGINAL ASSIGNMENT:\n{prompt}\n\n"
                    f"TERMINATOR'S PRELIMINARY ANALYSIS:\n{initial_analysis}\n\n"
                    f"BUDDY TWO REVIEW:\n{buddy_review}\n\n"
                    f"DELEGATION STATUS: {review_status}"
                )

                answer = await asyncio.to_thread(
                    ollama_chat,
                    self.config["system"]
                    + " You are now synthesizing a multi-agent review.",
                    synthesis_prompt,
                )
            else:
                # BUDDY TWO is a specialist only; it does not delegate recursively.
                answer = await asyncio.to_thread(
                    ollama_chat,
                    self.config["system"],
                    prompt,
                )

            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "INSERT INTO tasks (task_id, prompt, response) VALUES (?, ?, ?)",
                    (task.id, prompt, answer),
                )

            await event_queue.enqueue_event(
                new_text_artifact_update_event(
                    task_id=task.id,
                    context_id=task.context_id,
                    name="response",
                    text=answer,
                )
            )
            await event_queue.enqueue_event(
                new_text_status_update_event(
                    task_id=task.id,
                    context_id=task.context_id,
                    state=TaskState.TASK_STATE_COMPLETED,
                    text=f"{self.config['name']} completed the task.",
                )
            )
        except Exception as exc:
            error_text = f"Local agent error: {type(exc).__name__}: {exc}"
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "INSERT INTO tasks (task_id, prompt, response) VALUES (?, ?, ?)",
                    (task.id, prompt, error_text),
                )
            await event_queue.enqueue_event(
                new_text_artifact_update_event(
                    task_id=task.id,
                    context_id=task.context_id,
                    name="error",
                    text=error_text,
                )
            )
            await event_queue.enqueue_event(
                new_text_status_update_event(
                    task_id=task.id,
                    context_id=task.context_id,
                    state=TaskState.TASK_STATE_FAILED,
                    text="The task failed. See the error artifact.",
                )
            )

    async def cancel(
        self, context: RequestContext, event_queue: EventQueue
    ) -> None:
        raise NotImplementedError(
            "Task cancellation is not implemented in this local demonstration."
        )


def build_app(agent_key: str) -> Starlette:
    cfg = AGENTS[agent_key]
    port = cfg["port"]
    endpoint = f"http://127.0.0.1:{port}/"

    skill = AgentSkill(
        id=cfg["skill"],
        name=cfg["skill_name"],
        description=cfg["description"],
        input_modes=["text/plain"],
        output_modes=["text/plain"],
        tags=["operation-digital-buddy", "local-demo"],
        examples=[
            "Review this technical proposal.",
            "Identify risks and missing tests.",
        ],
    )
    card = AgentCard(
        name=cfg["name"],
        description=cfg["description"],
        version="0.2.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                protocol_version="1.0",
                url=endpoint,
            )
        ],
        skills=[skill],
    )

    handler = DefaultRequestHandler(
        agent_executor=LocalOllamaExecutor(agent_key),
        task_store=InMemoryTaskStore(),
        agent_card=card,
    )
    routes = []
    routes.extend(create_agent_card_routes(card))
    routes.extend(create_jsonrpc_routes(handler, "/"))
    return Starlette(routes=routes)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run one local Operation Digital Buddy A2A agent."
    )
    parser.add_argument("--agent", choices=sorted(AGENTS), required=True)
    args = parser.parse_args()
    cfg = AGENTS[args.agent]
    port = cfg["port"]

    print(f"\n{cfg['name']} A2A server starting")
    print(f"Agent Card: http://127.0.0.1:{port}/.well-known/agent-card.json")
    print("Binding:    127.0.0.1 only")
    if args.agent == "terminator":
        print("Coordinator: preliminary analysis -> BUDDY TWO review -> synthesis")
    else:
        print("Role: independent specialist; no recursive delegation")
    print("Press Ctrl+C to stop.\n")

    uvicorn.run(
        build_app(args.agent),
        host="127.0.0.1",
        port=port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
