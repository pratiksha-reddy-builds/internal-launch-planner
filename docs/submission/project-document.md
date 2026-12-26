# Newsroom: the multi-agent launch desk for data teams

*The Gen Academy · Week 3: Build Your AI Agent · Code track (LangChain + LangGraph)*

GitHub: https://github.com/pratiksha-reddy-builds/internal-launch-planner

---

## 1. Project overview

### The problem

When a data team ships something new (a data source, an integration, a catalog tool, a new capability in the company's AI assistant), someone has to tell the rest of the company. That means reading tickets and design docs, working out which departments care, rewriting technical detail in plain English, writing the email, the chat post, the how-to guide and the FAQ, checking that nothing is wrong or against policy, and booking a walkthrough. It takes days, it usually falls to whoever built the thing, and the results are uneven: too technical for drivers, missing the access steps, or promising data some teams aren't allowed to see.

### What I built

Newsroom is a multi-agent system that does that work, organised like a real newsroom. A **Reporter** gathers the facts, a **Beat Analyst** turns them into plain English, a **Desk Editor** decides who needs to hear, three **Researchers** check docs, policy and use cases in parallel, an **Assignment Editor** plans the messages, **Writers** draft each piece in parallel, a **Fact-Checker** sends back anything wrong, a **Publisher** posts only what was approved, and an **Archivist** remembers each launch for next time. The data team lead is the **Editor-in-Chief** and approves at three gates: the audience, the plan, and publishing.

### One-liner (course framework)

> My agent helps a **data team lead** announce a **new data capability** to the whole company in a **web app**, replacing days of rewriting design docs into plain English, working out who cares and drafting every message by hand. It does the research, planning, writing and fact-checking on its own using **10 tools** (5 that read, 5 that write), hands off to the lead **to approve the audience, the plan and anything that gets published**, and I know it works because a complete launch kit is ready in **about 2.5 minutes for about $0.40**, with the Fact-Checker catching **10 of 10 planted mistakes**.

### Agent framework

| Field | Newsroom |
|---|---|
| Agent goal | Turn a released data capability into an approved, fact-checked announcement kit for the right audiences |
| Where people use it | A web app (launch desk, live trace, approval cards); runs start when a ticket is marked released |
| Steps, in order | 1. Reporter gathers facts (asks if a key fact is missing). 2. Beat Analyst writes the plain-English capability. 3. Desk Editor picks audiences and tier → **Gate 1**. 4. Docs, Policy and Use-Case Researchers in parallel. 5. Assignment Editor plans → **Gate 2**. 6. Writers draft in parallel. 7. Fact-Checker checks; failing drafts go back (max 2 rewrites). 8. **Gate 3**. 9. Publisher runs approved actions. 10. Archivist saves the launch |
| What it can do | **Read:** tickets (GitHub Issues), code history (GitHub commits), wiki (Markdown), wiki search (Pinecone), staff directory. **Write, after approval only:** email draft, chat posts, wiki pages, calendar invite, follow-up ticket and label |
| What it remembers | Within a run: a checkpointed state (SQLite) so a paused run survives a restart. Across runs: past launches, the lead's audience corrections, adoption results and top questions |
| What it never does | Publish anything without Gate 3; send email (drafts only); announce data to departments the policy excludes; include personal data; claim something no source supports |
| Human-in-the-loop | Three interrupt gates. At each, the lead can approve, edit (audiences, headline, message, draft text, which actions run) or send back with a note |
| When something breaks | Tools retry with back-off, then fall back or ask the lead; invalid model output is re-asked, then a backup model is used; if every model is down, the run ends as "failed" with the reason; failed publish actions are logged and the rest still publish |
| How I know it worked | Fact-Checker: 10/10 planted mistakes caught, 0.7/4 false alarms (average of 3 runs). Both demo launches picked the right audience and published 21/21 actions. 86 automated tests cover every failure path |

### Architecture

- **Frontend:** React + TypeScript + Vite + Tailwind
- **Backend:** FastAPI; runs execute in the background and stream each step to the app as server-sent events
- **Agents:** LangGraph `StateGraph` with interrupts for the three gates, `Send` for parallel researchers and writers, a bounded rewrite loop, and SQLite checkpointing
- **Models (OpenRouter):** Claude Sonnet 5.6 (planning and writing), Claude Haiku 5.5 (audience scoring and backup), Mistral 5 Flash (Fact-Checker, deliberately a different model family from the writers), `text-embedding-3-small` for retrieval
- **Retrieval:** Pinecone index over the company wiki, with keyword search as fallback
- **Placeholder model:** canned answers so the whole system runs offline and free, which is how the 86 tests run

Diagrams: `docs/images/run-flow.png` and `docs/images/system-architecture.png`.

---

## 2. Datasets used

All company data is **fictional and created for this project**; no real company's documents, people or systems are used.

| Data | What it is | Where |
|---|---|---|
| **Ridgeline Freight Co.** | A made-up regional freight company: about 370 staff, a truck fleet, a seven-person data team | `demo-company/` |
| Staff directory | 9 departments (with tech level, mailing list, chat channel, what they use) and 37 invented people; emails on the reserved `ridgeline.example` domain | `demo-company/directory/` |
| Company wiki | 10 Markdown pages: about page, 3 design docs, data access policy, AI safe-use policy, glossary (approved names, jargon to avoid per audience), style guide, 2 past announcements | `demo-company/wiki/` |
| Tickets | 7 GitHub Issues: 3 launch epics and 4 stories, labelled `ridgeline` | GitHub Issues #1–#7 |
| Archivist memory seed | Launch 1 (FuelPulse dashboard): date, audience, adoption results, most common question | `demo-company/memory/` |
| **FuelPulse** (real) | My Week 1 and Week 2 projects. "Ask FuelPulse" is the main demo launch; its tickets link to the real commits on GitHub | github.com/pratiksha-reddy-builds/FuelPulse-Barrel-to-Pump |
| Evaluation set | 10 drafts with one planted mistake each, 4 clean drafts, expected audiences for 2 launches | `backend/evals/cases.py` |

The demo data has deliberate traps so the agents visibly earn their place: the SharePoint design doc leaves out the go-live date and access steps (the Reporter must ask), its supplier rates are restricted (the Policy Researcher must narrow the audience), and the Ask FuelPulse data is weekly (so a "real-time" claim is a fact error).

---

## 3. Prompts used during vibe coding

I built Newsroom with **Claude Code** in one long conversation. These are the prompts that shaped it (lightly cleaned up), grouped by stage.

**Choosing the idea**

- "I did not win the Week 1 and Week 2 project. Here is the Week 3 deliverable. I want to put in some extra effort to build something cool."
- "I want to build something different for Week 3." → "How about a RAG-based prod support agent?" → "How about building a knowledge agent?" → "What are some of the other interesting agents we can build?"
- "How about we build a go-to-market planner agent?" → "How about a tech software feature release GTM planner?"
- The prompt that set the real direction: "This is not a product GTM plan. It's more like when the data engineering team integrates a new source or a new integration like SharePoint, or deploys a new cataloguing tool like DataHub, or adds a new capability to the company's AI assistant, and we want to announce it to the entire office. In that case we want our agent to do most of the work."

**Designing it**

- "Let's design the architecture diagram, and design what each agent does."
- "Can we come up with a name for this automation / workflow / multi-agent system?" → "Newsroom is good, and the agent names are good too. Can you update?"
- "How do we trigger this agent? Do we need a UI?" → "For the course submission, can we develop an app?"
- "For the sake of the demo, can Jira be GitHub Issues and Confluence be normal .md files? Let's skip the data catalog for now."
- "Should we create a new repo?" → "I thought we'd use this repo and FuelPulse, why do we need a third repo?"

**Working rules I set for the AI**

- "For every change, every step, every execution, check with me first. Always remember not to use any company resources for this."
- "Go ahead with step 6, yes, do a good UI."

**Pushing back and steering**

- "Why SQLite?" (it was for saving paused runs; I kept it after the explanation)
- "Do you really need all these keys? Aren't Pinecone and OpenRouter enough?" (they were; this removed three providers)
- "Why are we using SharePoint?" and "Why are we running Ask FuelPulse, can you remind me?" (keeping the demo choices deliberate)
- "Yes, let's cap it" (fixing the OpenRouter credit problem), "Yes, do both and try again" (reasoning settings and clean failure)

---

## 4. Iterations

### Idea

1. A FuelPulse analyst agent (rejected: I wanted something different from Weeks 1 and 2)
2. A RAG production-support agent, then a knowledge agent (too close to Week 2's RAG project)
3. A go-to-market planner, then a software release GTM planner (closer, but customer-facing)
4. **Internal launch communications for a data team**, the version I built, because it's a real job I see at work and it needs every agent skill the course asks for: tools, state, memory, human approval and failure handling

### Design

- Product GTM roles → newsroom roles (Reporter, Fact-Checker, Editor-in-Chief), which made the multi-agent design easy to explain
- Jira, Confluence and a data catalog → GitHub Issues, Markdown wiki, no catalog (simpler and real enough for a demo)
- A third repo for the fake company → kept in the main repo, labelled `ridgeline`
- Five model providers → OpenRouter and Pinecone only

### Build (10 steps, each approved before it ran)

1. Scaffold the backend and frontend
2. Create the fictional company: directory, wiki, tickets
3. Tools with a "break it" switch on each
4. The agent flow on a placeholder model (no keys, no cost)
5. API with live streaming and SQLite checkpoints
6. The web app
7. Real models through OpenRouter and Pinecone
8. Archivist memory seeded with the previous launch
9. Evaluation and tuning
10. Documentation and demo

### What went wrong and how it was fixed

| Problem | Cause | Fix |
|---|---|---|
| Live trace showed every event twice | React's development mode mounted the page twice and opened two streams | One stream at a time, cancelled on unmount |
| Trace stopped at Gate 1 after a reload | The server stopped replaying at the first *past* pause | Stop only once caught up |
| "Not found" right after starting a run | The run hadn't saved its first step yet | Report it as "starting" |
| Every call failed with a certificate error | My laptop's network inspects HTTPS with its own certificate | Use the operating system's certificate store (`truststore`) |
| OpenRouter: "insufficient credits" with $8.65 left | OpenRouter reserves the cost of the longest possible answer; seven parallel writers reserved more than the balance | Cap each answer at 4,000 tokens |
| Plans cut off mid-answer | Claude Sonnet 5.6 always reasons, and the reasoning used up the cap | Reasoning effort "low" |
| "Reasoning is mandatory" errors | Sonnet and Mistral both reject turning reasoning off | Per-role setting: low for Sonnet and Mistral, default for Haiku |
| One wrong field failed a whole draft | Writers had to repeat the piece type exactly | Writers fill only the content; code adds the rest |
| No all-staff email in the plan | The model left out the most important piece | Tier 1–2 plans always include the email (enforced in code) |
| A run crashed when the AI service failed | Model failures weren't handled like tool failures | Backup model for every agent; the run ends cleanly as "failed" |
| Fact-Checker flagged correct sentences | See below | Evaluation-driven fixes |

### Tuning the Fact-Checker with an evaluation

| Version | Planted mistakes caught | False alarms on clean drafts |
|---|---|---|
| Rules only | 3 / 10 | 0 / 4 |
| Rules + model, first prompt | 10 / 10 | 4 / 4 |
| Tightened prompt + quote guard (Mistral, Haiku, GPT-6.1 Terra) | 10, 10, 9.7 / 10 | 4 / 4 for all three |
| **Final** | **10 / 10** | **0.7 / 4** |

All three models raised the same false alarms, so the problem was my inputs, not the model. The fixes: give the Fact-Checker the Beat Analyst's plain-English summary (so correct paraphrases count as supported), approve "EIA" in the glossary, and say which pieces need the full safe-use caveats. One "clean" test email turned out to be missing two required caveats, so the Fact-Checker was right and the test was wrong. The evaluation also found a rule bug that blocked helpdesk briefs.

---

## 5. Learnings and observations

1. **Control flow is code, judgement is the model.** The Managing Editor is plain routing, so it can never skip a gate. Models do the judgement calls; code enforces the rules that must never break (email always in the plan, writes only after Gate 3, contact details from the directory).
2. **Build on a placeholder model first.** Every agent, gate and failure path ran end to end before spending a cent, and 86 tests still run offline in under five seconds.
3. **Real models fail in ways mocks don't.** Certificates, expired keys, credit reservation, mandatory reasoning, truncated answers: none showed up until the first live run. Budget a day for this.
4. **Read the error, not the headline.** "Insufficient credits" with credit left was really OpenRouter reserving the maximum possible cost of seven parallel calls.
5. **Measure before switching models.** All three candidate Fact-Checkers made the same mistakes, which meant the inputs were the problem. A cheaper model with better inputs beat a pricier model with worse ones.
6. **Evaluate the evaluation.** One of my "clean" test drafts wasn't clean. Check the answer key before blaming the model.
7. **Make failure visible.** Every tool has a "break it" switch and every failure appears in the live trace in plain words, which makes the demo honest and the system easier to trust.
8. **Human approval needs real choices.** Gates that let you edit audiences, headlines, draft text and individual actions are far more useful than a single "continue?" button.
9. **Working with an AI coding agent:** asking it to check with me before every change was slower but kept me in control of a large build, and pushing back ("why SQLite?", "do you need all these keys?") made the design simpler.

### What I'd do next

- A Slack or Teams approval button so the lead can approve from chat
- The T+14 adoption check: read page views and questions, then draft a follow-up
- A style rule for shorter sentences in chat posts (one scored below the plain-English target)
- Real connectors for Jira, Confluence and a mail system, replacing the fictional ones behind the same interfaces
