"""Create the Ridgeline Freight Co. demo issues on GitHub from demo-company/issues/*.md.

Each draft has front matter (title, labels, state) and a body. `{{issue:NN}}`
in a body is replaced with the real number of draft NN once all issues exist.
Safe to re-run: issues that already exist (same title, `ridgeline` label) are
reused, not duplicated.

Uses the GitHub CLI (`gh`). Authentication comes from the environment, e.g.
    GH_TOKEN=$(gh auth token --user pratiksha-reddy-builds) python3 scripts/seed_demo_issues.py
"""

import json
import re
import subprocess
from pathlib import Path

REPO = "pratiksha-reddy-builds/internal-launch-planner"
DRAFTS_DIR = Path(__file__).resolve().parent.parent / "demo-company" / "issues"
LABELS = {
    "ridgeline": ("0f6e78", "Fictional Ridgeline Freight Co. demo ticket"),
    "epic": ("5b6b75", "A launch: a body of work that ships together"),
    "story": ("d5dde2", "A piece of work inside an epic"),
    "released": ("b26a00", "Live; Newsroom should announce it"),
    "announced": ("2e7d4f", "Newsroom has announced it"),
}
PLACEHOLDER = re.compile(r"\{\{issue:(\d{2})\}\}")


def gh(*args: str, stdin: str | None = None) -> str:
    result = subprocess.run(
        ["gh", *args, "-R", REPO], input=stdin, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def parse_draft(path: Path) -> dict:
    _, front, body = path.read_text().split("---\n", 2)
    meta = {}
    for line in front.strip().splitlines():
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    return {
        "key": path.name[:2],
        "title": meta["title"].strip('"'),
        "labels": [label.strip() for label in meta["labels"].strip("[]").split(",")],
        "state": meta["state"],
        "body": body.strip() + "\n",
    }


def ensure_labels() -> None:
    existing = {label["name"] for label in json.loads(gh("label", "list", "--json", "name", "--limit", "200"))}
    for name, (color, description) in LABELS.items():
        if name not in existing:
            gh("label", "create", name, "--color", color, "--description", description)
            print(f"created label {name}")


def main() -> None:
    drafts = [parse_draft(p) for p in sorted(DRAFTS_DIR.glob("[0-9][0-9]-*.md"))]
    ensure_labels()

    existing = json.loads(
        gh("issue", "list", "--label", "ridgeline", "--state", "all", "--json", "number,title", "--limit", "200")
    )
    number_by_title = {issue["title"]: issue["number"] for issue in existing}

    numbers: dict[str, int] = {}
    for draft in drafts:
        if draft["title"] in number_by_title:
            numbers[draft["key"]] = number_by_title[draft["title"]]
            print(f"exists  #{numbers[draft['key']]} {draft['title']}")
            continue
        url = gh(
            "issue", "create", "--title", draft["title"], "--label", ",".join(draft["labels"]),
            "--body-file", "-", stdin=draft["body"],
        )
        numbers[draft["key"]] = int(url.rstrip("/").rsplit("/", 1)[1])
        print(f"created #{numbers[draft['key']]} {draft['title']}")

    for draft in drafts:
        if PLACEHOLDER.search(draft["body"]):
            body = PLACEHOLDER.sub(lambda m: f"#{numbers[m.group(1)]}", draft["body"])
            gh("issue", "edit", str(numbers[draft["key"]]), "--body-file", "-", stdin=body)
            print(f"linked  #{numbers[draft['key']]}")

    closed = {issue["number"] for issue in json.loads(
        gh("issue", "list", "--label", "ridgeline", "--state", "closed", "--json", "number", "--limit", "200")
    )}
    for draft in drafts:
        number = numbers[draft["key"]]
        if draft["state"] == "closed" and number not in closed:
            gh("issue", "close", str(number), "--reason", "completed")
            print(f"closed  #{number}")


if __name__ == "__main__":
    main()
