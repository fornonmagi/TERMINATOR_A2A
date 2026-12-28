
"""Operation Digital Buddy — shared workload coordinator.

Local development foundation.
The coordinator manages inference requests; Ollama performs inference.
"""

import os
import sqlite3
from contextlib import closing
import asyncio
import uuid
import workspace_config as workspace
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path


# ---------------------------------------------------------
# SERVICE CONFIGURATION
# ---------------------------------------------------------

HOST = "127.0.0.1"
PORT = 5020

OLLAMA_URL = os.getenv(
    "BUDDY_OLLAMA_URL",
    "http://127.0.0.1:11434/api/chat",
)

OLLAMA_MODEL = os.getenv(
    "BUDDY_OLLAMA_MODEL",
    "qwen3:8b",
)

OLLAMA_TIMEOUT_SECONDS = 300

MAX_QUEUE_SIZE = 512
MAX_CONCURRENT_INFERENCES = 1


# ---------------------------------------------------------
# DATABASE CONFIGURATION
# ---------------------------------------------------------

DB_PATH = workspace.BUDDY_WORKLOAD_DB


# ---------------------------------------------------------
# REQUEST STATES
# ---------------------------------------------------------

REQUEST_STATES = (
    "QUEUED",
    "RUNNING",
    "CANCEL_REQUESTED",
    "COMPLETED",
    "FAILED",
    "CANCELED",
    "INTERRUPTED_BY_RESTART",
)


@dataclass
class WorkloadRequest:
    """One in-memory inference request."""

    request_id: str
    agent_id: str
    task_id: str
    system_prompt: str
    user_prompt: str
    priority: int
    submitted_at: str
    result: asyncio.Future
    status: str = "QUEUED"
    cancel_requested: bool = False


class BuddyWorkloadQueue:
    """FIFO inference scheduler with one active worker."""

    def __init__(self, inference_callable):
        self.inference_callable = inference_callable
        self.queue = asyncio.Queue(maxsize=MAX_QUEUE_SIZE)
        self.worker_task = None
        self.state_lock = asyncio.Lock()
        self.closing = False
        self.requests = {}

        # Inference supervision
        self.inference_task = None
        self.inference_lock = asyncio.Lock()
        self.active_request_id = None

    def _persist_new_request(self, request):
        with closing(sqlite3.connect(DB_PATH, timeout=30)) as conn:
            conn.execute(
                """
                INSERT INTO workload_requests (
                    request_id, agent_id, task_id, priority,
                    status, submitted_at
                )
                VALUES (?, ?, ?, ?, 'QUEUED', ?)
                """,
                (
                    request.request_id,
                    request.agent_id,
                    request.task_id,
                    request.priority,
                    request.submitted_at,
                ),
            )
            conn.commit()

    def _persist_status(self, request, status, error=None):
        terminal_states = (
            "COMPLETED",
            "FAILED",
            "CANCELED",
            "INTERRUPTED_BY_RESTART",
        )

        with closing(sqlite3.connect(DB_PATH, timeout=30)) as conn:
            cursor = conn.execute(
                """
                UPDATE workload_requests
                SET status = ?,
                    started_at = CASE
                        WHEN ? = 'RUNNING' THEN ?
                        ELSE started_at
                    END,
                    completed_at = CASE
                        WHEN ? IN (
                            'COMPLETED', 'FAILED', 'CANCELED',
                            'INTERRUPTED_BY_RESTART'
                        ) THEN ?
                        ELSE completed_at
                    END,
                    error_type = ?,
                    error_message = ?
                WHERE request_id = ?
                """,
                (
                    status,
                    status,
                    utc_timestamp(),
                    status,
                    utc_timestamp(),
                    type(error).__name__ if error else None,
                    str(error) if error else None,
                    request.request_id,
                ),
                )
            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"Expected to update one request record; "
                    f"updated {cursor.rowcount}."
                )

            conn.commit()

    async def start(self):
        """Start the single inference worker."""
        if self.worker_task is not None:
            raise RuntimeError("Workload worker has already been started.")

        self.worker_task = asyncio.create_task(self._worker()
    )


        
    async def submit_job(
        self,
        agent_id,
        task_id,
        system_prompt,
        user_prompt,
        priority=0,
    ):
        """Accept a job and immediately return its request ID."""

        if self.closing or self.worker_task is None:
            raise RuntimeError("Workload coordinator is not accepting requests.")

        if not agent_id or not task_id:
            raise ValueError("Agent ID and task ID are required.")

        loop = asyncio.get_running_loop()

        request = WorkloadRequest(
            request_id=str(uuid.uuid4()),
            agent_id=agent_id,
            task_id=task_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            priority=priority,
            submitted_at=utc_timestamp(),
            result=loop.create_future(),
        )

        self._persist_new_request(request)
        self.requests[request.request_id] = request

        try:
            self.queue.put_nowait(request)
        except asyncio.QueueFull:
            error = RuntimeError("Workload queue is full.")
            self._persist_status(request, "FAILED", error)
            request.status = "FAILED"

            if not request.result.done():
                request.result.set_exception(error)
                request.result.exception()

            raise error

        return request.request_id    

    async def submit(
        self,
        agent_id,
        task_id,
        system_prompt,
        user_prompt,
        priority=0,
    ):
        """Submit a request and wait for its inference result."""

        if self.closing or self.worker_task is None:
            raise RuntimeError("Workload coordinator is not accepting requests.")

        if not agent_id or not task_id:
            raise ValueError("Agent ID and task ID are required.")

        loop = asyncio.get_running_loop()

        request = WorkloadRequest(
            request_id=str(uuid.uuid4()),
            agent_id=agent_id,
            task_id=task_id,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            priority=priority,
            submitted_at=utc_timestamp(),
            result=loop.create_future(),
        )

        self._persist_new_request(request)
        self.requests[request.request_id] = request

        try:
            self.queue.put_nowait(request)
        except asyncio.QueueFull:
            error = RuntimeError("Workload queue is full.")
            self._persist_status(request, "FAILED", error)
            request.status = "FAILED"

            if not request.result.done():
                request.result.set_exception(error)
                request.result.exception()

            raise error

        try:
            return await asyncio.shield(request.result)

        except asyncio.CancelledError:
            async with self.state_lock:
                if request.status == "QUEUED":
                    self._persist_status(request, "CANCELED")
                    request.status = "CANCELED"

                elif request.status == "RUNNING":
                    self._persist_status(request, "CANCEL_REQUESTED")
                    request.cancel_requested = True
                    request.status = "CANCEL_REQUESTED"

            raise

    def get_status(self, request_id):
        """Return the current status of a request."""
        request = self.requests.get(request_id)

        if request is None:
            return None

        return request.status

    async def get_result(self, request_id):
        """Return the result only after the request reaches a terminal state."""
        request = self.requests.get(request_id)

        if request is None:
            return None

        if request.status in (
            "QUEUED",
            "RUNNING",
            "CANCEL_REQUESTED",
        ):
            return None

        if not request.result.done():
            return None

        if request.status == "FAILED":
            return request.result.exception()

        if request.status in (
            "CANCELED",
            "INTERRUPTED_BY_RESTART",
        ):
            return None

        if request.status == "COMPLETED":
            return request.result.result()

        return None

    async def cancel_request(self, request_id):
        """Request cancellation of a queued or running request."""
        async with self.state_lock:
            request = self.requests.get(request_id)

            if request is None:
                return False

            if request.status == "QUEUED":
                self._persist_status(request, "CANCELED")
                request.status = "CANCELED"

                if not request.result.done():
                    request.result.set_result(None)

                return True

            if request.status == "RUNNING":
                self._persist_status(request, "CANCEL_REQUESTED")
                request.cancel_requested = True
                request.status = "CANCEL_REQUESTED"
                return True

            return False

    async def _run_supervised_inference(self, request):
        """Run inference while retaining ownership until the thread finishes."""

        async with self.inference_lock:
            self.active_request_id = request.request_id

            inference_task = asyncio.create_task(
                asyncio.to_thread(
                    self.inference_callable,
                    request.system_prompt,
                    request.user_prompt,
                )
            )

            self.inference_task = inference_task

            try:
                return await asyncio.shield(inference_task)

            finally:
                try:
                    await asyncio.shield(inference_task)
                except Exception:
                    pass
                finally:
                    self.inference_task = None
                    self.active_request_id = None

    async def _worker(self):
        """Process requests sequentially and survive persistence failures."""

        while True:
            request = await self.queue.get()

            try:
                if request is None:
                    return

                async with self.state_lock:
                    if request.status == "CANCELED":
                        if not request.result.done():
                            request.result.set_result(None)
                        continue

                    try:
                        self._persist_status(request, "RUNNING")
                    except Exception as exc:
                        if not request.result.done():
                            request.result.set_exception(
                                RuntimeError(
                                    f"Could not persist RUNNING status: {exc}"
                                )
                            )
                        continue

                    request.status = "RUNNING"

                try:
                    answer = await self._run_supervised_inference(request)

                    async with self.state_lock:
                        if request.cancel_requested:
                            try:
                                self._persist_status(request, "CANCELED")
                            except Exception as exc:
                                if not request.result.done():
                                    request.result.set_exception(
                                        RuntimeError(
                                            f"Inference canceled, but cancellation "
                                            f"could not be persisted: {exc}"
                                        )
                                    )
                                continue

                            request.status = "CANCELED"

                            if not request.result.done():
                                request.result.set_result(None)

                        else:
                            try:
                                self._persist_status(request, "COMPLETED")
                            except Exception as exc:
                                if not request.result.done():
                                    request.result.set_exception(
                                        RuntimeError(
                                            f"Inference completed, but result "
                                            f"could not be persisted: {exc}"
                                        )
                                    )
                                continue

                            request.status = "COMPLETED"

                            if not request.result.done():
                                request.result.set_result(answer)

                except Exception as exc:
                    async with self.state_lock:
                        if request.cancel_requested:
                            try:
                                self._persist_status(request, "CANCELED")
                            except Exception as persist_exc:
                                if not request.result.done():
                                    request.result.set_exception(
                                        RuntimeError(
                                            f"Cancellation persistence failed: "
                                            f"{persist_exc}"
                                        )
                                    )
                                continue

                            request.status = "CANCELED"

                            if not request.result.done():
                                request.result.set_result(None)

                        else:
                            try:
                                self._persist_status(request, "FAILED", exc)
                            except Exception as persist_exc:
                                if not request.result.done():
                                    request.result.set_exception(
                                        RuntimeError(
                                            f"Inference failed ({exc}), and "
                                            f"failure status could not be persisted "
                                            f"({persist_exc})."
                                        )
                                    )
                                continue

                            request.status = "FAILED"

                            if not request.result.done():
                                request.result.set_exception(exc)

            finally:
                self.queue.task_done()

    async def close(self):
        """Drain accepted work and recover requests abandoned by a dead worker."""

        if self.worker_task is None:
            return

        self.closing = True
        worker = self.worker_task

        if worker.done():
            try:
                await worker
            except asyncio.CancelledError:
                pass
            except Exception:
                pass

            while True:
                try:
                    request = self.queue.get_nowait()
                except asyncio.QueueEmpty:
                    break

                try:
                    if request is None:
                        continue

                    async with self.state_lock:
                        if request.status == "QUEUED":
                            try:
                                self._persist_status(
                                    request,
                                    "INTERRUPTED_BY_RESTART",
                                )
                            except Exception as exc:
                                error = RuntimeError(
                                    "Request was abandoned because the worker "
                                    f"stopped, but interruption could not be "
                                    f"persisted: {exc}"
                                )
                                if not request.result.done():
                                    request.result.set_exception(error)
                                    request.result.exception()
                                continue

                            request.status = "INTERRUPTED_BY_RESTART"

                            if not request.result.done():
                                request.result.set_exception(
                                    RuntimeError(
                                        "Request interrupted because the "
                                        "workload worker stopped unexpectedly."
                                    )
                                )
                                request.result.exception()

                        elif request.status == "CANCELED":
                            if not request.result.done():
                                request.result.set_result(None)

                finally:
                    self.queue.task_done()

            self.worker_task = None
            return

        try:
            await self.queue.join()

            if not worker.done():
                await self.queue.put(None)

            try:
                await worker
            except asyncio.CancelledError:
                pass

        finally:
            if worker.done():
                self.worker_task = None


def utc_timestamp() -> str:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------
# DATABASE INITIALIZATION
# ---------------------------------------------------------

def initialize_database() -> None:
    """Create workload history and mark unfinished requests interrupted."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(DB_PATH, timeout=30)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS workload_requests (
                request_id TEXT PRIMARY KEY,
                agent_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                priority INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL
                    CHECK (status IN (
                        'QUEUED',
                        'RUNNING',
                        'CANCEL_REQUESTED',
                        'COMPLETED',
                        'FAILED',
                        'CANCELED',
                        'INTERRUPTED_BY_RESTART'
                    )),
                submitted_at TEXT NOT NULL,
                started_at TEXT,
                completed_at TEXT,
                error_type TEXT,
                error_message TEXT
            )
            """
        )

        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_workload_status_submitted
            ON workload_requests(status, submitted_at)
            """
        )

        conn.execute(
            """
            UPDATE workload_requests
            SET status = 'INTERRUPTED_BY_RESTART',
                completed_at = ?
            WHERE status IN (
                'QUEUED',
                'RUNNING',
                'CANCEL_REQUESTED'
            )
            """,
            (utc_timestamp(),),
        )

        conn.commit()


if __name__ == "__main__":
    initialize_database()
    print("Buddy Workload Coordinator database initialized.")
    print(f"Database: {DB_PATH}")
    print(f"Service address: http://{HOST}:{PORT}")
    print(f"Inference model: {OLLAMA_MODEL}")
    print(f"Maximum queue size: {MAX_QUEUE_SIZE}")
