from __future__ import annotations

import argparse
import asyncio
import json
import os
import sqlite3
import workspace_config as workspace
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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
SHARED_DB = workspace.SHARED_DB

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:8b")
OLLAMA_TIMEOUT_SECONDS = 300
A2A_TIMEOUT_SECONDS = 600
BUDDY_TWO_URL = "http://127.0.0.1:5002"
MAX_MEMORY_ITEMS = 12
MAX_MEMORY_CHARS = 12000

AGENTS = {
    "terminator": {
        "name": "TERMINATOR",
        "description": "Engineering coordination agent for Operation Digital Buddy.",
        "port": 5001,
        "system": (
            "You are TERMINATOR, an AI engineering and coordination agent. "
            "Help with software engineering, debugging, QA, technical planning, "
            "and research. Respect authorization boundaries. Never claim access "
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
            "tests, and unsupported assumptions. Be constructive. Respect authorization "
            "boundaries. Do not request real beneficiary personal data."
        ),
        "skill": "independent_review",
        "skill_name": "Independent research and code review",
    },
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect_db() -> sqlite3.Connection:
    conn = sqlite3.connect(SHARED_DB, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_workspace() -> None:
    with connect_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                agent TEXT NOT NULL,
                prompt TEXT NOT NULL,
                initial_analysis TEXT,
                buddy_review TEXT,
                final_response TEXT,
                delegation_status TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'user-approved',
                approved INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS review_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                reviewer TEXT NOT NULL,
                review_text TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_tasks_created ON tasks(created_at);
            CREATE INDEX IF NOT EXISTS idx_memory_approved ON memory(approved, id);
            """
        )


def get_shared_memory() -> str:
    with connect_db() as conn:
        rows = conn.execute(
            """
            SELECT category, title, content, source, created_at
            FROM memory
            WHERE approved = 1
            ORDER BY id DESC
            LIMIT ?
            """,
            (MAX_MEMORY_ITEMS,),
        ).fetchall()

    if not rows:
        return (
            "No approved shared project notes are stored yet. "
            "Do not invent project decisions or policies."
        )

    chunks = []
    total = 0
    for row in rows:
        item = (
            f"[{row['category']}] {row['title']}\n"
            f"{row['content']}\n"
            f"Source: {row['source']} | Added: {row['created_at']}"
        )
        if total + len(item) > MAX_MEMORY_CHARS:
            break
        chunks.append(item)
        total += len(item)
    return "\n\n".join(chunks)


def save_task(
    task_id: str,
    agent: str,
    prompt: str,
    initial: str | None = None,
    review: str | None = None,
    final: str | None = None,
    delegation: str | None = None,
) -> None:
    with connect_db() as conn:
        conn.execute(
            """
            INSERT INTO tasks
            (task_id, agent, prompt, initial_analysis, buddy_review,
             final_response, delegation_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (task_id, agent, prompt, initial, review, final, delegation, utc_now()),
        )


def save_review(task_id: str, reviewer: str, review_text: str) -> None:
    with connect_db() as conn:
        conn.execute(
            """
            INSERT INTO review_records (task_id, reviewer, review_text, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (task_id, reviewer, review_text, utc_now()),
        )


def ollama_chat(system_prompt: str, user_prompt: str) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "options": {"temperature": 0.2},
    }
    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=OLLAMA_TIMEOUT_SECONDS) as response:
            result = json.loads(response.read().decode("utf-8"))
        return result.get("message", {}).get("content", "").strip() or (
            "(The model returned an empty response.)"
        )
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Cannot reach local Ollama at {OLLAMA_URL}; check Ollama and "
            f"model {OLLAMA_MODEL}. Details: {exc}"
        ) from exc


async def ask_buddy_two(prompt: str) -> str:
    timeout = httpx.Timeout(A2A_TIMEOUT_SECONDS, connect=15.0)
    async with httpx.AsyncClient(timeout=timeout) as http_client:
        resolver = A2ACardResolver(
            httpx_client=http_client,
            base_url=BUDDY_TWO_URL,
        )
        card = await resolver.get_agent_card()
        config = ClientConfig(streaming=False, httpx_client=http_client)
        async with await create_client(agent=card, client_config=config) as client:
            message = new_text_message(prompt, role=Role.ROLE_USER)
            request = SendMessageRequest(message=message)
            responses = []
            async for chunk in client.send_message(
                request,
                context=ClientCallContext(timeout=A2A_TIMEOUT_SECONDS),
            ):
                response_text = get_stream_response_text(chunk)
                responses.append(response_text if response_text else str(chunk))
            return "\n".join(responses).strip() or "(Buddy Two returned no readable text.)"


EVIDENCE_RULES = """
EVIDENCE AND RELIABILITY RULES:
- Separate VERIFIED FROM PROVIDED MATERIAL, ASSUMPTIONS, RECOMMENDATIONS, and UNKNOWN / NEEDS VERIFICATION.
- A user-provided statement is not independently verified merely because it was provided.
- Never invent statutes, regulations, system behavior, APIs, policy rules, test results, citations, or external research.
- If external sources were not accessed, say so plainly. Do not fabricate citations.
- Mark illustrative examples and invented test values as hypothetical.
- If requirements or acceptance criteria are missing, identify the gap instead of silently filling it.
- For code review, quote or identify the exact supplied code area when possible; do not claim to have run tests unless you actually did.
- Do not treat shared project notes as law or authoritative policy unless the note identifies a reliable source.
"""


class LocalOllamaExecutor(AgentExecutor):
    def __init__(self, agent_key: str):
        self.agent_key = agent_key
        self.config = AGENTS[agent_key]

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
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
        memory = get_shared_memory()
        shared_context = (
            "\n\nAPPROVED SHARED PROJECT MEMORY (context only; not automatically authoritative):\n"
            + memory
        )

        try:
            if self.agent_key == "terminator":
                initial_prompt = (
                    "Analyze the assignment independently. Identify the task type, "
                    "requirements, risks, and missing information. Do not claim a peer review.\n\n"
                    "ORIGINAL ASSIGNMENT:\n" + prompt + shared_context
                )
                initial = await asyncio.to_thread(
                    ollama_chat,
                    self.config["system"] + EVIDENCE_RULES,
                    initial_prompt,
                )

                await event_queue.enqueue_event(
                    new_text_status_update_event(
                        task_id=task.id,
                        context_id=task.context_id,
                        state=TaskState.TASK_STATE_WORKING,
                        text="TERMINATOR is sending the assignment and first-pass analysis to BUDDY TWO...",
                    )
                )

                reviewer_prompt = (
                    "Perform an independent critical review. If code is included, review "
                    "the actual supplied code for correctness, security, edge cases, "
                    "maintainability, and missing tests. Do not claim to execute code. "
                    "Identify what is verified from the supplied material versus inferred. "
                    "Return findings with severity (critical/high/medium/low), evidence, "
                    "impact, and recommended correction where useful.\n\n"
                    "ORIGINAL ASSIGNMENT / CODE:\n" + prompt
                    + "\n\nTERMINATOR FIRST-PASS ANALYSIS:\n" + initial
                    + shared_context
                )
                try:
                    review = await ask_buddy_two(reviewer_prompt)
                    delegation = "A2A review returned by BUDDY TWO."
                    save_review(task.id, "BUDDY TWO", review)
                except Exception as exc:
                    review = (
                        "INDEPENDENT REVIEW DID NOT OCCUR. A2A handoff failed: "
                        f"{type(exc).__name__}: {exc}"
                    )
                    delegation = "BUDDY TWO review unavailable; no peer review completed."

                await event_queue.enqueue_event(
                    new_text_status_update_event(
                        task_id=task.id,
                        context_id=task.context_id,
                        state=TaskState.TASK_STATE_WORKING,
                        text="TERMINATOR is reconciling the two analyses and recording the result...",
                    )
                )

                synthesis_prompt = (
                    "Write the final response to the original assignment. Compare your "
                    "first-pass analysis with the peer review. Resolve errors, retain "
                    "important disagreements, and disclose limitations. Use clear sections "
                    "for VERIFIED / PROVIDED, ASSUMPTIONS, RECOMMENDATIONS, and UNKNOWN / "
                    "NEEDS VERIFICATION where applicable. Do not claim tests or external "
                    "verification that did not occur. If peer review failed, say so.\n\n"
                    f"ORIGINAL ASSIGNMENT:\n{prompt}\n\n"
                    f"TERMINATOR FIRST-PASS ANALYSIS:\n{initial}\n\n"
                    f"BUDDY TWO REVIEW:\n{review}\n\n"
                    f"DELEGATION STATUS: {delegation}\n"
                    f"{shared_context}"
                )
                answer = await asyncio.to_thread(
                    ollama_chat,
                    self.config["system"] + EVIDENCE_RULES,
                    synthesis_prompt,
                )
                save_task(
                    task.id, self.config["name"], prompt,
                    initial=initial, review=review, final=answer, delegation=delegation,
                )
            else:
                buddy_prompt = (
                    "Review the assignment independently. Follow evidence rules. "
                    "If code is supplied, review it as text; do not claim execution. "
                    "Distinguish findings from assumptions.\n\n"
                    f"ASSIGNMENT:\n{prompt}{shared_context}"
                )
                answer = await asyncio.to_thread(
                    ollama_chat,
                    self.config["system"] + EVIDENCE_RULES,
                    buddy_prompt,
                )
                save_task(
                    task.id, self.config["name"], prompt,
                    final=answer, delegation="Direct BUDDY TWO task; no delegation.",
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
            save_task(
                task.id, self.config["name"], prompt,
                final=error_text, delegation="Task failed.",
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

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("Task cancellation is not implemented in this local demonstration.")


def build_app(agent_key: str) -> Starlette:
    cfg = AGENTS[agent_key]
    endpoint = f"http://127.0.0.1:{cfg['port']}/"
    skill = AgentSkill(
        id=cfg["skill"],
        name=cfg["skill_name"],
        description=cfg["description"],
        input_modes=["text/plain"],
        output_modes=["text/plain"],
        tags=["operation-digital-buddy", "local-demo", "shared-workspace"],
        examples=[
            "Review this technical proposal and identify evidence gaps.",
            "Review this code snippet for defects and missing tests.",
        ],
    )
    card = AgentCard(
        name=cfg["name"],
        description=cfg["description"],
        version="0.3.0",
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
    init_workspace()
    parser = argparse.ArgumentParser(description="Run a local Operation Digital Buddy Stage 3 agent.")
    parser.add_argument("--agent", choices=sorted(AGENTS), required=True)
    args = parser.parse_args()
    cfg = AGENTS[args.agent]

    print(f"\n{cfg['name']} Stage 3 A2A server starting")
    print(f"Agent Card: http://127.0.0.1:{cfg['port']}/.well-known/agent-card.json")
    print(f"Shared workspace DB: {SHARED_DB}")
    print("Binding: 127.0.0.1 only")
    if args.agent == "terminator":
        print("Coordinator: local analysis -> BUDDY TWO review -> synthesis")
    else:
        print("Role: independent specialist reviewer")
    print("Safety: agents cannot edit project files or contact external systems.")
    print("Press Ctrl+C to stop.\n")
    uvicorn.run(build_app(args.agent), host="127.0.0.1", port=cfg["port"], log_level="info")


if __name__ == "__main__":
    main()
