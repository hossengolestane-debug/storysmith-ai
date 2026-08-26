"""StorySmith local API. Bind only to localhost."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from storysmith import __version__
from storysmith.api import ai, io, projects, studio, system
from storysmith.config import settings
from storysmith.logging_setup import configure_logging
from storysmith.services.backup import create_folder_backup
from storysmith.services.jobs import queue
from storysmith.services.store import store
from storysmith.state import app_state

log = configure_logging(debug=settings.debug, log_manuscript=settings.log_manuscript)


async def _auto_backup_loop() -> None:
    while True:
        await asyncio.sleep(6 * 3600)
        try:
            hours = int((await store.get_setting("auto_backup_hours", "6")) or "6")
            if hours <= 0:
                continue
            for project in await store.list_projects():
                create_folder_backup(project["slug"], kind="auto")
        except Exception:
            log.exception("Automatic backup failed")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await store.start()
    url = await store.get_setting("ollama_url", settings.ollama_url)
    if url:
        try:
            app_state.ollama.set_url(url)
        except ValueError:
            pass
    queue.set_handler(app_state.generation.handle)
    queue.start()
    backup_task = asyncio.create_task(_auto_backup_loop())
    log.info("StorySmith backend %s on %s:%s", __version__, settings.host, settings.port)
    try:
        yield
    finally:
        backup_task.cancel()
        await queue.stop()
        await store.close()


app = FastAPI(
    title="StorySmith AI",
    version=__version__,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)
app.include_router(projects.router)
app.include_router(studio.router)
app.include_router(ai.router)
app.include_router(io.router)
app.include_router(io.restore_router)


def run() -> None:
    import uvicorn

    uvicorn.run(
        "storysmith.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )


if __name__ == "__main__":
    run()
