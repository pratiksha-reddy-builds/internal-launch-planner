# Newsroom: demo video script (5 minutes)

The course asks for a video of 5 minutes or less that walks through the app, explains what was built, shows how AI coding tools were used, and demonstrates the result live.

## Before you record

1. Start both servers (see the README, "Run it").
2. **Choose the model:**
   - **Placeholder** (`NEWSROOM_MODELS=placeholder` in `backend/.env`): every step is instant and free, and the Fact-Checker's rewrite loop is guaranteed to appear. Best for the walkthrough.
   - **Real models** (`openrouter`): a launch takes about 2.5 minutes and costs about $0.40. Record it once and cut the waiting, or show a finished real run at the end.
   - The script's Gate 3 and SharePoint lines describe the **placeholder** run: its first drafts deliberately contain "RAG", "Pinecone" and "real-time", and its Desk Editor proposes Sales for SharePoint so the policy check visibly removes it. On real models, narrate what the Fact-Checker actually flagged instead; Sonnet often writes clean drafts first time, and its Desk Editor tends not to propose Sales at all.
3. **Reset the demo:** stop the backend, delete `backend/var/`, then start it again. This gives an empty launch desk, an empty outbox, and memory that starts from launch 1. (Real GitHub issues aren't touched; offline mode simulates them.)
4. Turn every switch off on **Demo controls**.
5. Open these tabs: the app (`http://localhost:5173`), the GitHub repo, and `docs/evals/results.md` on GitHub.
6. Browser zoom at about 110%, notifications off.

## Script

| Time | Screen | Do | Say |
|---|---|---|---|
| **0:00–0:25** | Launch desk | Nothing yet | "When a data team ships something new, like a new data source, an integration or an AI assistant, someone has to tell the whole company: work out who cares, rewrite it in plain English, write the email, the posts, the how-to, and check it all. That takes days. Newsroom does it with a team of AI agents, and stops for me at three decisions." |
| **0:25–0:50** | README: run-flow diagram | Scroll to the diagram | "It works like a newsroom. A Reporter gathers facts, a Beat Analyst explains them, a Desk Editor picks the audience, three Researchers run in parallel, Writers draft each piece, a Fact-Checker sends back anything wrong, and a Publisher posts only what I approve. I'm the Editor-in-Chief at three gates. It's built with LangGraph, FastAPI and React, on real models through OpenRouter." |
| **0:50–1:10** | Company → Tickets | Click **Mark as released** on *Ask FuelPulse*, then **Watch the run** | "This is a fictional company, Ridgeline Freight. Its data team just finished Ask FuelPulse, the AI assistant from my Week 2 project. I mark the ticket as released, and the newsroom picks it up on its own." |
| **1:10–1:45** | Run view, Gate 1 | Point at the trace, then **From the archive**; add **Finance**; click **Approve with my changes** | "The trace shows each agent working. The Reporter read the ticket, its stories and the real FuelPulse commits. The Archivist remembers last month's FuelPulse launch: 212 people used it, and everyone asked whether it shows today's price. The Desk Editor picked four departments; I'll add Finance. Nothing is researched or written until I approve." |
| **1:45–2:10** | Gate 2 | Point at the policy caveats and the timeline; edit the headline slightly; approve | "The researchers ran in parallel. The Policy Researcher added the AI safe-use rules, and the plan works back from launch day: a preview for department heads, a helpdesk briefing, the announcement, a walkthrough, a two-week check." |
| **2:10–2:55** | Gate 3 | Open the **Email** tab, then **Caught and fixed in earlier drafts**; open the **Teams post**; point at the actions list | "Here's the Fact-Checker at work. The first draft said 'RAG', 'Pinecone' and 'real-time prices': jargon for drivers, and wrong, because the data is weekly. It also left out the safe-use reminder. The Fact-Checker sent it back with notes, and the rewrite passed. Every action is listed before it runs, and email is only ever a draft." |
| **2:55–3:15** | Click **Publish**; launch kit | Scroll the launch kit and **What the Publisher did** | "I publish. Every piece is in the launch kit, and the Publisher posted to the channels, saved the wiki pages, booked the walkthrough and filed a follow-up ticket." |
| **3:15–3:30** | Company → Teams, Email drafts | Click through quickly | "And here they are in the company's systems: the Teams posts, and the email waiting as a draft for a person to send." |
| **3:30–4:05** | Demo controls → switch off **Tickets (GitHub)**; Launches → **Start launch** on SharePoint | Show the paste-the-ticket card; switch GitHub back on and start SharePoint again; answer the two questions | "What if something breaks? I switch off GitHub. The Reporter retries three times, then asks me to paste the ticket instead of crashing. With GitHub back, the SharePoint launch shows the other safety nets: the design doc doesn't say when it goes live or how to get access, so the Reporter asks the data team instead of guessing. And the supplier rates are restricted, so the Policy Researcher keeps Sales out." |
| **4:05–4:35** | `docs/evals/results.md` | Scroll to the Fact-Checker table | "I evaluated it. On ten drafts with planted mistakes, the Fact-Checker catches all ten. The first version flagged every clean draft too; I tested three models, found they all made the same mistakes, and fixed my inputs instead. Now it's under one false alarm in four. A full launch on real models takes about two and a half minutes and costs about forty cents." |
| **4:35–5:00** | GitHub repo or Claude Code | Show the commit history briefly | "I built it with Claude Code in ten steps, approving each change before it ran: the placeholder model first, so everything worked before spending anything, then real models, memory and evaluation. The code, the evaluation and the full write-up are on GitHub." |

## If you're short on time

Cut the SharePoint part (3:30–4:05) and keep only the GitHub-off example (about 15 seconds).

## Checklist after recording

- [ ] Under 5 minutes
- [ ] Shows: the multi-agent flow, all three gates, the Fact-Checker catching something, the publish step, one failure and recovery, the evaluation numbers, how Claude Code was used
- [ ] No keys or `.env` contents visible on screen
- [ ] Link the video in the README and the course form
