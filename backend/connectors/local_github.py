"""A simulated GitHub built from demo-company/issues/*.md, for offline runs.

Serves the same API shapes GitHubConnector uses (issues, one issue, create
issue, add labels, branch commits), so the whole flow runs with no network and
no token. Issue numbers follow the draft order, matching the real issues.
"""

import json
import re
from pathlib import Path

import httpx

PLACEHOLDER = re.compile(r"\{\{issue:(\d{2})\}\}")
COMMIT_LINE = re.compile(r"(https://github\.com/[\w.-]+/[\w.-]+/commit/([0-9a-f]{7,40})) (.+)")


class LocalGitHub:
    def __init__(self, issues_dir: Path, owner_repo: str) -> None:
        self.base = f"/repos/{owner_repo}"
        drafts = sorted(issues_dir.glob("[0-9][0-9]-*.md"))
        numbers = {path.name[:2]: index for index, path in enumerate(drafts, start=1)}
        self.issues: dict[int, dict] = {}
        for path in drafts:
            _, front, body = path.read_text().split("---\n", 2)
            meta = dict(line.split(":", 1) for line in front.strip().splitlines())
            number = numbers[path.name[:2]]
            body = PLACEHOLDER.sub(lambda m: f"#{numbers[m.group(1)]}", body.strip())
            self.issues[number] = self._issue(
                number,
                meta["title"].strip().strip('"'),
                body,
                [label.strip() for label in meta["labels"].strip().strip("[]").split(",")],
                meta["state"].strip(),
            )
        self.commits = [
            {
                "sha": match.group(2).ljust(40, "0"),
                "html_url": match.group(1),
                "commit": {"message": match.group(3), "author": {"date": "2026-12-18T12:00:00Z"}},
            }
            for issue in self.issues.values()
            for match in COMMIT_LINE.finditer(issue["body"])
        ]

    def _issue(self, number: int, title: str, body: str, labels: list[str], state: str = "open") -> dict:
        return {
            "number": number,
            "title": title,
            "state": state,
            "body": body,
            "labels": [{"name": name} for name in labels],
            "html_url": f"https://github.com{self.base.removeprefix('/repos')}/issues/{number}",
        }

    def handler(self, request: httpx.Request) -> httpx.Response:
        path, method = request.url.path, request.method
        if path == f"{self.base}/issues":
            if method == "POST":
                payload = json.loads(request.content)
                number = max(self.issues) + 1
                self.issues[number] = self._issue(number, payload["title"], payload["body"], payload.get("labels", []))
                return httpx.Response(201, json=self.issues[number])
            label = request.url.params.get("labels")
            state = request.url.params.get("state", "open")
            items = [
                issue for issue in self.issues.values()
                if (not label or label in {l["name"] for l in issue["labels"]})
                and (state == "all" or issue["state"] == state)
            ]
            return httpx.Response(200, json=items)
        if path.startswith(f"{self.base}/issues/"):
            parts = path.removeprefix(f"{self.base}/issues/").split("/")
            issue = self.issues.get(int(parts[0]))
            if issue is None:
                return httpx.Response(404)
            if method == "POST" and parts[1:] == ["labels"]:
                issue["labels"] += [{"name": name} for name in json.loads(request.content)["labels"]]
            return httpx.Response(200, json=issue)
        if path.endswith("/commits"):
            return httpx.Response(200, json=self.commits)
        return httpx.Response(404)

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self.handler)
