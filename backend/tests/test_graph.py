"""End-to-end tests of the Newsroom flow with the placeholder model and the
simulated GitHub. No network, no keys."""

from pathlib import Path

import pytest

from connectors.base import switches
from newsroom import placeholder_responses
from newsroom.deps import build_deps
from newsroom.runner import LaunchRunner

SP_ANSWERS = {"go_live_date": "2027-01-26", "how_to_access": "Raise an Access Request with IT Helpdesk."}


@pytest.fixture
def deps(settings):
    return build_deps(settings, sleep=lambda _: None)


@pytest.fixture
def runner(deps):
    return LaunchRunner(deps)


def run_to_end(runner, issue, *, gate_1=None, ticket_text=None, answers=None, max_steps=12):
    """Drive a run, answering each pause. Returns the final view and the pauses seen."""
    view, seen = runner.start(issue, run_id=f"test-{issue}"), []
    while not view.done and len(seen) < max_steps:
        payload = view.waiting_for
        seen.append(payload.get("gate") or payload["type"])
        if payload["type"] == "questions":
            answer = answers or SP_ANSWERS
        elif payload["type"] == "ticket_unavailable":
            answer = ticket_text
        elif payload["gate"] == "gate_1_audience" and gate_1:
            answer = gate_1(payload)
        else:
            answer = {"decision": "approve"}
        view = runner.resume(view.run_id, answer)
    return view, seen


def test_ask_fuelpulse_runs_through_all_three_gates(runner):
    view, seen = run_to_end(runner, 2)
    assert view.done
    assert seen == ["gate_1_audience", "gate_2_plan", "gate_3_publish"]
    assert view.state["status"].value == "done"


def test_fact_checker_catches_planted_problems_then_rewrites_pass(runner):
    view, _ = run_to_end(runner, 2)
    state = view.state
    first_email = next(r for r in state["critic_history"] if r.piece.value == "all_staff_email" and r.revision == 0)
    quotes = {p.quote for p in first_email.problems}
    assert {"RAG", "Pinecone", "real-time"} <= quotes
    assert any(p.kind == "policy" for p in first_email.problems)  # missing AI safe-use reminder
    assert state["drafts"]["all_staff_email"].revision == 1
    assert state["drafts"]["teams_post"].revision == 1
    assert all(report.passed for report in state["critic_reports"].values())


def test_gate_1_edit_adds_finance_with_directory_details(runner):
    def add_finance(payload):
        departments = [a["department"] for a in payload["audience_plan"]["audiences"]]
        return {"decision": "edit", "audiences": departments + ["Finance"]}

    view, _ = run_to_end(runner, 2, gate_1=add_finance)
    finance = next(a for a in view.state["audience_plan"].audiences if a.department == "Finance")
    assert finance.mailing_list == "finance@ridgeline.example"
    assert "finance@ridgeline.example" in Path(view.state["actions_log"][0].result.location).read_text()


def test_publisher_writes_outbox_and_github(runner, deps, settings):
    view, _ = run_to_end(runner, 2)
    log = {entry.action_id: entry for entry in view.state["actions_log"]}
    assert all(entry.result for entry in log.values())
    outbox = settings.outbox_dir
    assert list((outbox / "email-drafts").glob("*.md"))
    assert (outbox / "wiki" / "ask-fuelpulse-how-to.md").exists()
    assert list((outbox / "calendar").glob("*.ics"))
    issues = deps.local_github.issues
    assert any(i["title"] == "Follow-up: adoption check for Ask FuelPulse" for i in issues.values())
    assert "announced" in {label["name"] for label in issues[2]["labels"]}


def test_archivist_remembers_the_launch_for_next_time(runner, deps):
    run_to_end(runner, 2, gate_1=lambda p: {
        "decision": "edit", "audiences": [a["department"] for a in p["audience_plan"]["audiences"]] + ["Finance"],
    })
    notes = deps.memory.notes()
    assert any("Ask FuelPulse" in note for note in notes)
    assert any("added Finance" in note for note in notes)


def test_sharepoint_asks_the_data_team_and_policy_removes_sales(runner):
    view, seen = run_to_end(runner, 3)
    assert seen[0] == "questions"
    state = view.state
    assert str(state["fact_sheet"].go_live_date) == "2027-01-26"
    assert state["policy_research"].removed_departments == ["Sales"]
    assert "Sales" not in [a.department for a in state["audience_plan"].audiences]


def test_github_down_asks_for_the_ticket_text_and_continues(runner):
    switches.set("github", broken=True)
    pasted = "Epic: Ask FuelPulse\nDesign doc: demo-company/wiki/design-docs/ask-fuelpulse.md"
    view, seen = run_to_end(runner, 2, ticket_text=pasted, max_steps=3)
    assert seen[0] == "ticket_unavailable"
    errors = view.state["errors"]
    assert [e.handled_by for e in errors if e.step == "intake"][:3] == ["retry", "retry", "asked_human"]
    assert view.state["launch_key"] == "ask-fuelpulse"


def test_rewrites_stop_after_two_and_flag_the_piece(runner, monkeypatch):
    responses = dict(placeholder_responses.RESPONSES)
    responses[("writer", "ask-fuelpulse", "all_staff_email", 1)] = responses[("writer", "ask-fuelpulse", "all_staff_email", 0)]
    monkeypatch.setattr("newsroom.llm.RESPONSES", responses)
    view, seen = run_to_end(runner, 2)
    state = view.state
    assert state["drafts"]["all_staff_email"].revision == 2
    assert not state["critic_reports"]["all_staff_email"].passed
    assert seen[-1] == "gate_3_publish"


def test_policy_unavailable_narrows_audience_to_data_team(runner):
    switches.set("wiki", broken=True)
    view, _ = run_to_end(runner, 2)
    state = view.state
    assert state["policy_research"].policy_confirmed is False
    assert [a.department for a in state["audience_plan"].audiences] == ["Data & Analytics"]


def test_invalid_model_output_falls_back_to_the_next_model(runner, deps):
    deps.models["main"].invalid_output_for.add("capability")
    view, _ = run_to_end(runner, 2)
    notes = [e for e in view.state["errors"] if e.step == "capability"]
    assert [n.handled_by for n in notes] == ["retry", "fallback"]
    assert view.state["capability"].plain_summary


def test_failed_write_is_logged_and_others_still_publish(runner):
    def break_email_then_approve(payload):
        switches.set("email", broken=True)
        return {"decision": "approve"}

    view, _ = run_to_end(runner, 2, gate_1=break_email_then_approve)
    log = {entry.action_id: entry for entry in view.state["actions_log"]}
    assert log["email"].error and not log["email"].result
    assert log["wiki-how-to"].result


def test_fact_checker_only_rechecks_drafts_that_changed(runner, deps):
    run_to_end(runner, 2)
    critic_calls = [call for call in deps.models["critic"].calls if call[0] == "critic"]
    # 7 first drafts, then only the 2 rewritten ones (email and Teams post).
    assert len(critic_calls) == 9


def test_run_fails_cleanly_when_every_model_fails(runner, deps):
    for role in ("main", "fast"):
        deps.models[role].invalid_output_for.add("capability")
    view = runner.start(2, run_id="all-models-down")
    assert view.state["status"].value == "failed"
    assert view.waiting_for is None
    assert view.state["errors"][-1].step == "run"
    assert "AI model unavailable" in view.state["errors"][-1].reason


def test_plan_always_includes_the_email_for_department_launches(runner, monkeypatch):
    responses = dict(placeholder_responses.RESPONSES)
    plan = dict(responses[("planner", "ask-fuelpulse")])
    plan["pieces"] = ["teams_post", "faq"]  # a model that forgets the email
    responses[("planner", "ask-fuelpulse")] = plan
    monkeypatch.setattr("newsroom.llm.RESPONSES", responses)
    view = runner.start(2, run_id="email-check")
    view = runner.resume(view.run_id, {"decision": "approve"})  # Gate 1
    assert [p.value for p in view.state["plan"].pieces] == ["all_staff_email", "teams_post", "faq"]


def test_archivist_starts_from_the_seed_and_recalls_launch_1(runner):
    view = runner.start(2, run_id="memory-check")
    notes = view.state["memory_notes"]
    assert any("announced FuelPulse" in n and "2026-11-18" in n for n in notes)
    assert any("today's price" in n for n in notes)
    assert any("212 people" in n for n in notes)


def test_memory_file_takes_over_from_the_seed_after_a_launch(runner, deps):
    run_to_end(runner, 2)
    names = [r.launch_name for r in deps.memory.launches()]
    assert names == ["FuelPulse", "Ask FuelPulse"]  # the seeded launch is kept, the new one added


def test_helpdesk_brief_is_not_blocked_by_the_audience_policy(runner):
    view, _ = run_to_end(runner, 3)
    assert view.state["critic_reports"]["helpdesk_brief"].passed
    assert view.state["drafts"]["helpdesk_brief"].revision == 0
