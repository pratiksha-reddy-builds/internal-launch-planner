---
title: "Ask FuelPulse: build the question-answering flow"
labels: [ridgeline, story]
state: closed
---

*Fictional Ridgeline Freight Co. ticket for the Newsroom demo.*

Part of {{issue:02}} (Epic: Ask FuelPulse)

## What

LangGraph flow: route the question, run hybrid search (keyword + vector), rerank with Pinecone's hosted reranker, write the answer, then check it against the sources. If the documents don't cover the question, say so.

## Commits

- https://github.com/pratiksha-reddy-builds/FuelPulse-Barrel-to-Pump/commit/e592875 Add the LangGraph question-answering flow with hybrid retrieval and verification
- https://github.com/pratiksha-reddy-builds/FuelPulse-Barrel-to-Pump/commit/445bd84 Switch from a local cross-encoder to Pinecone-hosted rerank
