"""Write tools for the fake company systems: wiki, Teams, email and calendar.

Everything lands in the local outbox (backend/var/outbox), which the app shows
as the company's Teams channels, email drafts and calendar. Each write takes an
idempotency key; repeating a key returns the earlier result instead of
writing twice. Email is only ever saved as a draft.
"""

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from connectors.base import ToolError, WriteResult, tool
from connectors.settings import Settings

SAFE = re.compile(r"[^a-z0-9_-]+")


def _slug(text: str) -> str:
    slug = SAFE.sub("-", text.lower()).strip("-")
    if not slug:
        raise ToolError("outbox", f"cannot make a file name from {text!r}")
    return slug


class OutboxConnector:
    def __init__(self, settings: Settings) -> None:
        self.root = settings.outbox_dir

    def _dir(self, name: str) -> Path:
        path = self.root / name
        path.mkdir(parents=True, exist_ok=True)
        return path

    @tool("wiki_publish")
    def publish_wiki_page(self, slug: str, title: str, markdown: str, idempotency_key: str) -> WriteResult:
        path = self._dir("wiki") / f"{_slug(slug)}.md"
        result = WriteResult(
            tool="wiki_publish", action=f"publish wiki page: {title}", location=str(path),
            idempotency_key=idempotency_key, created=False,
        )
        if path.exists():
            if f"newsroom_key: {idempotency_key}" in path.read_text():
                return result
            raise ToolError("wiki_publish", f"a different page already exists at {path.name}")
        path.write_text(f"---\ntitle: {title}\nnewsroom_key: {idempotency_key}\n---\n\n{markdown.strip()}\n")
        return result.model_copy(update={"created": True})

    @tool("teams")
    def post_to_teams(self, channel: str, text: str, idempotency_key: str) -> WriteResult:
        path = self._dir("teams") / f"{_slug(channel)}.jsonl"
        result = WriteResult(
            tool="teams", action=f"post to {channel}", location=str(path),
            idempotency_key=idempotency_key, created=False,
        )
        if path.exists():
            for line in path.read_text().splitlines():
                if json.loads(line)["key"] == idempotency_key:
                    return result
        post = {
            "key": idempotency_key,
            "channel": channel,
            "posted_at": datetime.now(timezone.utc).isoformat(),
            "author": "Data & Analytics team (via Newsroom)",
            "text": text,
        }
        with path.open("a") as f:
            f.write(json.dumps(post) + "\n")
        return result.model_copy(update={"created": True})

    @tool("email")
    def create_email_draft(self, to: list[str], subject: str, body: str, idempotency_key: str) -> WriteResult:
        path = self._dir("email-drafts") / f"{_slug(idempotency_key)}.md"
        result = WriteResult(
            tool="email", action=f"create email draft: {subject}", location=str(path),
            idempotency_key=idempotency_key, created=False,
        )
        if path.exists():
            return result
        path.write_text(
            f"Status: DRAFT (not sent)\nTo: {', '.join(to)}\nSubject: {subject}\n\n{body.strip()}\n"
        )
        return result.model_copy(update={"created": True})

    @tool("calendar")
    def book_calendar_event(
        self,
        title: str,
        start: datetime,
        duration_minutes: int,
        attendees: list[str],
        description: str,
        idempotency_key: str,
    ) -> WriteResult:
        path = self._dir("calendar") / f"{_slug(idempotency_key)}.ics"
        result = WriteResult(
            tool="calendar", action=f"book {title}", location=str(path),
            idempotency_key=idempotency_key, created=False,
        )
        if path.exists():
            return result
        fmt = "%Y%m%dT%H%M%S"
        end = start + timedelta(minutes=duration_minutes)
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Newsroom//Ridgeline demo//EN",
            "BEGIN:VEVENT",
            f"UID:{_slug(idempotency_key)}@newsroom",
            f"DTSTAMP:{datetime.now(timezone.utc).strftime(fmt)}Z",
            f"DTSTART:{start.strftime(fmt)}",
            f"DTEND:{end.strftime(fmt)}",
            f"SUMMARY:{title}",
            f"DESCRIPTION:{description.replace(chr(10), ' ')}",
            *[f"ATTENDEE:mailto:{email}" for email in attendees],
            "END:VEVENT",
            "END:VCALENDAR",
        ]
        path.write_text("\r\n".join(lines) + "\r\n")
        return result.model_copy(update={"created": True})
