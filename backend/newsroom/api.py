"""Newsroom API: runs, live trace (server-sent events), gate decisions, demo
switches and the fake company workspace. main.py builds the app from backend/.env."""

import json
import sqlite3
import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from connectors.base import ToolError, switches
from connectors.settings import Settings, load_settings
from newsroom.deps import build_deps
from newsroom.runner import LaunchRunner, RunView, sqlite_checkpointer
from newsroom.service import LaunchService, RunIndex

SWITCHABLE = ["github", "wiki", "wiki_search", "directory", "wiki_publish", "teams", "email", "calendar", "github_write"]


class StartRun(BaseModel):
    issue_number: int


class Resume(BaseModel):
    answer: dict | str


class SwitchState(BaseModel):
    broken: bool


def create_app(settings: Settings | None = None, *, sleep=None) -> FastAPI:
    settings = settings or load_settings()
    deps = build_deps(settings, offline=settings.offline, **({"sleep": sleep} if sleep else {}))
    checkpointer = sqlite_checkpointer(settings.checkpoint_db)
    index = RunIndex(sqlite3.connect(settings.checkpoint_db, check_same_thread=False))
    service = LaunchService(deps, LaunchRunner(deps, checkpointer), index)
    stop = threading.Event()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.watch:
            threading.Thread(target=service.watch, args=(stop, settings.poll_seconds), daemon=True).start()
        yield
        stop.set()

    app = FastAPI(title="Newsroom API", lifespan=lifespan)
    app.state.service = service
    app.state.settings = settings

    def run_or_404(run_id: str) -> RunView:
        if service.runner.exists(run_id):
            return service.runner.view(run_id)
        known = service.index.get(run_id)
        if known is None:
            raise HTTPException(404, f"No run called {run_id}")
        # Started but its first step isn't saved yet: report it as starting, not missing.
        return RunView(run_id=run_id, done=False, state={"run_id": run_id, "issue_number": known["issue_number"]})

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "newsroom"}

    # Runs

    @app.post("/api/runs", status_code=202)
    def start_run(body: StartRun) -> dict:
        run_id = f"run-{body.issue_number}-{uuid.uuid4().hex[:6]}"
        service.start(body.issue_number, run_id)
        return {"run_id": run_id}

    @app.get("/api/runs")
    def list_runs() -> list[dict]:
        runs = []
        for run in service.index.all():
            view = run_or_404(run["run_id"])
            status = view.state.get("status")
            runs.append({
                **run,
                "launch_name": getattr(view.state.get("fact_sheet"), "launch_name", None),
                "status": "running" if service.is_busy(run["run_id"]) else getattr(status, "value", status),
                "waiting_for": (view.waiting_for or {}).get("gate") or (view.waiting_for or {}).get("type"),
                "done": view.done,
            })
        return runs

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str) -> dict:
        view = run_or_404(run_id)
        return jsonable_encoder({**view.model_dump(), "busy": service.is_busy(run_id)})

    @app.post("/api/runs/{run_id}/resume", status_code=202)
    def resume_run(run_id: str, body: Resume) -> dict:
        view = run_or_404(run_id)
        if service.is_busy(run_id):
            raise HTTPException(409, "This run is still working; wait for it to pause.")
        if view.waiting_for is None:
            raise HTTPException(409, "This run is not waiting for a decision.")
        service.resume(run_id, body.answer)
        return {"run_id": run_id}

    @app.get("/api/runs/{run_id}/stream")
    def stream_run(run_id: str, since: int = 0) -> StreamingResponse:
        """Server-sent events: every step so far, then new ones until the run pauses, ends or fails."""

        def events():
            index = since
            while True:
                batch = service.events.since(run_id, index, timeout=15)
                if not batch:
                    yield ": keep-alive\n\n"
                    if not service.is_busy(run_id):
                        return
                    continue
                for event in batch:
                    index += 1
                    yield f"id: {index}\ndata: {json.dumps(jsonable_encoder(event))}\n\n"
                # Stop once caught up with a run that has paused or ended (not at an earlier, replayed pause).
                if not service.is_busy(run_id) and service.events.count(run_id) <= index:
                    return

        return StreamingResponse(events(), media_type="text/event-stream")

    # Demo controls

    @app.get("/api/switches")
    def get_switches() -> dict[str, bool]:
        return {tool: switches.is_broken(tool) for tool in SWITCHABLE}

    @app.put("/api/switches/{tool}")
    def set_switch(tool: str, body: SwitchState) -> dict[str, bool]:
        if tool not in SWITCHABLE:
            raise HTTPException(404, f"Unknown tool {tool}")
        switches.set(tool, broken=body.broken)
        return get_switches()

    # Company workspace (fake systems)

    @app.get("/api/company/issues")
    def company_issues() -> list[dict]:
        try:
            return jsonable_encoder(deps.github.list_company_issues(state="all"))
        except ToolError as error:
            raise HTTPException(503, error.reason) from error

    @app.get("/api/company/departments")
    def company_departments() -> list[dict]:
        try:
            return jsonable_encoder(deps.directory.list_departments())
        except ToolError as error:
            raise HTTPException(503, error.reason) from error

    @app.get("/api/company/wiki")
    def company_wiki() -> list[dict]:
        try:
            return jsonable_encoder(deps.wiki.list_pages())
        except ToolError as error:
            raise HTTPException(503, error.reason) from error

    @app.get("/api/company/wiki/page")
    def company_wiki_page(path: str) -> dict:
        try:
            return jsonable_encoder(deps.wiki.read_page(path))
        except ToolError as error:
            raise HTTPException(404 if "not" in error.reason else 503, error.reason) from error

    @app.post("/api/company/issues/{number}/release")
    def release_issue(number: int) -> dict:
        """Add the `released` label (the demo's "Mark as Released" button), then check for new launches."""
        if not settings.offline:
            raise HTTPException(409, "Online mode: add the `released` label on GitHub instead.")
        try:
            deps.github.add_labels(number, ["released"], f"release-{number}")
        except ToolError as error:
            raise HTTPException(503, error.reason) from error
        return {"started": service.check_released()}

    @app.get("/api/outbox")
    def outbox() -> dict:
        root = settings.outbox_dir
        teams = {}
        for path in sorted((root / "teams").glob("*.jsonl")):
            teams[path.stem] = [json.loads(line) for line in path.read_text().splitlines()]
        return {
            "teams": teams,
            "email_drafts": _files(root / "email-drafts", "*.md"),
            "wiki": _files(root / "wiki", "*.md"),
            "calendar": _files(root / "calendar", "*.ics"),
        }

    return app


def _files(folder: Path, pattern: str) -> list[dict]:
    return [{"name": p.name, "content": p.read_text()} for p in sorted(folder.glob(pattern))]

