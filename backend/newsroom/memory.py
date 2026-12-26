"""Archivist's long-term memory: one JSON file of past launches.

Read at the start of a run (as short notes for the Desk Editor, Assignment
Editor and Writers) and written at the end. When the file doesn't exist yet,
it starts from the company's seed file (launches announced before Newsroom).
"""

import json
from pathlib import Path

from pydantic import BaseModel


class LaunchRecord(BaseModel):
    launch_name: str
    issue_number: int
    announced_on: str
    tier: int
    audiences: list[str]
    headline: str
    added_by_editor: list[str] = []
    removed_by_editor: list[str] = []
    published: list[str] = []
    top_question: str | None = None
    adoption: str | None = None


class MemoryStore:
    def __init__(self, path: Path, seed: Path | None = None) -> None:
        self.path = path
        self.seed = seed

    def launches(self) -> list[LaunchRecord]:
        source = self.path if self.path.exists() else self.seed
        if source is None or not source.exists():
            return []
        return [LaunchRecord(**item) for item in json.loads(source.read_text())]

    def save(self, record: LaunchRecord) -> None:
        records = [r for r in self.launches() if r.issue_number != record.issue_number] + [record]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps([r.model_dump() for r in records], indent=2))

    def notes(self) -> list[str]:
        notes = []
        for r in self.launches():
            notes.append(
                f"On {r.announced_on} we announced {r.launch_name} (tier {r.tier}) to {', '.join(r.audiences)}. "
                f"Headline: {r.headline}"
            )
            for department in r.added_by_editor:
                notes.append(f"The editor-in-chief added {department} to the audience for {r.launch_name}.")
            for department in r.removed_by_editor:
                notes.append(f"The editor-in-chief removed {department} from the audience for {r.launch_name}.")
            if r.adoption:
                notes.append(f"Adoption after {r.launch_name}: {r.adoption}")
            if r.top_question:
                notes.append(f"Most common question after {r.launch_name}: {r.top_question}")
        return notes
