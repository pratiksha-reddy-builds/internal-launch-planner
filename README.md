# Newsroom

**The multi-agent launch desk for data teams.**

When a data team ships something new (a data source, an integration, a platform tool, an AI assistant), someone has to tell the rest of the company: work out who cares, rewrite the design doc in plain English, write the email, the chat post, the how-to guide and the FAQ, check it all, and book the walkthrough. Newsroom does that work with a team of AI agents, and stops for a person at the three points that matter.

Built for The Gen Academy, Week 3: *Build Your AI Agent* (code track, LangChain + LangGraph).

![Gate 3: every draft checked by the Fact-Checker, with what it caught in earlier drafts, before anything is published](docs/images/ui-gate-3.png)

> **Status:** complete. 86 automated tests, evaluated on real models ([results](docs/evals/results.md)).
> Design page: [`docs/architecture.html`](docs/architecture.html) · Course write-up: [`docs/submission/project-document.md`](docs/submission/project-document.md) · Demo script: [`docs/submission/demo-script.md`](docs/submission/demo-script.md)

## Contents

- [One-liner](#one-liner)
- [The newsroom](#the-newsroom)
- [Screens](#screens)
- [How a run flows](#how-a-run-flows)
- [System architecture](#system-architecture)
- [What each agent does](#what-each-agent-does)
- [Human approval gates](#human-approval-gates)
- [State and memory](#state-and-memory)
- [When something breaks](#when-something-breaks)
- [How we know it works](#how-we-know-it-works)
- [The demo company](#the-demo-company)
- [Run it](#run-it)
- [Project layout](#project-layout)
- [Design vs. build](#design-vs-build)

## One-liner

Newsroom helps a **data team lead** announce a **new data capability** to the company from a **web app**, replacing days of rewriting design docs into plain English, working out who cares, and drafting emails, posts and guides by hand. It reads the ticket, the design doc, the code history and the wiki, works out who is affected, and drafts and fact-checks every message on its own. It hands off to the lead **to approve the audience, the plan, and anything that gets published**. On real models a full launch kit takes **about 2.5 minutes** and costs **about $0.40**.

## The newsroom

Newsroom works like a real newsroom. A team of agents reports, researches, writes and fact-checks the story; the data team lead is the editor-in-chief and signs off at three gates.

| Newsroom role | Agent's job |
|---|---|
| Managing Editor | Orchestrator: routes the run, retries failed tools, never skips a gate |
| Reporter | Launch Intake: facts from the ticket, its stories, the code history and the design doc; asks when a fact is missing |
| Beat Analyst | Capability Analyst: what people can do now, in plain English |
| Desk Editor | Audience + Tier: who needs to hear and how loudly (**Gate 1**) |
| Researchers | Docs (Pinecone search), Policy and Use-Case researchers, in parallel |
| Assignment Editor | Comms Planner: message, pieces, channels and dates (**Gate 2**) |
| Writers | One writer per piece, in parallel |
| Fact-Checker | Critic: facts, jargon and policy; sends drafts back, at most twice |
| **Editor-in-Chief** | **You, at the three gates** |
| Publisher | Launch Ops: the only agent that writes anything, after **Gate 3** |
| Archivist | Memory: recalls past launches, saves this one |

Code identifiers stay descriptive (`intake_agent`, `critic_agent`) so the code reads on its own.

## Screens

| | |
|---|---|
| ![Launch desk](docs/images/ui-launches.png) **Launch desk:** every run and what it's waiting for | ![Gate 1](docs/images/ui-gate-1.png) **Gate 1:** live trace, audience picker, what the Archivist recalled |
| ![Gate 2](docs/images/ui-gate-2.png) **Gate 2:** message, pieces, timeline, policy caveats | ![Launch kit](docs/images/ui-launch-kit.png) **Launch kit:** every piece, and what the Publisher did |
| ![Company workspace](docs/images/ui-company.png) **Company:** the fictional company's tickets, Teams, email, wiki, calendar | ![Demo controls](docs/images/ui-controls.png) **Demo controls:** break any tool and watch the recovery |

## How a run flows

![Newsroom run flow: nine agents, three human approval gates, parallel research and writing, and a Fact-Checker rewrite loop](docs/images/run-flow.png)

A run starts when a ticket is marked **released** (a watcher picks it up) or from the launch desk. Each gate is a LangGraph interrupt: the run stops, the editor-in-chief approves, edits or sends it back with a note, and the run resumes from its saved state. Research and writing fan out in parallel with LangGraph `Send`. The Fact-Checker sends failing drafts back to the writers with notes, at most twice; anything still failing reaches Gate 3 flagged.

<details>
<summary>Editable Mermaid version</summary>

```mermaid
flowchart LR
    classDef agent fill:#e4f2f3,stroke:#0f6e78,color:#1d2a33
    classDef gate fill:#fdf1dc,stroke:#b26a00,color:#1d2a33
    classDef write fill:#fbe9e4,stroke:#b8452f,color:#1d2a33
    classDef human fill:#fdf1dc,stroke:#b26a00,stroke-dasharray:4 3,color:#1d2a33

    intake[Reporter<br/>launch intake]:::agent
    ask([Ask the data team]):::human
    analyst[Beat Analyst<br/>tech → plain English]:::agent
    audience[Desk Editor<br/>audience + tier]:::agent
    g1{Gate 1<br/>audience}:::gate
    docs[Docs Researcher<br/>Pinecone]:::agent
    policy[Policy Researcher]:::agent
    usecase[Use-Case Researcher]:::agent
    planner[Assignment Editor<br/>message · pieces · dates]:::agent
    g2{Gate 2<br/>plan}:::gate
    w[Writers<br/>one per piece]:::agent
    critic[Fact-Checker<br/>facts · jargon · policy]:::agent
    g3{Gate 3<br/>publish}:::gate
    ops[Publisher<br/>email draft · posts · invite]:::write
    memory[Archivist<br/>memory]:::agent

    intake -- facts --> analyst
    intake -. key fact missing .-> ask
    analyst -- capability --> audience --> g1
    g1 -- approved --> docs & policy & usecase
    docs & policy & usecase -- evidence --> planner --> g2
    g2 -- approved --> w --> critic
    critic -. rewrite with notes, max 2× .-> w
    critic -- checked or flagged --> g3
    g3 -- approved --> ops --> memory
```

</details>

## System architecture

![System architecture: React app, FastAPI, LangGraph graph with SQLite checkpoints and Archivist memory, read tools, approval-gated write tools, and OpenRouter models](docs/images/system-architecture.png)

- **Web app** (React, TypeScript, Vite, Tailwind): launch desk, run view with a live trace and decision cards, launch kit, company workspace, demo controls.
- **API** (FastAPI): runs execute in the background; each step streams to the app as server-sent events; gate decisions resume a paused run. Run state is checkpointed in SQLite, so a paused run survives a restart.
- **Agent graph** (LangGraph): nine agents, three interrupt gates, parallel fan-out, a bounded rewrite loop. The Managing Editor is plain routing code, so it can never skip a gate.
- **Models** (all through OpenRouter): Claude Sonnet 5.6 writes and plans; Claude Haiku 5.5 scores audiences and is the backup when the main model fails; Mistral 5 Flash is the Fact-Checker, a different model family from the writers so it doesn't simply agree with them. A free placeholder model with canned answers runs everything offline.
- **Retrieval:** wiki sections embedded with `text-embedding-3-small` (via OpenRouter) in a Pinecone index; keyword search is the fallback.
- **Tools:** every company system is a connector with a "break it" switch for demos. Reads: GitHub Issues (tickets), GitHub commits (FuelPulse), the Markdown wiki, the staff directory. Writes, only after Gate 3: email drafts, Teams posts, wiki pages and calendar invites (a local outbox the app shows as the company's systems), and a follow-up GitHub issue plus the `announced` label.

## What each agent does

Every agent returns structured output (a Pydantic schema), never free text, so the next agent and the Fact-Checker can check it.

| Agent | Reads | Produces | When something's wrong |
|---|---|---|---|
| **Reporter** | Ticket, linked stories, FuelPulse commits, design doc | Fact sheet with sources | Missing go-live date or access route: asks the data team. GitHub down: retries 3 times, then asks for the ticket text |
| **Beat Analyst** | Fact sheet | Plain-English capability, limits, technical facts kept alongside | Backup model if the main one fails |
| **Desk Editor** | Capability, "who uses this", directory, past launches | Tier and audiences; contact details always from the directory | Directory down: works from the model's proposal |
| **Docs Researcher** | Pinecone search, style guide, glossary | Related pages, approved names, the house style for writers | Pinecone down: keyword search |
| **Policy Researcher** | Data access and AI safe-use policies | Allowed audiences, required caveats, access route; removes departments the policy excludes | Policy unreadable: narrows to the data team, "policy not confirmed" |
| **Use-Case Researcher** | Capability, audiences | A concrete example per department | |
| **Assignment Editor** | Everything above, past launches | Headline, core message, per-audience lines, pieces, timeline | Tier 1–2 plans always include the all-staff email |
| **Writers** | Plan, fact sheet, policy, house style, Fact-Checker notes | One draft per piece | Backup model |
| **Fact-Checker** | Draft, fact sheet, capability, policy, glossary | Problems with an exact quote; pass or fail | Rules from the glossary, data schedule and policy; then the model; findings with quotes not in the draft are dropped |
| **Publisher** | Approved actions | Email draft, posts, wiki pages, invite, follow-up issue, label | A failed write is logged, never retried blindly; the rest still publish |
| **Archivist** | Memory file (seeded with launch 1) | Notes for the Desk Editor, Assignment Editor and Writers; saves this launch | |

## Human approval gates

| Gate | You see | You can |
|---|---|---|
| **1 · Audience** | What people can now do, the tier, each department with its tech level and reason | Change the tier, untick or add departments, approve, or send back with a note |
| **2 · Plan** | Headline, core message, a line per audience, pieces, timeline, policy caveats and removals | Edit the headline and message, approve, or send back |
| **3 · Publish** | Every draft with the Fact-Checker's verdict and what it caught earlier; every action before it runs | Edit any draft, untick actions, publish, or send everything back to the writers |

Email is only ever saved as a draft; Newsroom has no way to send it.

## State and memory

- **Run state** (`LaunchState`): fact sheet, capability, audience plan, research, plan, drafts, Fact-Checker reports and history, approvals, planned actions, action log, errors. Fields filled by parallel agents use merge reducers. Checkpointed after every step in SQLite.
- **Long-term memory** (Archivist): one JSON file of past launches with audiences, the editor-in-chief's corrections, adoption results and the most common question. It starts from `demo-company/memory/seed-launches.json`, so the first run already knows that FuelPulse launched on 18 November, that 212 people used it, and that everyone asked "can it show today's price?".

## When something breaks

| Failure | What happens | Shown with |
|---|---|---|
| GitHub (tickets) down | Retries 3 times with back-off, then asks you to paste the ticket | Demo controls |
| Wiki or policies unavailable | Audience narrowed to the data team, marked "policy not confirmed" | Demo controls |
| Pinecone down | Docs Researcher falls back to keyword search | Demo controls |
| A key fact missing | Reporter asks the data team one specific question and waits | SharePoint launch |
| Model returns invalid output | Re-asks once, then the backup model | Tests |
| Every model down | Run ends as **failed** with the reason, nothing published | Tests, run view |
| Draft still wrong after 2 rewrites | Reaches Gate 3 flagged | Tests |
| A publish action fails | Logged; the other actions still publish | Demo controls |

## How we know it works

Full report: [`docs/evals/results.md`](docs/evals/results.md), produced by `backend/evals/run_evals.py` (cases in `backend/evals/cases.py`).

| What | Result |
|---|---|
| Fact-Checker on 10 drafts with planted mistakes | **10 / 10 caught** in each of 3 runs (rules alone: 3 / 10) |
| False alarms on 4 clean drafts | **0.7 / 4** on average (original prompt: 4 / 4) |
| Audience chosen correctly | 2 / 2 launches |
| Actions published after Gate 3 | 21 / 21 |
| Time and cost per launch, real models | about 2.5 minutes and $0.40 |
| Automated tests (no network, no keys) | 86 passing, including every failure path |

Evaluating three Fact-Checker models (Mistral 5 Flash, Claude Haiku 5.5, GPT-6.1 Terra) showed all three raising the same false alarms, which pointed at the inputs, not the model. Giving the Fact-Checker the plain-English summary, approving "EIA" in the glossary, and saying which pieces need the full safe-use caveats fixed it.

## The demo company

Everything in `demo-company/` is fictional: **Ridgeline Freight Co.**, a regional freight company with about 370 staff and a seven-person data team. Emails use the reserved `ridgeline.example` domain.

- **Tickets:** GitHub Issues in this repo, labelled [`ridgeline`](../../issues?q=label%3Aridgeline) (drafts in `demo-company/issues/`, created by `scripts/seed_demo_issues.py`)
- **Wiki:** Markdown design docs, data access and AI safe-use policies, glossary, style guide, past announcements
- **Directory:** nine departments with tech levels, mailing lists and channels; 37 invented people
- **Launches:** #1 FuelPulse dashboard (announced last month, in memory) · **#2 Ask FuelPulse** (the main demo) · #3 SharePoint file integration (missing facts and restricted data, for the failure demo)

FuelPulse is real: it's my Week 1 and Week 2 project. The Ask FuelPulse tickets link to its actual commits, which the Reporter reads (from the ticket links offline, or from GitHub with `NEWSROOM_OFFLINE=false`).

## Run it

Needs Python 3.11+ and Node 20+.

```bash
# Backend
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest                                 # 86 tests, no keys needed
.venv/bin/uvicorn main:app --port 8000

# Frontend (second terminal): http://localhost:5173
cd frontend
npm install
npm run dev
```

**Without keys** it runs on the placeholder model and a simulated GitHub: free and offline.

**With real models**, copy `.env.example` to `backend/.env` and set:

```bash
NEWSROOM_MODELS=openrouter
OPENROUTER_API_KEY=...
PINECONE_API_KEY=...
```

Then index the wiki once: `.venv/bin/python scripts/index_wiki.py`.

Other tools:

- Terminal run with each gate in the console: `.venv/bin/python scripts/run_launch.py --issue 2` (add `--auto` or `--break github`)
- Evaluation: `.venv/bin/python -m evals.run_evals` (free) or `--live` (about $1)

## Project layout

```text
backend/
  main.py                 API entry point
  connectors/             tools: GitHub, wiki, Pinecone search, directory, outbox; failure switches
  newsroom/
    agents/               the nine agents
    graph.py              LangGraph flow and the Managing Editor's routing
    llm.py                OpenRouter and placeholder models
    api.py, service.py    runs API, live trace, release watcher
    runner.py             start / pause / resume, SQLite checkpoints
  evals/                  evaluation cases and runner
  scripts/                run_launch.py, index_wiki.py
  tests/                  86 tests
frontend/src/             React app
demo-company/             the fictional company
docs/                     design page, diagrams, screenshots, evaluation, submission
```

## Design vs. build

The [design page](docs/architecture.html) was written first. For the course build:

| Design | Built |
|---|---|
| Jira tickets | GitHub Issues labelled `ridgeline` |
| Confluence wiki | Markdown files in `demo-company/wiki/` |
| Data catalog lineage for audiences | Skipped; the Desk Editor uses the directory and each design doc's "Who uses this" |
| Nebius for classification | All models through OpenRouter (Nebius was optional in the course) |
| Teams, email, calendar | A local outbox the app shows as the company's systems; email is draft-only |
| LangSmith tracing | The app's live trace and the evaluation runner |
| T+14 adoption follow-up drafts | The Publisher files a follow-up ticket; drafting the follow-up is future work |
