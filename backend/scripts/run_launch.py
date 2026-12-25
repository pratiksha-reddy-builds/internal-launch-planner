"""Run a Newsroom launch in the terminal, stopping at each gate for you.

    cd backend
    .venv/bin/python scripts/run_launch.py --issue 2            # Ask FuelPulse
    .venv/bin/python scripts/run_launch.py --issue 3 --auto     # SharePoint, approve everything
    .venv/bin/python scripts/run_launch.py --issue 2 --break github

Offline by default: GitHub is simulated from demo-company/issues and the
placeholder model answers, so nothing touches the network. Output goes to
backend/var/outbox.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from connectors.base import switches  # noqa: E402
from connectors.settings import load_settings  # noqa: E402
from newsroom.deps import build_deps  # noqa: E402
from newsroom.runner import LaunchRunner  # noqa: E402

AUTO_ANSWERS = {
    "go_live_date": "2027-01-26",
    "how_to_access": "Raise an Access Request with IT Helpdesk (#it-helpdesk).",
}


def ask(question: str, default: str = "") -> str:
    answer = input(f"{question} " + (f"[{default}] " if default else ""))
    return answer.strip() or default


def show_gate(payload: dict) -> None:
    gate = payload["gate"]
    print(f"\n━━━ {gate.replace('_', ' ').upper()} ━━━")
    if gate == "gate_1_audience":
        plan = payload["audience_plan"]
        print(f"Tier {plan['tier']}: {plan['reason']}")
        for a in plan["audiences"]:
            print(f"  • {a['department']} ({a['tech_level']}): {a['reason']}")
    elif gate == "gate_2_plan":
        plan = payload["plan"]
        print(f"Headline: {plan['headline']}\nCore message: {plan['core_message']}")
        for dept, line in plan["audience_lines"].items():
            print(f"  • {dept}: {line}")
        print("Pieces: " + ", ".join(plan["pieces"]))
        for m in plan["timeline"]:
            print(f"  {m['on']} ({m['offset_days']:+d}): {m['what']}")
    else:
        for key, draft in payload["drafts"].items():
            report = payload["critic_reports"][key]
            mark = "✓" if report["passed"] else "⚠ flagged"
            print(f"\n[{key}] rev {draft['revision']} {mark}\n{draft['title']}\n{draft['body']}")
            for p in report["problems"]:
                print(f"   - {p['severity']}: {p['explanation']}")
        print("\nActions:")
        for a in payload["planned_actions"]:
            print(f"  [{a['id']}] {a['description']}")


def decide(payload: dict, auto: bool):
    if payload["type"] == "questions":
        print("\nThe Reporter needs answers from the data team:")
        return {q["field"]: AUTO_ANSWERS.get(q["field"], "") if auto else ask(f"  {q['question']}")
                for q in payload["questions"]}
    if payload["type"] == "ticket_unavailable":
        print(f"\n{payload['question']}")
        return "" if auto else ask("  Ticket text:")
    show_gate(payload)
    if auto:
        return {"decision": "approve"}
    choice = ask("\n[a]pprove, [e]dit or [r]eject?", "a").lower()[:1]
    if choice == "r":
        return {"decision": "reject", "note": ask("Note for the agents:")}
    if choice == "e" and payload["gate"] == "gate_1_audience":
        current = ", ".join(a["department"] for a in payload["audience_plan"]["audiences"])
        return {"decision": "edit", "audiences": [d.strip() for d in ask("Departments:", current).split(",")]}
    if choice == "e" and payload["gate"] == "gate_2_plan":
        return {"decision": "edit", "edits": {"headline": ask("Headline:", payload["plan"]["headline"])}}
    if choice == "e":
        ids = ask("Action ids to run (comma-separated, or 'all'):", "all")
        return {"decision": "approve", "approved_action_ids": "all" if ids == "all" else [i.strip() for i in ids.split(",")]}
    return {"decision": "approve"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--issue", type=int, required=True, help="Company ticket number, e.g. 2 for Ask FuelPulse")
    parser.add_argument("--auto", action="store_true", help="Approve every gate and answer questions automatically")
    parser.add_argument("--break", dest="broken", action="append", default=[], help="Switch a tool off, e.g. github")
    args = parser.parse_args()

    for tool in args.broken:
        switches.set(tool, broken=True)
    runner = LaunchRunner(build_deps(load_settings(), offline=True))
    view = runner.start(args.issue)
    while not view.done:
        view = runner.resume(view.run_id, decide(view.waiting_for, args.auto))

    state = view.state
    print(f"\n━━━ DONE ({view.run_id}) ━━━")
    for entry in state.get("actions_log", []):
        print(f"  {'✓' if entry.result else '✗'} {entry.action_id}: "
              + (entry.result.location if entry.result else entry.error))
    for error in state.get("errors", []):
        print(f"  note: {error.step} · {error.reason} → {error.handled_by}")


if __name__ == "__main__":
    main()
