"""Runs launches in the background for the API, records live events, keeps a
small index of runs, and watches company tickets for the `released` label."""

import sqlite3
import threading
from datetime import datetime, timezone

from connectors.base import ToolError
from newsroom.deps import Deps
from newsroom.events import EventLog
from newsroom.runner import LaunchRunner, RunView


class RunIndex:
    """run_id → issue number and start time, in the same SQLite file as the checkpoints."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.lock = threading.Lock()
        with self.lock:
            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS newsroom_runs (run_id TEXT PRIMARY KEY, issue_number INTEGER, started_at TEXT)"
            )
            self.conn.commit()

    def add(self, run_id: str, issue_number: int) -> None:
        with self.lock:
            self.conn.execute(
                "INSERT OR IGNORE INTO newsroom_runs VALUES (?, ?, ?)",
                (run_id, issue_number, datetime.now(timezone.utc).isoformat()),
            )
            self.conn.commit()

    def get(self, run_id: str) -> dict | None:
        with self.lock:
            row = self.conn.execute(
                "SELECT run_id, issue_number, started_at FROM newsroom_runs WHERE run_id = ?", (run_id,)
            ).fetchone()
        return {"run_id": row[0], "issue_number": row[1], "started_at": row[2]} if row else None

    def all(self) -> list[dict]:
        with self.lock:
            rows = self.conn.execute(
                "SELECT run_id, issue_number, started_at FROM newsroom_runs ORDER BY started_at DESC"
            ).fetchall()
        return [{"run_id": r, "issue_number": n, "started_at": t} for r, n, t in rows]


class LaunchService:
    def __init__(self, deps: Deps, runner: LaunchRunner, index: RunIndex) -> None:
        self.deps = deps
        self.runner = runner
        self.index = index
        self.events = EventLog()
        self._busy: set[str] = set()
        self._lock = threading.Lock()

    def _work(self, run_id: str, action) -> None:
        try:
            view: RunView = action(lambda node, update: self.events.step(run_id, node, update))
            status = view.state.get("status")
            if getattr(status, "value", status) == "failed":
                reason = view.state["errors"][-1].reason if view.state.get("errors") else "unknown error"
                self.events.add(run_id, {"type": "failed", "reason": reason})
            elif view.done:
                self.events.add(run_id, {"type": "done"})
            else:
                self.events.add(run_id, {"type": "waiting", "waiting_for": view.waiting_for})
        except Exception as exc:  # noqa: BLE001 - report any crash to the trace instead of losing it
            self.events.add(run_id, {"type": "failed", "reason": f"{type(exc).__name__}: {exc}"})
        finally:
            with self._lock:
                self._busy.discard(run_id)

    def _launch(self, run_id: str, action) -> None:
        with self._lock:
            if run_id in self._busy:
                raise RuntimeError(f"{run_id} is already running")
            self._busy.add(run_id)
        threading.Thread(target=self._work, args=(run_id, action), daemon=True).start()

    def is_busy(self, run_id: str) -> bool:
        with self._lock:
            return run_id in self._busy

    def start(self, issue_number: int, run_id: str) -> None:
        self.index.add(run_id, issue_number)
        self.events.add(run_id, {"type": "started", "issue_number": issue_number})
        self._launch(run_id, lambda on_step: self.runner.start(issue_number, run_id, on_step))

    def resume(self, run_id: str, answer) -> None:
        self.events.add(run_id, {"type": "resumed"})
        self._launch(run_id, lambda on_step: self.runner.resume(run_id, answer, on_step))

    # Watcher: start a run for each released, not yet announced company ticket.

    def check_released(self) -> list[str]:
        try:
            issues = self.deps.github.list_company_issues(state="all")
        except ToolError:
            return []
        started_issues = {run["issue_number"] for run in self.index.all()}
        started = []
        for issue in issues:
            if "released" in issue.labels and "announced" not in issue.labels and issue.number not in started_issues:
                run_id = f"run-{issue.number}-{datetime.now(timezone.utc):%H%M%S}"
                self.start(issue.number, run_id)
                started.append(run_id)
        return started

    def watch(self, stop: threading.Event, poll_seconds: int) -> None:
        while not stop.wait(poll_seconds):
            self.check_released()
