"""Background generation job queue. UI never blocks. Every job is cancelable."""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Awaitable

from storysmith.db.engine import ProjectDB
from storysmith.util import new_id, utcnow

log = logging.getLogger("storysmith")

JobHandler = Callable[["JobRecord"], Awaitable[None]]

STATUSES = ("queued", "running", "reviewing", "completed", "failed", "canceled", "paused")


@dataclass
class JobRecord:
    id: str
    project_id: str
    job_type: str
    status: str
    payload: dict[str, Any]
    streamed_text: str = ""
    result: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    model_name: str | None = None
    context_tokens: int = 0
    cancel_event: asyncio.Event = field(default_factory=asyncio.Event)
    pause_event: asyncio.Event = field(default_factory=asyncio.Event)
    subscribers: list[asyncio.Queue] = field(default_factory=list)


class JobQueue:
    def __init__(self) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._queue: asyncio.Queue[str] = asyncio.Queue()
        self._worker: asyncio.Task | None = None
        self._handler: JobHandler | None = None
        self._project_dbs: dict[str, ProjectDB] = {}

    def set_handler(self, handler: JobHandler) -> None:
        self._handler = handler

    def start(self) -> None:
        # Recreate the queue on the current event loop (pytest creates a loop per test).
        self._queue = asyncio.Queue()
        if self._worker is None or self._worker.done():
            self._worker = asyncio.create_task(self._run())

    async def stop(self) -> None:
        worker = self._worker
        self._worker = None
        if worker is None:
            return
        worker.cancel()
        try:
            await worker
        except (asyncio.CancelledError, RuntimeError):
            pass

    def attach_db(self, project_id: str, db: ProjectDB) -> None:
        self._project_dbs[project_id] = db

    async def enqueue(self, project_id: str, job_type: str, payload: dict[str, Any], model_name: str | None = None) -> JobRecord:
        job = JobRecord(
            id=new_id(),
            project_id=project_id,
            job_type=job_type,
            status="queued",
            payload=payload,
            model_name=model_name,
        )
        self._jobs[job.id] = job
        db = self._project_dbs.get(project_id)
        if db:
            await db.execute(
                """
                INSERT INTO generation_jobs (id, job_type, status, payload_json, model_name)
                VALUES (?, ?, 'queued', ?, ?)
                """,
                (job.id, job_type, json.dumps(payload, ensure_ascii=False), model_name),
            )
        await self._queue.put(job.id)
        return job

    def get(self, job_id: str) -> JobRecord | None:
        return self._jobs.get(job_id)

    def list_jobs(self, project_id: str | None = None) -> list[JobRecord]:
        jobs = list(self._jobs.values())
        if project_id:
            jobs = [j for j in jobs if j.project_id == project_id]
        jobs.sort(key=lambda j: j.id, reverse=True)
        return jobs[:80]

    async def cancel(self, job_id: str) -> JobRecord:
        job = self._jobs[job_id]
        job.cancel_event.set()
        if job.status in {"queued", "paused"}:
            job.status = "canceled"
            await self._persist(job)
        return job

    async def pause(self, job_id: str) -> JobRecord:
        job = self._jobs[job_id]
        job.pause_event.set()
        job.status = "paused"
        await self._persist(job)
        return job

    async def resume(self, job_id: str) -> JobRecord:
        job = self._jobs[job_id]
        job.pause_event = asyncio.Event()
        if job.status == "paused":
            job.status = "queued"
            await self._persist(job)
            await self._queue.put(job.id)
        return job

    def subscribe(self, job_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._jobs[job_id].subscribers.append(q)
        return q

    async def publish(self, job: JobRecord, event: dict[str, Any]) -> None:
        for q in list(job.subscribers):
            await q.put(event)

    async def _run(self) -> None:
        while True:
            job_id = await self._queue.get()
            job = self._jobs.get(job_id)
            if not job or job.status == "canceled":
                continue
            if job.cancel_event.is_set():
                job.status = "canceled"
                await self._persist(job)
                continue
            job.status = "running"
            job.error = None
            await self._persist(job, started=True)
            try:
                if not self._handler:
                    raise RuntimeError("No job handler registered")
                await self._handler(job)
                if job.cancel_event.is_set():
                    job.status = "canceled"
                elif job.status == "running":
                    job.status = "completed"
            except Exception as exc:
                log.exception("Job %s failed", job.id)
                job.status = "failed"
                job.error = str(exc)
            await self._persist(job, finished=True)
            await self.publish(job, {"type": "status", "status": job.status, "error": job.error})

    async def _persist(self, job: JobRecord, started: bool = False, finished: bool = False) -> None:
        db = self._project_dbs.get(job.project_id)
        if not db:
            return
        sets = ["status = ?", "streamed_text = ?", "error = ?", "result_json = ?", "context_tokens = ?"]
        params: list[Any] = [
            job.status,
            job.streamed_text,
            job.error,
            json.dumps(job.result, ensure_ascii=False) if job.result else None,
            job.context_tokens,
        ]
        if started:
            sets.append("started_at = ?")
            params.append(utcnow())
        if finished:
            sets.append("finished_at = ?")
            params.append(utcnow())
        params.append(job.id)
        await db.execute(f"UPDATE generation_jobs SET {', '.join(sets)} WHERE id = ?", params)


queue = JobQueue()


def job_public(job: JobRecord) -> dict[str, Any]:
    return {
        "id": job.id,
        "project_id": job.project_id,
        "job_type": job.job_type,
        "status": job.status,
        "payload": job.payload,
        "streamed_text": job.streamed_text,
        "result": job.result,
        "error": job.error,
        "model_name": job.model_name,
        "context_tokens": job.context_tokens,
    }
