# AGENTS.md: Newsroom

Rules for coding agents (Claude Code, Codex, Cursor) working in this repo.

## What this is

Newsroom is a multi-agent LangGraph system that turns a data team's new data source, integration, tool or AI capability into a reviewed company-wide announcement kit. Personal project for The Gen Academy, Week 3. The full design is in `README.md` and `docs/architecture.html`.

## Hard rules

- **No Global Partners resources.** No GP data, documents, staff names, systems, MCP servers (Snowflake, dbt, Tableau, Atlassian, Microsoft 365), `gp-*` skills, company keys or environment variables. Don't check fake data against any GP source.
- **Fictional company only.** Demo data belongs to Ridgeline Freight Co. Emails use `@ridgeline.example`. Names are invented.
- **Personal GitHub only.** Commit and push as `pratiksha-reddy-builds`; this repo's local git config is set up for it. Never switch the global `gh` account.
- **Ask before acting.** List each change, command, install, commit or push and wait for approval. Approval for one step doesn't cover the next.
- **Keys come from the user.** Read keys only from `backend/.env` (gitignored). Never read keys from the shell environment or global config. Never commit secrets.

## Conventions

- Agents have newsroom role names in docs and the UI (Reporter, Fact-Checker...). Code identifiers stay descriptive: `intake_agent`, `critic_agent`, `launch_state`.
- Every agent returns structured output (Pydantic models), never free text.
- Write tools are only callable by the Publisher (`launch_ops_agent`) after Gate 3 approval.
- Backend: Python, FastAPI, LangGraph; dependencies pinned in `backend/requirements.txt`; virtual env in `backend/.venv`.
- Frontend: React + TypeScript + Vite + Tailwind; versions pinned in `frontend/package.json`.
- Commits: conventional style, `type(scope): summary`.

## Run locally

```bash
# Backend
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest
.venv/bin/uvicorn main:app --port 8000

# Frontend (second terminal)
cd frontend
npm install
npm run dev
```
