"""API tests: runs in the background, the live trace, gate decisions, demo
switches, the fake company workspace and surviving a restart."""

import json
import time

import pytest
from fastapi.testclient import TestClient

from newsroom.api import create_app


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings, sleep=lambda _: None))


def wait_until_paused(client, run_id, timeout=10):
    """Poll until the background run pauses or finishes."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        run = client.get(f"/api/runs/{run_id}").json()
        if not run["busy"] and (run["waiting_for"] or run["done"]):
            return run
        time.sleep(0.05)
    raise AssertionError(f"{run_id} did not pause in {timeout}s")


def start(client, issue=2):
    response = client.post("/api/runs", json={"issue_number": issue})
    assert response.status_code == 202
    return response.json()["run_id"]


def approve_all(client, run_id):
    run = wait_until_paused(client, run_id)
    while not run["done"]:
        assert client.post(f"/api/runs/{run_id}/resume", json={"answer": {"decision": "approve"}}).status_code == 202
        run = wait_until_paused(client, run_id)
    return run


def test_run_pauses_at_gate_1_then_finishes(client):
    run_id = start(client)
    run = wait_until_paused(client, run_id)
    assert run["waiting_for"]["gate"] == "gate_1_audience"
    run = approve_all(client, run_id)
    assert run["done"]
    assert run["state"]["status"] == "done"


def test_stream_replays_steps_in_newsroom_language(client):
    run_id = start(client)
    wait_until_paused(client, run_id)
    with client.stream("GET", f"/api/runs/{run_id}/stream") as response:
        lines = [line for line in response.iter_lines() if line.startswith("data: ")]
    events = [json.loads(line.removeprefix("data: ")) for line in lines]
    steps = [e for e in events if e["type"] == "step"]
    assert events[0]["type"] == "started"
    assert [s["role"] for s in steps][:3] == ["Reporter", "Archivist", "Beat Analyst"]
    assert events[-1]["type"] == "waiting"
    assert events[-1]["waiting_for"]["gate"] == "gate_1_audience"


def test_resume_is_refused_when_not_waiting(client):
    run_id = start(client)
    approve_all(client, run_id)
    assert client.post(f"/api/runs/{run_id}/resume", json={"answer": {"decision": "approve"}}).status_code == 409


def test_unknown_run_is_404(client):
    assert client.get("/api/runs/nope").status_code == 404


def test_runs_list_shows_launch_and_status(client):
    run_id = start(client)
    wait_until_paused(client, run_id)
    runs = client.get("/api/runs").json()
    assert runs[0]["run_id"] == run_id
    assert runs[0]["launch_name"] == "Ask FuelPulse"
    assert runs[0]["waiting_for"] == "gate_1_audience"


def test_switches_can_be_toggled(client):
    assert client.get("/api/switches").json()["github"] is False
    assert client.put("/api/switches/github", json={"broken": True}).json()["github"] is True
    assert client.put("/api/switches/nope", json={"broken": True}).status_code == 404


def test_outbox_shows_what_was_published(client):
    approve_all(client, start(client))
    outbox = client.get("/api/outbox").json()
    assert outbox["email_drafts"][0]["content"].startswith("Status: DRAFT (not sent)")
    assert "procurement" in outbox["teams"]
    assert {page["name"] for page in outbox["wiki"]} == {"ask-fuelpulse-how-to.md", "ask-fuelpulse-faq.md"}
    assert outbox["calendar"]


def test_mark_as_released_starts_a_run(client):
    issues = {i["number"]: i for i in client.get("/api/company/issues").json()}
    assert "released" not in issues[2]["labels"]
    started = client.post("/api/company/issues/2/release").json()["started"]
    assert len(started) == 1
    run = wait_until_paused(client, started[0])
    assert run["state"]["issue_number"] == 2
    # A second check doesn't start a duplicate run for the same ticket.
    assert client.app.state.service.check_released() == []


def test_paused_run_survives_a_restart(settings):
    first = TestClient(create_app(settings, sleep=lambda _: None))
    run_id = start(first)
    assert wait_until_paused(first, run_id)["waiting_for"]["gate"] == "gate_1_audience"

    restarted = TestClient(create_app(settings, sleep=lambda _: None))
    run = restarted.get(f"/api/runs/{run_id}").json()
    assert run["waiting_for"]["gate"] == "gate_1_audience"
    assert approve_all(restarted, run_id)["done"]


def test_company_departments_and_wiki(client):
    departments = client.get("/api/company/departments").json()
    assert len(departments) == 9
    pages = client.get("/api/company/wiki").json()
    assert any(p["path"] == "glossary.md" for p in pages)
    page = client.get("/api/company/wiki/page", params={"path": "design-docs/ask-fuelpulse.md"}).json()
    assert page["title"] == "Design doc: Ask FuelPulse"
    assert client.get("/api/company/wiki/page", params={"path": "../directory/staff.csv"}).status_code == 404


def test_stream_replays_the_whole_run_after_it_finishes(client):
    run_id = start(client)
    approve_all(client, run_id)
    with client.stream("GET", f"/api/runs/{run_id}/stream") as response:
        events = [json.loads(l.removeprefix("data: ")) for l in response.iter_lines() if l.startswith("data: ")]
    gates = [e["waiting_for"]["gate"] for e in events if e["type"] == "waiting"]
    assert gates == ["gate_1_audience", "gate_2_plan", "gate_3_publish"]
    assert events[-1]["type"] == "done"


def test_run_is_reported_as_starting_before_its_first_step_is_saved(client):
    service = client.app.state.service
    service.index.add("run-not-saved-yet", 2)  # known to the index, nothing checkpointed yet
    run = client.get("/api/runs/run-not-saved-yet").json()
    assert run["done"] is False
    assert run["waiting_for"] is None
    assert run["state"]["issue_number"] == 2


def test_failed_run_shows_as_failed_in_trace_and_list(client):
    service = client.app.state.service
    for role in ("main", "fast"):
        service.deps.models[role].invalid_output_for.add("capability")
    run_id = start(client)
    run = wait_until_paused(client, run_id)
    assert run["state"]["status"] == "failed"
    with client.stream("GET", f"/api/runs/{run_id}/stream") as response:
        events = [json.loads(l.removeprefix("data: ")) for l in response.iter_lines() if l.startswith("data: ")]
    assert events[-1]["type"] == "failed"
    assert client.get("/api/runs").json()[0]["status"] == "failed"
    assert client.post(f"/api/runs/{run_id}/resume", json={"answer": {"decision": "approve"}}).status_code == 409
