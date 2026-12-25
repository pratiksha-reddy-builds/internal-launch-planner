# Design doc: Ask FuelPulse

*Fictional company document for the Newsroom demo.*

| | |
|---|---|
| Status | Ready to launch. Planned go-live 2027-01-12 |
| Owner | Max Ostrowski, AI Engineer |
| Team | Data & Analytics |
| Ticket | Epic: Ask FuelPulse |
| Source code | https://github.com/pratiksha-reddy-builds/FuelPulse-Barrel-to-Pump (branch `feature/ask-fuelpulse`) |

## Summary

Ask FuelPulse is an AI assistant inside the FuelPulse dashboard. Staff type a question about fuel markets ("Why did diesel go up this week?", "What is a crack spread?") and get a short answer with links to the EIA documents it came from.

## Problem

After the FuelPulse dashboard launched, the data team got many questions that the charts alone don't answer: why prices moved, what industry terms mean, how EIA measures things. Answering each one by hand doesn't scale.

## What changes for users

- A chat panel on the FuelPulse dashboard: ask a question in plain English, get an answer in seconds
- Every answer cites the EIA documents it used, so people can check it
- If the documents don't cover a question, it says so instead of guessing

## How it works

- RAG (retrieval-augmented generation) over a library of EIA documents in three groups: concepts, markets and methodology
- Documents are chunked, embedded and stored in a Pinecone vector index
- A LangGraph flow routes the question, runs hybrid search (keyword + vector), reranks results with Pinecone's hosted reranker, generates an answer, and runs a verifier step that checks the answer against the sources
- Answers stream into the chat panel through a FastAPI endpoint
- Evaluated with a 15-question golden set and an LLM judge

## Data sources and classification

| Data | Source | Classification |
|---|---|---|
| EIA explainers, market reports, methodology notes | EIA public website | Public |
| Questions staff type | Typed by users | Internal. Not stored after the answer is shown. |

## Limitations

- Answers come **only from the EIA document library**. It does not know Ridgeline's own fuel spend, contracts or customers.
- Price data behind the dashboard is **weekly for retail and wholesale**, so it cannot give today's pump price
- It **does not forecast prices** and must not be used for fuel buying decisions on its own
- Like any AI tool it can be wrong; the source links are there to check

## Access

All staff with access to the FuelPulse dashboard. No extra access request.

## Who uses this

- **Procurement:** fuel market news and price moves when buying fuel
- **Fleet Operations:** understanding fuel price changes
- **Sales:** explaining fuel surcharge changes to customers
- **Finance:** context for fuel cost changes in monthly reports
- **Executive:** quick answers on fuel market trends

## Rollout

- Pilot ran with Procurement in December 2026; feedback positive
- Planned go-live 2027-01-12
- Must follow the AI Safe-Use Policy
