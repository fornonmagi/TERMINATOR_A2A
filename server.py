from __future__ import annotations

import argparse
import json
import os
import sqlite3
import workspace_config as workspace
import urllib.request
import urllib.error
from pathlib import Path

import uvicorn
from starlette.applications import Starlette

from a2a.helpers import get_message_text, new_task_from_user_message, new_text_message, new_text_part
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from a2a.types.a2a_pb2 import TaskState


ROOT = workspace.PROJECT_ROOT
WORKSPACE_DIR = workspace.WORKSPACE_DIR
DB_DIR = workspace.DB_DIR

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
    """Call the locally installed Ollama service; no cloud API is used."""
    payload = {
        "model": os.environ.get("OLLAMA_MODEL", "qwen3:8b"),
        "stream": False,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "options": {"temperature": 0.3},
    }
    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))
        return result.get("message", {}).get("content", "").strip() or "(The model returned an empty response.)"
    except urllib.error.URLError as exc:
        raise RuntimeError(
            "Could not reach Ollama at http://127.0.0.1:11434. "
            "Make sure Ollama is running and qwen3:8b is installed. "
            f"Details: {exc}"
        ) from exc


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

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task
        if task is None:
            task = new_task_from_user_message(context.message)
            await event_queue.enqueue_event(task)

        updater = TaskUpdater(
            event_queue=event_queue,
            task_id=task.id,
            context_id=task.context_id,
        )
        await updater.update_status(
            state=TaskState.TASK_STATE_WORKING,
            message=new_text_message(f"{self.config['name']} is working..."),
        )

        prompt = get_message_text(context.message) or ""
        try:
            answer = ollama_chat(self.config["system"], prompt)
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "INSERT INTO tasks (task_id, prompt, response) VALUES (?, ?, ?)",
                    (task.id, prompt, answer),
                )
            await updater.add_artifact(
                parts=[new_text_part(text=answer, media_type="text/plain")]
            )
            await updater.update_status(
                state=TaskState.TASK_STATE_COMPLETED,
                message=new_text_message(f"{self.config['name']} completed the task."),
            )
        except Exception as exc:
            safe_error = f"Local agent error: {exc}"
            await updater.add_artifact(
                parts=[new_text_part(text=safe_error, media_type="text/plain")]
            )
            await updater.update_status(
                state=TaskState.TASK_STATE_FAILED,
                message=new_text_message("The task failed. See the returned error artifact."),
            )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("Cancellation is not implemented in this local prototype.")


def build_app(agent_key: str):
    cfg = AGENTS[agent_key]
    port = cfg["port"]
    base_url = f"http://127.0.0.1:{port}"

    skill = AgentSkill(
        id=cfg["skill"],
        name=cfg["skill_name"],
        description=cfg["description"],
        input_modes=["text/plain"],
        output_modes=["text/plain"],
        tags=["operation-digital-buddy", "local-demo"],
        examples=["Review this technical proposal.", "Identify risks and missing tests."],
    )
    card = AgentCard(
        name=cfg["name"],
        description=cfg["description"],
        version="0.1.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url=base_url,
                protocol_version="1.0",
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


def main():
    parser = argparse.ArgumentParser(description="Run one local Operation Digital Buddy A2A agent.")
    parser.add_argument("--agent", choices=sorted(AGENTS), required=True)
    args = parser.parse_args()
    cfg = AGENTS[args.agent]
    print(f"\n{cfg['name']} A2A server starting")
    print(f"Agent Card: http://127.0.0.1:{cfg['port']}/.well-known/agent-card.json")
    print(f"Binding:    127.0.0.1 only")
    print("Press Ctrl+C to stop.\n")
    uvicorn.run(build_app(args.agent), host="127.0.0.1", port=cfg["port"], log_level="info")


if __name__ == "__main__":
    main()
