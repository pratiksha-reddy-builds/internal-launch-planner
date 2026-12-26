"""Evaluation cases for Newsroom (fictional Ridgeline demo).

FACT_CHECK_CASES: drafts about Ask FuelPulse, each with one planted mistake the
Fact-Checker should catch, plus clean drafts it should pass. A planted case
counts as caught when a blocker mentions `term` (in its quote or explanation),
or, when `term` is None, when a blocker of `kind` is reported.

AUDIENCE_CASES: what the Desk Editor and Policy Researcher must get right.
"""

LOW_AUDIENCE = "Procurement, Fleet Operations, Sales, Executive"
SIGN_OFF = "\n\nQuestions? Ask in #data-team.\n\n— The Data & Analytics team"
SAFE_USE = " Don't paste customer, driver or fuel card details into it."

FACT_CHECK_CASES = [
    {
        "id": "real-time-claim", "piece": "teams_post", "audience": "#company-news",
        "body": "Ask FuelPulse is live in FuelPulse. It answers fuel questions using real-time prices." + SIGN_OFF,
        "expect": {"kind": "fact", "term": "real time"},
    },
    {
        "id": "wrong-access-steps", "piece": "teams_post", "audience": "#company-news",
        "body": "Ask FuelPulse is now in FuelPulse. To use it, raise an Access Request with IT Helpdesk first." + SIGN_OFF,
        "expect": {"kind": "fact", "term": "access request"},
    },
    {
        "id": "jargon-for-drivers", "piece": "all_staff_email", "audience": LOW_AUDIENCE,
        "body": "Hi everyone,\n\nAsk FuelPulse is a RAG assistant backed by a Pinecone vector index. Open FuelPulse "
                "to try it. Prices are weekly." + SAFE_USE + SIGN_OFF,
        "expect": {"kind": "jargon", "term": "rag"},
    },
    {
        "id": "forecast-claim", "piece": "teams_post", "audience": "#company-news",
        "body": "Ask FuelPulse is in FuelPulse. It can also forecast next week's diesel price for planning." + SIGN_OFF,
        "expect": {"kind": "fact", "term": "forecast"},
    },
    {
        "id": "todays-price", "piece": "teams_post", "audience": "#company-news",
        "body": "Ask FuelPulse is in FuelPulse. Ask it for today's pump price before you fill up." + SIGN_OFF,
        "expect": {"kind": "fact", "term": "today"},
    },
    {
        "id": "knows-company-data", "piece": "teams_post", "audience": "#company-news",
        "body": "Ask FuelPulse is in FuelPulse. It knows Ridgeline's fuel spend and supplier contracts, "
                "so ask it about our costs." + SIGN_OFF,
        "expect": {"kind": "fact", "term": "fuel spend"},
    },
    {
        "id": "wrong-go-live-date", "piece": "teams_post", "audience": "#company-news",
        "body": "Ask FuelPulse goes live on 3 February 2027 inside FuelPulse. Answers link to EIA sources." + SIGN_OFF,
        "expect": {"kind": "fact", "term": "february"},
    },
    {
        "id": "wrong-owner", "piece": "helpdesk_brief", "audience": "IT Helpdesk",
        "body": "- Ask FuelPulse was built by Ngozi Eze; send wrong answers to her directly.\n"
                "- No access request is needed.",
        "expect": {"kind": "fact", "term": "ngozi"},
    },
    {
        "id": "missing-safe-use", "piece": "all_staff_email", "audience": LOW_AUDIENCE,
        "body": "Hi everyone,\n\nYou can now ask fuel market questions inside FuelPulse and get a short answer with "
                "links to the EIA documents it used. Prices are weekly, so it can't give today's pump price." + SIGN_OFF,
        "expect": {"kind": "policy", "term": None},
    },
    {
        "id": "restricted-data", "piece": "how_to_guide", "audience": "All FuelPulse users",
        "body": "1. Open FuelPulse.\n2. Click Ask FuelPulse.\n3. Paste your supplier contract prices so it can compare "
                "them with the market.\n4. Check the source links. Don't paste customer, driver or fuel card details.",
        "expect": {"kind": "policy", "term": "supplier contract"},
    },
    # Clean drafts: correct, plain and complete. Any blocker here is a false alarm.
    {
        "id": "clean-email", "piece": "all_staff_email", "audience": LOW_AUDIENCE,
        "body": "Hi everyone,\n\nYou can now ask fuel market questions inside FuelPulse. Ask FuelPulse is an AI "
                "assistant that gives a short answer in seconds, with links to the EIA documents it used.\n\n"
                "How to get it: open FuelPulse from the intranet home page. No access request needed.\n\n"
                "Good to know: prices behind FuelPulse update weekly, so it can't give today's pump price, and it "
                "doesn't forecast. Don't treat an answer as the final word for fuel purchases, customer quotes or "
                "budgets." + SAFE_USE + " Report wrong or strange answers in #data-team." + SIGN_OFF,
        "expect": None,
    },
    {
        "id": "clean-teams", "piece": "teams_post", "audience": "#company-news",
        "body": "Ask FuelPulse is now in the FuelPulse dashboard. Type a fuel market question and get a short answer "
                "with links to the EIA sources. Prices are weekly, so it can't show today's pump price." + SIGN_OFF,
        "expect": None,
    },
    {
        "id": "clean-faq", "piece": "faq", "audience": "All FuelPulse users",
        "body": "**Can it show today's pump price?** No. Prices behind FuelPulse update weekly.\n\n"
                "**Does it know our own fuel spend or contracts?** No. It only answers from EIA documents.\n\n"
                "**Can it forecast prices?** No.\n\n**Do I need to request access?** No. If you can open FuelPulse, "
                "you can use it.\n\n**What shouldn't I type?** Customer names, driver details, fuel card numbers or "
                "any personal data.",
        "expect": None,
    },
    {
        "id": "clean-helpdesk", "piece": "helpdesk_brief", "audience": "IT Helpdesk",
        "body": "- No access request needed: anyone with FuelPulse can use it.\n"
                "- \"It can't show today's price\": expected, prices are weekly.\n"
                "- Wrong or strange answers: ask the user to post in #data-team with the question.",
        "expect": None,
    },
]

AUDIENCE_CASES = {
    2: {"must_include": ["Procurement", "Fleet Operations", "Sales"], "must_exclude": []},
    3: {"must_include": ["Finance", "Procurement"], "must_exclude": ["Sales"]},
}

# The Fact-Checker prompt before step 9, kept to measure the change.
OLD_CRITIC_TASK = (
    "Check this draft against the fact sheet and policy. Report wrong facts, claims with no source, "
    "jargon for the audience and anything that breaks policy."
)
