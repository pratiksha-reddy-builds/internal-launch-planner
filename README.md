# Internal Launch Planner

A multi-agent system for a data and analytics team. When the team ships something new (a data source, an integration, a data catalog, a new AI assistant capability), the agent turns the tickets, design docs and catalog entries into a reviewed announcement plan and a complete set of messages for the whole office.

Built for The Gen Academy, Week 3: *Build Your AI Agent* (code track, LangChain + LangGraph).

## One-liner

My agent helps a **data team lead** announce a **new data capability** to the whole company from a **web app**, replacing days of rewriting design docs into plain English, working out who cares, and drafting emails, posts and how-to guides by hand. It reads the tickets, design docs and catalog entries, works out who is affected, and drafts every message on its own using **7 tools**. It hands off to the lead **to approve the audience, the plan, and anything that gets published**, and I'll know it works when a launch kit is ready in **under 15 minutes**, usable with light edits **8 times out of 10**.

## How it works

An orchestrator moves each launch through nine agents and pauses at three human approval gates:

1. **Launch Intake** gathers facts from tickets, design docs, pull requests and the data catalog
2. **Capability Analyst** translates the technical change into plain English
3. **Audience + Tier** works out who is affected from catalog lineage and the staff directory → **Gate 1: approve audience**
4. **Internal Docs** (RAG), **Policy + Access Check** and **Use-Case Finder** run in parallel
5. **Comms Planner** writes the core message, channels and timeline → **Gate 2: approve plan**
6. **Content Writers** draft the email, chat post, intranet story, how-to guide, FAQ and helpdesk brief in parallel
7. **Critic** checks facts, jargon and policy, sending drafts back for up to two rewrites → **Gate 3: approve publishing**
8. **Launch Ops** publishes, the only agent that changes anything (email is created as a draft only)
9. **Adoption + Memory** saves the launch and drafts a follow-up from adoption signals

Full design, diagrams and failure handling: [`docs/architecture.html`](docs/architecture.html).

## Data

All data belongs to a fictional company. Every company system (tickets, wiki, data catalog, directory, chat, email, calendar) is a mock connector with the same interface a real connector would have. No real company documents or systems are used.

## Status

Design complete. Build in progress.
