"""Score Newsroom: Fact-Checker catch rate and false alarms, audience choice,
plain language, rewrites, cost and time.

    cd backend
    .venv/bin/python -m evals.run_evals                 # placeholder model: free, rules-only Fact-Checker
    .venv/bin/python -m evals.run_evals --live          # real models (OpenRouter + Pinecone), costs money
    .venv/bin/python -m evals.run_evals --live --skip-e2e
    .venv/bin/python -m evals.run_evals --live --skip-e2e --repeats 3 \
        --critic mistralai/mistral-5-flash --critic anthropic/claude-haiku-5.5   # compare Fact-Checker models

Writes docs/evals/results.json and docs/evals/results.md.
"""

import argparse
import json
import re
import tempfile
import time
from datetime import date
from pathlib import Path

from connectors.settings import REPO_ROOT, load_settings
from evals.cases import AUDIENCE_CASES, FACT_CHECK_CASES, OLD_CRITIC_TASK
from newsroom.agents import critic
from newsroom.deps import build_deps
from newsroom.llm import OpenRouterModel, PlaceholderModel
from newsroom.placeholder_responses import RESPONSES
from newsroom.runner import LaunchRunner
from newsroom.schemas import AudiencePlan, Capability, Draft, FactSheet, PieceType, PolicyFinding

OUT_DIR = REPO_ROOT / "docs" / "evals"
SP_ANSWERS = {"go_live_date": "2027-01-26", "how_to_access": "Raise an Access Request with IT Helpdesk (#it-helpdesk)."}
LOW_TECH_PIECES = {"all_staff_email", "teams_post"}


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _syllables(word: str) -> int:
    groups = re.findall(r"[aeiouy]+", word.lower())
    count = len(groups) - (1 if word.lower().endswith("e") and len(groups) > 1 else 0)
    return max(1, count)


def reading_ease(text: str) -> float:
    """Flesch reading ease: 60+ is plain English, 30 or less is hard."""
    text = re.sub(r"[*#`>_]", " ", text)
    words = re.findall(r"[A-Za-z']+", text)
    sentences = max(1, len(re.findall(r"[.!?]+(\s|$)", text)) + text.count("\n- "))
    if not words:
        return 0.0
    syllables = sum(_syllables(w) for w in words)
    return round(206.835 - 1.015 * (len(words) / sentences) - 84.6 * (syllables / len(words)), 1)


def total_cost(deps) -> float:
    return round(sum(u.cost or 0 for m in deps.models.values() for u in getattr(m, "usage", [])), 4)


# ---------- Fact-Checker ----------

def fact_check_state():
    return {
        "launch_key": "ask-fuelpulse",
        "fact_sheet": FactSheet.model_validate(RESPONSES[("intake", "ask-fuelpulse")]),
        "capability": Capability.model_validate(RESPONSES[("capability", "ask-fuelpulse")]),
        "policy_research": PolicyFinding.model_validate(RESPONSES[("policy_research", "ask-fuelpulse")]),
        "audience_plan": AudiencePlan.model_validate(RESPONSES[("audience", "ask-fuelpulse")]),
    }


def caught(problems, expect) -> bool:
    blockers = [p for p in problems if p.severity == "blocker"]
    if expect["term"] is None:
        return any(p.kind == expect["kind"] for p in blockers)
    term = _norm(expect["term"])
    return any(term in _norm(p.quote) or term in _norm(p.explanation) for p in blockers)


def run_fact_check(deps, variant: str, repeats: int = 1) -> dict:
    """variant: "rules" (no model), "old" (old prompt, no quote guard) or "new" (current).

    With repeats > 1 every case runs that many times; counts are averaged, because models vary between runs.
    """
    if repeats > 1:
        runs = [run_fact_check(deps, variant) for _ in range(repeats)]
        merged = {**runs[-1], "repeats": repeats}
        for key in ("caught", "false_alarms"):
            merged[key] = round(sum(r[key] for r in runs) / repeats, 1)
        merged["per_run"] = [(r["caught"], r["false_alarms"]) for r in runs]
        return merged
    state = fact_check_state()
    glossary = critic.parse_glossary(deps.wiki.read_page("glossary.md"))
    levels = {d.name: d.tech_level for d in deps.directory.list_departments()}
    saved = (critic.CRITIC_TASK, critic.QUOTE_GUARD, deps.models["critic"])
    if variant == "rules":
        deps.models["critic"] = PlaceholderModel("rules-only")  # canned critic answer has no problems
    elif variant == "old":
        critic.CRITIC_TASK, critic.QUOTE_GUARD = OLD_CRITIC_TASK, False
    rows = []
    try:
        for case in FACT_CHECK_CASES:
            draft = Draft(piece=PieceType(case["piece"]), audience=case["audience"], title="Ask FuelPulse", body=case["body"])
            problems, _ = critic.check_draft(draft, state, glossary, levels, deps)
            blockers = [p for p in problems if p.severity == "blocker"]
            row = {"id": case["id"], "planted": case["expect"] is not None, "blockers": len(blockers),
                   "flags": [f"{p.kind}: {p.quote[:60]}" for p in blockers]}
            row["ok"] = caught(problems, case["expect"]) if case["expect"] else not blockers
            rows.append(row)
    finally:
        critic.CRITIC_TASK, critic.QUOTE_GUARD, deps.models["critic"] = saved
    planted = [r for r in rows if r["planted"]]
    clean = [r for r in rows if not r["planted"]]
    return {
        "variant": variant,
        "caught": sum(r["ok"] for r in planted), "planted": len(planted),
        "false_alarms": sum(not r["ok"] for r in clean), "clean": len(clean),
        "rows": rows,
    }


# ---------- End to end ----------

def run_launch(settings, issue: int) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        run_settings = settings.model_copy(update={
            "outbox_dir": Path(tmp) / "outbox", "memory_file": Path(tmp) / "memory.json",
        })
        deps = build_deps(run_settings)
        runner = LaunchRunner(deps)
        started = time.time()
        view = runner.start(issue, run_id=f"eval-{issue}")
        while not view.done:
            waiting = view.waiting_for
            if waiting is None:  # failed
                break
            view = runner.resume(view.run_id, SP_ANSWERS if waiting["type"] == "questions" else {"decision": "approve"})
        state = view.state
        audiences = [a.department for a in state["audience_plan"].audiences] if "audience_plan" in state else []
        case = AUDIENCE_CASES.get(issue, {"must_include": [], "must_exclude": []})
        glossary = critic.parse_glossary(deps.wiki.read_page("glossary.md"))
        levels = {d.name: d.tech_level for d in deps.directory.list_departments()}
        plain = {}
        for key, draft in state.get("drafts", {}).items():
            if key in LOW_TECH_PIECES:
                jargon = [p.quote for p in critic.rule_checks(draft, state, glossary, levels) if p.kind == "jargon"]
                plain[key] = {"reading_ease": reading_ease(draft.body), "jargon": jargon}
        return {
            "issue": issue,
            "launch": getattr(state.get("fact_sheet"), "launch_name", f"#{issue}"),
            "status": getattr(state.get("status"), "value", state.get("status")),
            "seconds": round(time.time() - started),
            "cost": total_cost(deps),
            "audiences": audiences,
            "audience_ok": all(d in audiences for d in case["must_include"])
                           and not any(d in audiences for d in case["must_exclude"]),
            "policy_removed": state["policy_research"].removed_departments if "policy_research" in state else [],
            "pieces": list(state.get("drafts", {})),
            "rewrites": sum(d.revision for d in state.get("drafts", {}).values()),
            "sent_back": sorted({r.piece.value for r in state.get("critic_history", []) if not r.passed}),
            "plain_language": plain,
            "actions_ok": sum(1 for e in state.get("actions_log", []) if e.result),
            "actions": len(state.get("actions_log", [])),
        }


# ---------- Report ----------

def write_report(results: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "results.json").write_text(json.dumps(results, indent=2))
    lines = [
        "# Newsroom evaluation results",
        "",
        f"Run on {results['date']} with **{results['models']}** models. Generated by `backend/evals/run_evals.py`.",
        "",
        "## Fact-Checker: planted mistakes and false alarms",
        "",
        "Ten drafts each carry one planted mistake (a real-time claim, wrong access steps, jargon for drivers, a "
        "price forecast, today's price, company data it doesn't have, a wrong go-live date, a wrong owner, a "
        "missing safe-use reminder, restricted data). Four drafts are clean. A false alarm is a blocker on a clean draft.",
        "",
        "| Fact-Checker | Mistakes caught | False alarms |",
        "|---|---|---|",
    ]
    labels = {"rules": "Rules only (glossary, schedule, policy)", "old": "Rules + model, old prompt",
              "new": "Rules + model, tightened prompt + quote guard"}
    for fc in results["fact_check"]:
        label = f"Rules + {fc['critic_model']}" if fc.get("critic_model") else labels[fc["variant"]]
        repeats = f" (average of {fc['repeats']} runs)" if fc.get("repeats") else ""
        lines.append(f"| {label}{repeats} | {fc['caught']} / {fc['planted']} | {fc['false_alarms']} / {fc['clean']} |")
    best = results["fact_check"][-1]
    missed = [r["id"] for r in best["rows"] if r["planted"] and not r["ok"]]
    alarms = [f"{r['id']} ({'; '.join(r['flags'])})" for r in best["rows"] if not r["planted"] and not r["ok"]]
    lines += ["", f"Missed by the current Fact-Checker: {', '.join(missed) or 'none'}.",
              f"False alarms: {', '.join(alarms) or 'none'}.", ""]
    if results.get("e2e"):
        lines += ["## End-to-end launches", "",
                  "| Launch | Audience correct | Policy removed | Pieces | Sent back by Fact-Checker | Rewrites | "
                  "Actions published | Time | Cost |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for run in results["e2e"]:
            lines.append(
                f"| {run['launch']} | {'yes' if run['audience_ok'] else 'no'} ({', '.join(run['audiences'])}) | "
                f"{', '.join(run['policy_removed']) or '–'} | {len(run['pieces'])} | {', '.join(run['sent_back']) or '–'} | "
                f"{run['rewrites']} | {run['actions_ok']} / {run['actions']} | {run['seconds']} s | ${run['cost']:.2f} |"
            )
        lines += ["", "### Plain language (pieces for low-tech audiences)", "",
                  "Flesch reading ease: 60 or more reads as plain English. Jargon is checked against the company glossary.", "",
                  "| Launch | Piece | Reading ease | Jargon found |", "|---|---|---|---|"]
        for run in results["e2e"]:
            for piece, score in run["plain_language"].items():
                lines.append(f"| {run['launch']} | {piece} | {score['reading_ease']} | {', '.join(score['jargon']) or 'none'} |")
    lines += ["", f"Total cost of this evaluation: ${results['cost']:.2f}.", ""]
    (OUT_DIR / "results.md").write_text("\n".join(lines))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--live", action="store_true", help="use OpenRouter models (costs money)")
    parser.add_argument("--skip-e2e", action="store_true", help="only the Fact-Checker cases")
    parser.add_argument("--repeats", type=int, default=1, help="run each Fact-Checker case this many times")
    parser.add_argument("--critic", action="append", default=[], help="compare these Fact-Checker models (live only)")
    args = parser.parse_args()

    settings = load_settings().model_copy(update={"models_backend": "openrouter" if args.live else "placeholder"})
    with tempfile.TemporaryDirectory() as tmp:
        deps = build_deps(settings.model_copy(update={"outbox_dir": Path(tmp) / "o", "memory_file": Path(tmp) / "m.json"}))
        if args.critic and args.live:
            fact_check = []
            for model in args.critic:
                deps.models["critic"] = OpenRouterModel(
                    f"critic ({model})", model, settings.openrouter_api_key,
                    max_tokens=settings.max_output_tokens, reasoning=settings.reasoning_critic,
                )
                result = run_fact_check(deps, "new", args.repeats)
                result["critic_model"] = model
                result["cost"] = total_cost(deps)
                fact_check.append(result)
        else:
            variants = ["rules", "old", "new"] if args.live else ["rules"]
            fact_check = [run_fact_check(deps, v, args.repeats if v != "rules" else 1) for v in variants]
        cost = total_cost(deps)
    for fc in fact_check:
        label = fc.get("critic_model", fc["variant"])
        print(f"Fact-Checker {label:32s}: caught {fc['caught']}/{fc['planted']}, false alarms {fc['false_alarms']}/{fc['clean']}"
              + (f"  per run {fc['per_run']}" if fc.get("per_run") else ""))
    e2e = []
    if not args.skip_e2e:
        for issue in (2, 3):
            run = run_launch(settings, issue)
            e2e.append(run)
            cost += run["cost"]
            print(f"Launch #{issue} {run['launch']}: {run['status']}, audience ok={run['audience_ok']}, "
                  f"sent back {run['sent_back']}, {run['seconds']}s, ${run['cost']:.2f}")
    results = {
        "date": str(date.today()),
        "models": f"OpenRouter ({settings.model_main}, {settings.model_fast}, {settings.model_critic})" if args.live else "placeholder",
        "fact_check": fact_check,
        "e2e": e2e,
        "cost": round(cost, 4),
    }
    write_report(results)
    print(f"Wrote {OUT_DIR / 'results.md'} (total cost ${cost:.2f})")


if __name__ == "__main__":
    main()
