"""GitHub tools: read company tickets (issues) and FuelPulse commits, and the
two writes the Publisher may make after Gate 3 (create a follow-up issue, add
labels).

Company tickets are issues in the company repo carrying the company label.
Pass an httpx transport to run against a simulated GitHub in tests.
"""

import re
from datetime import datetime

import httpx
from pydantic import BaseModel

from connectors.base import ToolError, WriteResult, tool
from connectors.settings import Settings

API_URL = "https://api.github.com"
PART_OF = re.compile(r"Part of #(\d+)")
TASK_LINK = re.compile(r"^\s*- \[[ xX]\] #(\d+)", re.MULTILINE)
COMMIT_URL = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/commit/[0-9a-f]{7,40}")


class Issue(BaseModel):
    number: int
    title: str
    state: str
    labels: list[str]
    body: str
    url: str
    part_of: int | None = None
    linked_issues: list[int] = []
    commit_urls: list[str] = []


class Commit(BaseModel):
    sha: str
    short_sha: str
    message: str
    url: str
    date: datetime


class GitHubConnector:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        self.settings = settings
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if settings.github_token:
            headers["Authorization"] = f"Bearer {settings.github_token}"
        self._client = httpx.Client(base_url=API_URL, headers=headers, timeout=10, transport=transport)

    def _request(self, tool_name: str, method: str, path: str, **kwargs) -> list | dict:
        try:
            response = self._client.request(method, path, **kwargs)
        except httpx.TimeoutException as exc:
            raise ToolError(tool_name, "timed out", retryable=True) from exc
        except httpx.TransportError as exc:
            raise ToolError(tool_name, f"could not connect: {exc}", retryable=True) from exc
        if response.status_code in (403, 429):
            raise ToolError(tool_name, "rate limited or not allowed", retryable=True)
        if response.status_code == 404:
            raise ToolError(tool_name, f"not found: {path}")
        if response.status_code >= 500:
            raise ToolError(tool_name, f"server error {response.status_code}", retryable=True)
        response.raise_for_status()
        return response.json()

    def _get(self, path: str, params: dict | None = None) -> list | dict:
        return self._request("github", "GET", path, params=params)

    @staticmethod
    def _to_issue(raw: dict) -> Issue:
        body = raw.get("body") or ""
        part_of = PART_OF.search(body)
        return Issue(
            number=raw["number"],
            title=raw["title"],
            state=raw["state"],
            labels=[label["name"] for label in raw.get("labels", [])],
            body=body,
            url=raw["html_url"],
            part_of=int(part_of.group(1)) if part_of else None,
            linked_issues=[int(n) for n in TASK_LINK.findall(body)],
            commit_urls=COMMIT_URL.findall(body),
        )

    @tool("github")
    def list_company_issues(self, state: str = "all") -> list[Issue]:
        raw = self._get(
            f"/repos/{self.settings.company_repo}/issues",
            {"labels": self.settings.company_label, "state": state, "per_page": 100},
        )
        # The issues endpoint also returns pull requests; keep issues only.
        return [self._to_issue(item) for item in raw if "pull_request" not in item]

    @tool("github")
    def get_issue(self, number: int) -> Issue:
        return self._to_issue(self._get(f"/repos/{self.settings.company_repo}/issues/{number}"))

    @tool("github")
    def list_branch_commits(self, repo: str, branch: str, limit: int = 30) -> list[Commit]:
        raw = self._get(f"/repos/{repo}/commits", {"sha": branch, "per_page": limit})
        return [
            Commit(
                sha=item["sha"],
                short_sha=item["sha"][:7],
                message=item["commit"]["message"].splitlines()[0],
                url=item["html_url"],
                date=item["commit"]["author"]["date"],
            )
            for item in raw
        ]

    # Writes: only the Publisher calls these, and only after Gate 3.

    @staticmethod
    def _marker(idempotency_key: str) -> str:
        return f"<!-- newsroom:{idempotency_key} -->"

    @tool("github_write")
    def create_issue(self, title: str, body: str, labels: list[str], idempotency_key: str) -> WriteResult:
        repo = self.settings.company_repo
        marker = self._marker(idempotency_key)
        existing = self._request("github_write", "GET", f"/repos/{repo}/issues", params={"state": "all", "per_page": 100})
        for item in existing:
            if marker in (item.get("body") or ""):
                return WriteResult(
                    tool="github_write", action=f"create issue: {title}", location=item["html_url"],
                    idempotency_key=idempotency_key, created=False,
                )
        created = self._request(
            "github_write", "POST", f"/repos/{repo}/issues",
            json={"title": title, "body": f"{body.strip()}\n\n{marker}\n", "labels": labels},
        )
        return WriteResult(
            tool="github_write", action=f"create issue: {title}", location=created["html_url"],
            idempotency_key=idempotency_key, created=True,
        )

    @tool("github_write")
    def add_labels(self, number: int, labels: list[str], idempotency_key: str) -> WriteResult:
        repo = self.settings.company_repo
        issue = self._request("github_write", "GET", f"/repos/{repo}/issues/{number}")
        current = {label["name"] for label in issue.get("labels", [])}
        missing = [label for label in labels if label not in current]
        if missing:
            self._request("github_write", "POST", f"/repos/{repo}/issues/{number}/labels", json={"labels": missing})
        return WriteResult(
            tool="github_write", action=f"add labels {', '.join(labels)} to #{number}", location=issue["html_url"],
            idempotency_key=idempotency_key, created=bool(missing),
        )
