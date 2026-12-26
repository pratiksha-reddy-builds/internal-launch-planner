# Newsroom evaluation results

Evaluated on 26 December 2026 with real models on OpenRouter: Claude Sonnet 5.6 (main), Claude Haiku 5.5 (fast) and
Mistral 5 Flash (Fact-Checker), with Pinecone wiki search. Scripts: `backend/evals/run_evals.py`, cases in
`backend/evals/cases.py`. Raw numbers: `results.json` (Fact-Checker) and `results-e2e.json` (launches).

## Fact-Checker

Ten drafts about Ask FuelPulse each carry one planted mistake: a real-time claim, wrong access steps, jargon for
drivers, a price forecast, "today's price", company data it doesn't have, a wrong go-live date, a wrong owner, a
missing safe-use reminder, and restricted data. Four drafts are clean. A mistake counts as caught when the
Fact-Checker raises a blocker about it; a false alarm is a blocker on a clean draft. Each live row is the average
of 3 runs, because models vary from run to run.

| Version | Mistakes caught | False alarms |
|---|---|---|
| Rules only (glossary, data schedule, policy) | 3 / 10 | 0 / 4 |
| Rules + model, original prompt | 10 / 10 | 4 / 4 |
| Rules + model, tightened prompt + quote guard: Mistral 5 Flash | 10 / 10 | 4 / 4 |
| same, Claude Haiku 5.5 | 10 / 10 | 4 / 4 |
| same, OpenAI GPT-6.1 Terra | 9.7 / 10 | 4 / 4 |
| **Final: tightened prompt + better inputs, Mistral 5 Flash** | **10 / 10** | **0.7 / 4** (runs: 1, 1, 0) |

What changed between the last two rows, and why:

- All three models raised the same false alarms, which pointed at our inputs rather than the model.
- The Fact-Checker now also gets the Beat Analyst's plain-English summary, so correct paraphrases
  ("a short answer in seconds") count as supported.
- "EIA" was added to the glossary's approved terms; models had been flagging it as jargon.
- The prompt says which pieces need the full list of safe-use caveats (all-staff email and how-to guide),
  matching the rule-based check.
- One "clean" test email was missing two caveats the policy requires; the Fact-Checker was right, and the test
  case was fixed.

Mistral 5 Flash stays as the Fact-Checker: it matched the best catch rate, comes from a different model family
than the writers, and costs about $0.0002 per check. Missed in the final runs: none.

The evaluation also found a rule bug: for SharePoint, the helpdesk brief was blocked because IT Helpdesk isn't
on the restricted-data list, even though a support brief isn't an announcement. That rule now skips helpdesk briefs.

## End-to-end launches

Both demo launches run on real models with every gate approved automatically; SharePoint's two missing facts
(go-live date, access route) are answered as the data team would. These runs happened before the final
Fact-Checker fixes above, so the "sent back" column reflects the stricter version; with the final version fewer
pieces would be expected to go back. For SharePoint, the Desk Editor never proposed Sales, so the Policy
Researcher had nothing to remove (the placeholder demo still shows that removal).

| Launch | Audience correct | Policy removed | Pieces | Sent back by Fact-Checker | Rewrites | Actions published | Time | Cost |
|---|---|---|---|---|---|---|---|---|
| Ask FuelPulse | yes (Procurement, Fleet Operations, Sales, Finance, Executive, Data & Analytics) | – | 6 | teams_post | 2 | 12 / 12 | 143 s | $0.41 |
| SharePoint file integration | yes (Finance, Procurement, Executive) | – | 7 | exec_summary, helpdesk_brief, teams_post, training_invite | 5 | 9 / 9 | 161 s | $0.43 |

### Plain language

Pieces that reach low-tech departments (drivers, dispatch, sales). Flesch reading ease: 60 or more reads as plain
English. Jargon is checked against the company glossary. The Ask FuelPulse Teams post scores below 60: no jargon,
but long, dense sentences; a style rule for shorter sentences in posts is a possible next improvement.

| Launch | Piece | Reading ease | Jargon found |
|---|---|---|---|
| Ask FuelPulse | all staff email | 64.6 | none |
| Ask FuelPulse | teams post | 46.5 | none |
| SharePoint file integration | all staff email | 56.2 | none |
| SharePoint file integration | teams post | 56.6 | none |

## Failure handling

Covered by the automated test suite (86 tests, no network): GitHub down (retry 3 times, then ask for the ticket
text), wiki or policy unavailable (audience narrowed to the data team), Pinecone down (keyword search), invalid model
output (re-ask, then the backup model), every model down (run ends as failed with the reason), a failed publish
action (logged, the rest still publish), rewrites capped at two.

## Cost

A full launch costs about $0.40 with Sonnet writing (12 to 15 main-model calls, plus cheap Fact-Checker calls). The
whole step-9 evaluation, including every rerun, cost about $1.00 of OpenRouter credit.
