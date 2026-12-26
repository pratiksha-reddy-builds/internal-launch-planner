# Newsroom

**The multi-agent launch desk for data teams.**

A multi-agent system for a data and analytics team. When the team ships something new (a data source, an integration, a data catalog, a new AI assistant capability), the agent turns the technical work into a reviewed announcement plan and a complete set of messages for the whole office.

Built for The Gen Academy, Week 3: *Build Your AI Agent* (code track, LangChain + LangGraph).

> **Status:** design complete (draft v0.3). Build in progress.
> The full design page is in [`docs/architecture.html`](docs/architecture.html) (open it in a browser), with a screenshot at [`docs/images/design-page.png`](docs/images/design-page.png).

## Contents

- [One-liner](#one-liner)
- [The newsroom](#the-newsroom)
- [What it announces](#what-it-announces)
- [How a run flows](#how-a-run-flows)
- [System architecture](#system-architecture)
- [What each agent does](#what-each-agent-does)
- [State and memory](#state-and-memory)
- [Human approval gates](#human-approval-gates)
- [When something breaks](#when-something-breaks)
- [Never does](#never-does)
- [How we know it works](#how-we-know-it-works)
- [Course build: data and boundaries](#course-build-data-and-boundaries)
- [Open decisions](#open-decisions)
- [Run locally](#run-locally)

## One-liner

Newsroom helps a **data team lead** announce a **new data capability** to the whole company from a **web app**, replacing days of rewriting design docs into plain English, working out who cares, and drafting emails, posts and how-to guides by hand. It reads the tickets, design docs and catalog entries, works out who is affected, and drafts every message on its own using **7 tools**. It hands off to the lead **to approve the audience, the plan, and anything that gets published**, and I'll know it works when a launch kit is ready in **under 15 minutes**, usable with light edits **8 times out of 10**.

## The newsroom

Newsroom works like a real newsroom. Every time the data team ships something, a team of agents reports, researches, writes and fact-checks the story. The data team lead is the editor-in-chief and signs off at three points before anything is published.

| Newsroom role | Agent's job |
|---|---|
| Managing Editor | Orchestrator: runs the desk, assigns the next step, handles failures |
| Reporter | Launch Intake: gathers the facts from tickets, docs, pull requests and the catalog |
| Beat Analyst | Capability Analyst: works out what the story is, in plain English |
| Desk Editor | Audience + Tier: decides who the story is for and how big it runs |
| Researchers | Docs, Policy and Use-Case researchers, working in parallel |
| Assignment Editor | Comms Planner: the message, channels and dates |
| Writers | Content Writers: email, chat post, intranet story, how-to, FAQ, helpdesk brief |
| Fact-Checker | Critic: checks facts, jargon and policy, and sends drafts back |
| **Editor-in-Chief** | **You, the data team lead, at the three approval gates** |
| Publisher | Launch Ops: the only agent that posts, books or files anything |
| Archivist | Adoption + Memory: remembers every story and drafts follow-ups |

In the code, each agent keeps its descriptive name (for example `intake_agent`, `critic_agent`) so the code reads clearly on its own.

## What it announces

| Kind of launch | Example | Who usually needs to hear |
|---|---|---|
| New data source | A market pricing feed now lands in the warehouse daily | Pricing and trading analysts, report builders |
| New integration | SharePoint files now load into the warehouse automatically | Finance and operations teams who upload files today |
| New platform tool | A data catalog (e.g. DataHub) where anyone can search for data | Everyone who uses reports, plus data owners |
| New AI capability | The company AI assistant can now answer questions from approved data | The whole office, with extra guidance on safe use |

## How a run flows

The Managing Editor moves one launch through nine agents. The run pauses at three gates where the editor-in-chief (the data team lead) decides. Research and writing fan out in parallel. The Fact-Checker sends drafts back when they are wrong or too technical, and nothing is posted or sent until Gate 3 is approved.

![Newsroom run flow: nine agents, three human approval gates, parallel research and writing, and a Fact-Checker rewrite loop](docs/images/run-flow.png)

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
    docs[Docs Researcher RAG]:::agent
    policy[Policy Researcher]:::agent
    usecase[Use-Case Researcher]:::agent
    planner[Assignment Editor<br/>message · channels · dates]:::agent
    g2{Gate 2<br/>plan}:::gate
    w1[All-staff email · Teams post]:::agent
    w2[Intranet news · exec summary]:::agent
    w3[How-to guide · FAQ · helpdesk]:::agent
    critic[Fact-Checker<br/>facts · jargon · policy]:::agent
    g3{Gate 3<br/>publish}:::gate
    ops[Publisher<br/>post · email draft · invite]:::write
    memory[Archivist<br/>memory · follow-up]:::agent

    intake -- facts --> analyst
    intake -. key fact missing .-> ask
    analyst -- capability --> audience --> g1
    g1 -- approved --> docs & policy & usecase
    docs & policy & usecase -- evidence --> planner --> g2
    g2 -- approved --> w1 & w2 & w3
    w1 & w2 & w3 --> critic
    critic -. rewrite with notes, max 2× .-> w1 & w2 & w3
    critic -- checked or flagged --> g3
    g3 -- approved --> ops -- sent --> memory
```

</details>

Each gate is a LangGraph interrupt: the run stops, the editor-in-chief approves, edits or rejects, and the run resumes from the saved state. Rejecting sends the run back to the agent before the gate with the lead's note. The **Managing Editor** (orchestrator) owns the run state, picks the next step, retries failed tools and routes to a human. The **shared run state** is checkpointed after every step, so a paused run resumes exactly where it stopped. Memory is read again at the start of the next launch.

## System architecture

Four layers. The web app only talks to the API. The agent graph is the only thing that calls tools and models, and write tools can only be reached after Gate 3. For the course build, every company system is a mock connector over a fictional company's files, with the same interface a real connector would have.

![System architecture: React web app, FastAPI, LangGraph agent graph with checkpointer and long-term store, read tools, approval-gated write tools, and models](docs/images/system-architecture.png)

<details>
<summary>Editable Mermaid version</summary>

```mermaid
flowchart TB
    classDef core fill:#e4f2f3,stroke:#0f6e78,color:#1d2a33
    classDef write fill:#fbe9e4,stroke:#b8452f,color:#1d2a33
    classDef plain fill:#ffffff,stroke:#1d2a33,color:#1d2a33

    ui["<b>Newsroom · React web app</b><br/>Describe the launch · Live agent trace · Approval cards · Launch kit viewer"]:::plain
    api["<b>FastAPI</b><br/>POST /runs · GET /runs/{id}/stream · POST /runs/{id}/resume"]:::plain
    graph["<b>LangGraph agent graph</b><br/>Managing Editor + 9 agents · 3 interrupt gates · parallel fan-out"]:::core
    ckpt["<b>Checkpointer (SQLite)</b><br/>run state per thread, for pause + resume"]:::plain
    store["<b>Long-term store</b><br/>past launches, lead's edits, glossary, voice"]:::plain
    read["<b>Read tools</b><br/>Tickets: the launch epic<br/>Wiki: design docs, policies<br/>GitHub: pull requests<br/>Data catalog: owners, lineage<br/>Directory: departments, roles"]:::core
    write["<b>Write tools (need approval)</b><br/>Wiki: publish how-to + FAQ page<br/>Teams / Slack: schedule the post<br/>Email: create all-staff draft<br/>Calendar: training + office hours<br/>Tickets: follow-up tasks"]:::write
    models["<b>Models + tracing</b><br/>Nebius Token Factory: classify, score audiences<br/>Main LLM: plan, research synthesis, writing<br/>Fact-Checker: a different model from the writers<br/>Embeddings + Pinecone: internal docs search<br/>LangSmith: traces for every run + evals"]:::plain

    ui -- "start run" --> api
    api -- "streams each step (SSE)" --> ui
    ui -- "approve / edit / reject" --> api
    api -- "invoke / resume a run" --> graph
    graph -- saves --> ckpt
    graph <-- recalls --> store
    graph -- "any time" --> read
    graph -- "only after Gate 3" --> write
    graph -- prompts --> models
```

</details>

Read tools cover the five places launch facts live today. The catalog's lineage is what lets the agent work out which departments use the data that changed. The Fact-Checker deliberately runs on a different model from the writers so it does not simply agree with its own wording. High-volume classification goes to Nebius, which also covers the course's Nebius requirement.

## What each agent does

Every agent returns structured output (a typed schema), never free text, so the next agent and the Fact-Checker can check it.

### Managing Editor (orchestrator)

Owns the run. Decides the next step from the state, sends parallel work out and collects it, counts retries, and turns repeated failures into a question for the lead instead of a crash.

- **Reads:** the whole run state, error log, retry counts
- **Writes:** status, next step, error notes shown in the live trace
- **Rule:** never skips a gate; never calls a write tool itself

### 1 · Reporter (Launch Intake · read)

Starts from a short form ("what launched, which ticket") and gathers the facts from wherever they live.

- **Tools:** ticket epic and stories, wiki design doc, pull requests, catalog entry for new datasets
- **Output:** fact sheet: what it is, go-live date, owner, how to get access, refresh schedule, known limits
- **Failure:** a key fact is missing (e.g. no access process written down): asks the data team one specific question instead of guessing

### 2 · Beat Analyst (Capability Analyst · read)

Translates the technical change into what people can now do. "Pricing feed loads to the warehouse daily" becomes "pricing analysts can compare daily market prices in their dashboards without asking for a file."

- **Output:** plain-English capability, before vs after, prerequisites (access, licence, training), limits
- **Rule:** keeps the technical facts attached so the Fact-Checker can check the plain version against them

### 3 · Desk Editor (Audience + Tier · Gate 1)

Works out who is affected and how loudly to announce. Uses catalog lineage (which reports and teams use this data) and the directory (which departments those people sit in).

- **Tiers:** 1 = whole company · 2 = specific departments · 3 = technical teams only
- **Memory:** reads past corrections ("finance always wants a separate note")
- **Gate 1:** lead approves the audiences and tier before any writing starts

### 4a · Docs Researcher (Internal Docs · read)

Retrieval (RAG) over the team's wiki, past announcements and glossary. Finds existing guides to link, the names people already use, and how similar launches were explained before.

- **Tools:** Pinecone search over chunked internal docs
- **Failure:** no match: notes that a how-to guide must be written from scratch

### 4b · Policy Researcher (Policy + Access · read)

Checks the launch against data and AI policies: who is allowed to see this data, whether it contains personal or restricted data, and what the safe-use rules are for an AI capability.

- **Output:** allowed audiences, required caveats, the correct access-request route
- **Why:** stops an all-staff email from promising data that only some roles can see

### 4c · Use-Case Researcher (use cases · read)

Writes two or three concrete "here's what you can do now" examples per audience, grounded in the reports and questions those teams already have.

- **Output:** use cases per department, each tied to a real report or question

### 5 · Assignment Editor (Comms Planner · Gate 2)

Builds the plan: one core message, three supporting points, a "what's in it for you" line per audience, the channels for each tier, and the dates.

- **Timeline:** T−5 preview to department heads · T−2 helpdesk briefed · T0 announce · T+3 training · T+14 adoption check
- **Gate 2:** lead approves or edits the message, channels and dates before any content is written

### 6 · Writers (Content Writers · draft only)

One writer per piece, run in parallel. Which pieces get written depends on the tier. Every claim cites the fact sheet line it came from.

- **Pieces:** all-staff email, Teams or Slack post, intranet news story, one-paragraph exec summary, how-to guide, FAQ, helpdesk brief, training invite

### 7 · Fact-Checker (Critic · read)

Checks each piece three ways: facts match the source docs, the language suits the audience, and nothing breaks policy. Also checks names, dates and links match across pieces.

- **Examples:** "All-staff email says *schema* and *dbt model*" → too technical. "Says everyone can access it, but the policy check limits it to two departments" → wrong.
- **Loop:** max 2 rewrites, then reaches Gate 3 with the problem highlighted

### 8 · Publisher (Launch Ops · write)

The only agent that changes anything, and only for items the lead approved at Gate 3. Shows a dry-run preview first.

- **Actions:** publish the wiki how-to page, schedule the Teams post, create the all-staff email as a draft, book training and office hours, open follow-up tickets
- **Safety:** email is created as a draft for a human to send; idempotency keys so a retry never posts twice

### 9 · Archivist (Adoption + Memory · store)

Saves the launch, the lead's edits and the final messages. At T+14 it reads adoption signals (page views, access requests, repeated questions) and drafts a follow-up or FAQ update for approval.

- **Enables:** consistent voice, better audience guesses, and "third catalog update this quarter, so bundle it into a monthly digest"

## State and memory

### Run state (short-term)

One state object per launch, checkpointed after every step. Lists filled by parallel agents use merge reducers so results don't overwrite each other.

```text
LaunchState
  run_id, launch_type, go_live_date
  sources        list[SourceDoc]
  fact_sheet     FactSheet
  capability     Capability
  audiences      list[Audience]    # + tier, reason
  research       Research          # docs, policy, use cases
  plan           CommsPlan
  pieces         dict[piece_id, Draft]
  critic_reports dict[piece_id, Report]
  approvals      list[Approval]    # gate, decision, note
  actions_log    list[Action]
  errors         list[ErrorNote]
  retries        dict[step, int]
  status
```

### Long-term memory (across launches)

Kept in the LangGraph store and read at the start of each run.

- **Launch history:** what was announced, to whom, and when
- **Lead's corrections:** audience and tier changes at Gate 1, used as examples next time
- **Voice and style:** edits made at Gate 3, summarised into style notes
- **Glossary:** approved names for tools and datasets, and banned jargon per audience
- **Adoption results:** which channels actually drove usage

## Human approval gates

| Gate | When | Lead sees | Lead can |
|---|---|---|---|
| Gate 1 · Audience | Before research and writing | Capability summary, audiences, tier, reasons | Approve, add or remove departments, change tier |
| Gate 2 · Plan | Before writing | Core message, audience lines, channels, dates | Approve, edit any field, send back with a note |
| Gate 3 · Publish | Before anything is posted | Each piece with Fact-Checker results, plus a dry run of every action | Approve per item, edit text, reject an action |

## When something breaks

| Failure | What the agent does |
|---|---|
| A source system times out | Retries 3× with back-off, then continues with the other sources and asks the lead for the missing piece |
| Key fact missing | Asks the data team one specific question (go-live date, access route) and waits |
| Sources disagree | Shows both values to the lead instead of picking one |
| Policy check fails or is unavailable | Narrows the audience to the data team and marks the plan "policy not confirmed" |
| Model returns invalid output | Re-asks once with the validation error, then falls back to another model |
| Fact-Checker still fails after 2 rewrites | Sends the piece to Gate 3 with the problem highlighted |
| A publish action fails | Nothing is retried blindly; the lead sees the error and the action stays unticked |

## Never does

- Post, publish, send or book anything without Gate 3 approval
- Send email itself (it creates drafts only)
- Announce data to people the policy check excludes
- Include personal data, credentials or connection details in any message
- Claim something no source document supports

## How we know it works

**Results so far** (full report: [`docs/evals/results.md`](docs/evals/results.md), run with `backend/evals/run_evals.py`):

| What | Result |
|---|---|
| Fact-Checker on 10 drafts with planted mistakes | **10 / 10 caught** in each of 3 runs (rules alone: 3 / 10) |
| False alarms on 4 clean drafts | **0.7 / 4** on average (original prompt: 4 / 4) |
| Audience chosen correctly | 2 / 2 launches |
| Actions published after Gate 3 | 21 / 21 |
| Time and cost per launch, real models | about 2.5 minutes and $0.40 |
| Automated tests (no network) | 86 passing, including every failure path |

**Targets:**

- **Main measure:** launch kit usable with light edits on 8 of 10 launches, in under 15 minutes
- **Plain-language score:** all-staff pieces pass a reading-level and jargon check
- **Fact-Checker catch rate:** plant wrong facts, jargon and policy breaks in drafts and check the Fact-Checker catches them
- **Recovery:** scripted failures for each tool either finish the run or hand off cleanly

## Course build: data and boundaries

- **Fictional company.** A made-up mid-size company with invented tickets, design docs, policies, catalog entries and a staff directory. No real company documents or systems.
- **Three demo launches:** a new market pricing data source, a file-sharing integration, and a new AI assistant capability.
- **Mock connectors** with the same interface as real ones, so a real ticketing, wiki or chat connector could replace each later.

## Open decisions

- **Main LLM provider**, and whether the Fact-Checker uses Nebius or a second provider
- **Chat channel in the demo:** Teams-style or Slack-style post format
- **Stretch goal:** after launch, a Q&A helper that answers staff questions from the launch kit

## Run locally

Needs Python 3.11+ and Node 20+. Steps 1–6 of the build run without any API keys.

```bash
# Backend: http://127.0.0.1:8000/api/health
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest
.venv/bin/uvicorn main:app --port 8000

# Frontend: http://localhost:5173 (second terminal)
cd frontend
npm install
npm run dev
```

From step 7, copy `.env.example` to `backend/.env` and fill in your own keys. `backend/.env` is gitignored.
