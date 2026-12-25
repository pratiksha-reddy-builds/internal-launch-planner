"""GitHub connector tests against a simulated GitHub (no network)."""

import json

import httpx
import pytest

from connectors.base import ToolError, switches
from connectors.github import GitHubConnector

REPO = "/repos/pratiksha-reddy-builds/internal-launch-planner"
EPIC_BODY = (
    "## Stories\n\n"
    "- [x] #4 Load the EIA document library\n"
    "- [ ] #5 Build the question-answering flow\n"
)
STORY_BODY = (
    "Part of #2 (Epic: Ask FuelPulse)\n\n"
    "- https://github.com/pratiksha-reddy-builds/FuelPulse-Barrel-to-Pump/commit/c6defa2 Add the ingestion pipeline\n"
)


def raw_issue(number, title, body="", labels=("ridgeline",), state="open", **extra):
    return {
        "number": number,
        "title": title,
        "state": state,
        "body": body,
        "labels": [{"name": name} for name in labels],
        "html_url": f"https://github.com/pratiksha-reddy-builds/internal-launch-planner/issues/{number}",
        **extra,
    }


class FakeGitHub:
    """Minimal in-memory GitHub API."""

    def __init__(self):
        self.issues = {
            2: raw_issue(2, "Epic: Ask FuelPulse", EPIC_BODY, ("ridgeline", "epic")),
            4: raw_issue(4, "Ask FuelPulse: load the EIA document library", STORY_BODY, ("ridgeline", "story"), "closed"),
        }
        self.pull_request = raw_issue(9, "A pull request", pull_request={"url": "..."})
        self.fail_with: int | None = None
        self.timeout = False

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.timeout:
            raise httpx.ReadTimeout("slow", request=request)
        if self.fail_with:
            return httpx.Response(self.fail_with)
        path, method = request.url.path, request.method
        if method == "GET" and path == f"{REPO}/issues":
            return httpx.Response(200, json=[*self.issues.values(), self.pull_request])
        if method == "POST" and path == f"{REPO}/issues":
            payload = json.loads(request.content)
            number = max(self.issues) + 1
            self.issues[number] = raw_issue(number, payload["title"], payload["body"], payload["labels"])
            return httpx.Response(201, json=self.issues[number])
        if path.startswith(f"{REPO}/issues/"):
            parts = path.removeprefix(f"{REPO}/issues/").split("/")
            issue = self.issues.get(int(parts[0]))
            if issue is None:
                return httpx.Response(404)
            if method == "POST" and parts[1:] == ["labels"]:
                issue["labels"] += [{"name": name} for name in json.loads(request.content)["labels"]]
            return httpx.Response(200, json=issue)
        if method == "GET" and path.endswith("/commits"):
            return httpx.Response(200, json=[{
                "sha": "c6defa2" + "0" * 33,
                "html_url": "https://github.com/x/y/commit/c6defa2",
                "commit": {
                    "message": "feat(rag): add ingestion pipeline\n\nDetails",
                    "author": {"date": "2026-12-18T10:00:00Z"},
                },
            }])
        return httpx.Response(404)


@pytest.fixture
def fake():
    return FakeGitHub()


@pytest.fixture
def github(settings, fake):
    return GitHubConnector(settings, transport=httpx.MockTransport(fake.handler))


def test_lists_company_issues_without_pull_requests(github):
    issues = github.list_company_issues()
    assert [issue.number for issue in issues] == [2, 4]


def test_epic_lists_its_linked_stories(github):
    assert github.get_issue(2).linked_issues == [4, 5]


def test_story_knows_its_epic_and_commits(github):
    story = github.get_issue(4)
    assert story.part_of == 2
    assert story.commit_urls == ["https://github.com/pratiksha-reddy-builds/FuelPulse-Barrel-to-Pump/commit/c6defa2"]


def test_lists_branch_commits(github):
    commits = github.list_branch_commits("pratiksha-reddy-builds/FuelPulse-Barrel-to-Pump", "feature/ask-fuelpulse")
    assert commits[0].short_sha == "c6defa2"
    assert commits[0].message == "feat(rag): add ingestion pipeline"


@pytest.mark.parametrize("status, retryable", [(429, True), (403, True), (502, True), (404, False)])
def test_http_errors_become_tool_errors(github, fake, status, retryable):
    fake.fail_with = status
    with pytest.raises(ToolError) as error:
        github.get_issue(2)
    assert error.value.retryable is retryable


def test_timeout_is_retryable(github, fake):
    fake.timeout = True
    with pytest.raises(ToolError) as error:
        github.list_company_issues()
    assert error.value.retryable
    assert "timed out" in error.value.reason


def test_github_switch_blocks_reads(github):
    switches.set("github", broken=True)
    with pytest.raises(ToolError):
        github.list_company_issues()


def test_create_issue_then_repeat_does_not_duplicate(github, fake):
    first = github.create_issue("Update the FAQ after training", "Body", ["ridgeline"], "run1-followup-faq")
    second = github.create_issue("Update the FAQ after training", "Body", ["ridgeline"], "run1-followup-faq")
    assert first.created and not second.created
    assert first.location == second.location
    assert sum("newsroom:run1-followup-faq" in i["body"] for i in fake.issues.values()) == 1


def test_add_labels_only_adds_missing(github, fake):
    first = github.add_labels(2, ["announced"], "run1-label")
    second = github.add_labels(2, ["announced"], "run1-label")
    assert first.created and not second.created
    assert [l["name"] for l in fake.issues[2]["labels"]].count("announced") == 1


def test_write_switch_is_separate_from_read_switch(github):
    switches.set("github_write", broken=True)
    assert github.list_company_issues()
    with pytest.raises(ToolError):
        github.add_labels(2, ["announced"], "run1-label")
