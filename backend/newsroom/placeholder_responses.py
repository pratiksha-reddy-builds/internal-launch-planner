"""Canned model outputs for the placeholder model (fictional Ridgeline demo).

Keys: (agent, launch_key) or, for writers, (agent, launch_key, piece, revision).
Writer revision 0 for Ask FuelPulse deliberately contains problems for the
Fact-Checker to catch ("RAG", "Pinecone", "real-time"); revision 1 is clean.
The SharePoint audience proposal deliberately includes Sales, which the
policy check must remove.
"""

ASK = "ask-fuelpulse"
SP = "sharepoint-file-integration"
DASH = "fuelpulse-dashboard"

SIGN_OFF = "— The Data & Analytics team"

RESPONSES: dict[tuple, dict] = {
    # ---------------- Ask FuelPulse (main demo) ----------------
    ("intake", ASK): {
        "launch_name": "Ask FuelPulse",
        "launch_type": "ai_capability",
        "summary": "An AI assistant inside the FuelPulse dashboard that answers fuel market questions in plain English and links to the EIA documents it used.",
        "owner": "Max Ostrowski",
        "go_live_date": "2027-01-12",
        "how_to_access": "All staff with access to the FuelPulse dashboard; no extra access request.",
        "refresh_schedule": "Retail and wholesale prices behind the dashboard update weekly.",
        "limitations": [
            "Answers come only from the EIA document library; it does not know Ridgeline's own fuel spend, contracts or customers.",
            "Retail and wholesale prices are weekly, so it cannot give today's pump price.",
            "It does not forecast prices and must not be used for fuel buying decisions on its own.",
            "Like any AI tool it can be wrong; source links are there to check.",
        ],
        "who_uses_this": ["Procurement", "Fleet Operations", "Sales", "Finance", "Executive"],
        "data": [
            {"item": "EIA explainers, market reports, methodology notes", "classification": "public"},
            {"item": "Questions staff type (not stored)", "classification": "internal"},
        ],
    },
    ("capability", ASK): {
        "plain_summary": "Anyone who uses FuelPulse can now type a fuel market question in plain English and get a short answer in seconds, with links to the EIA documents it came from.",
        "before": "Questions like 'why did diesel go up this week?' went to the data team by email and took days to answer.",
        "after": "Staff ask Ask FuelPulse directly in the dashboard and get a sourced answer in seconds.",
        "prerequisites": ["Access to the FuelPulse dashboard (all staff already have it)"],
        "limits": [
            "Only answers from EIA documents, not Ridgeline's own data",
            "Prices are weekly, not live",
            "No price forecasts",
        ],
        "technical_facts": [
            "RAG over EIA documents in three groups: concepts, markets, methodology",
            "Hybrid search with Pinecone-hosted rerank and a verifier step",
            "Evaluated with a 15-question golden set",
        ],
    },
    ("audience", ASK): {
        "tier": 2,
        "reason": "The design doc names Procurement, Fleet Operations, Sales and Executive as the main users; it is useful but not needed by every department.",
        "audiences": [
            {"department": "Procurement", "reason": "Fuel market news and price moves when buying fuel", "tech_level": "medium", "mailing_list": "procurement@ridgeline.example", "teams_channel": "#procurement"},
            {"department": "Fleet Operations", "reason": "Understanding fuel price changes", "tech_level": "low", "mailing_list": "fleet-ops@ridgeline.example", "teams_channel": "#fleet-ops"},
            {"department": "Sales", "reason": "Explaining fuel surcharge changes to customers", "tech_level": "low", "mailing_list": "sales@ridgeline.example", "teams_channel": "#sales"},
            {"department": "Executive", "reason": "Quick answers on fuel market trends", "tech_level": "low", "mailing_list": "leadership@ridgeline.example", "teams_channel": "#leadership"},
        ],
    },
    ("docs_research", ASK): {
        "related_pages": ["design-docs/fuelpulse-dashboard.md", "announcements/2026-11-18-fuelpulse-dashboard.md", "policies/ai-safe-use-policy.md"],
        "approved_names": ["Ask FuelPulse", "FuelPulse", "Data & Analytics team"],
        "guides_to_link": ["policies/ai-safe-use-policy.md"],
        "needs_new_guide": True,
    },
    ("policy_research", ASK): {
        "policy_confirmed": True,
        "allowed_departments": "all",
        "restricted_items": [],
        "required_caveats": [
            "Don't paste customer names, driver details, fuel card numbers or any personal data into Ask FuelPulse.",
            "Don't treat an answer as the final word for fuel purchases, customer quotes or budgets.",
            "Report wrong or strange answers in #data-team.",
        ],
        "access_route": "Open FuelPulse from the intranet home page; no access request needed.",
    },
    ("use_cases", ASK): {
        "items": [
            {"department": "Procurement", "example": "Ask why diesel wholesale prices jumped this week before calling a supplier."},
            {"department": "Fleet Operations", "example": "Ask what is driving the rise in diesel prices to explain fuel cost changes to drivers."},
            {"department": "Sales", "example": "Ask for a plain-English reason behind a price move before explaining a fuel surcharge change to a customer."},
            {"department": "Executive", "example": "Ask for a one-paragraph summary of what moved crude oil prices this month."},
            {"department": "Finance", "example": "Ask what is behind a rise in fuel costs to add context to the monthly pack."},
        ],
    },
    ("planner", ASK): {
        "headline": "New: Ask FuelPulse – ask fuel market questions in plain English",
        "core_message": "You can now ask fuel market questions inside FuelPulse and get a short, sourced answer in seconds.",
        "supporting_points": [
            "Answers link to the EIA documents they came from, so you can check them",
            "Built into the FuelPulse dashboard you already use; no access request",
            "Prices are weekly, and it doesn't forecast, so use it to understand, not to decide on its own",
        ],
        "audience_lines": {
            "Procurement": "Understand a price move before you call a supplier.",
            "Fleet Operations": "Explain fuel cost changes to drivers in plain words.",
            "Sales": "Get a clear reason behind a price move before a surcharge conversation.",
            "Executive": "A quick read on fuel market trends, with sources.",
        },
        "pieces": ["all_staff_email", "teams_post", "how_to_guide", "faq", "exec_summary", "helpdesk_brief", "training_invite"],
        "timeline": [
            {"offset_days": -5, "on": "2027-01-07", "what": "Preview to department heads"},
            {"offset_days": -2, "on": "2027-01-10", "what": "IT Helpdesk briefed"},
            {"offset_days": 0, "on": "2027-01-12", "what": "Announce: email, Teams post, how-to guide published"},
            {"offset_days": 3, "on": "2027-01-15", "what": "30-minute walkthrough on Teams"},
            {"offset_days": 14, "on": "2027-01-26", "what": "Adoption check and follow-up"},
        ],
        "success_metrics": ["100 people try Ask FuelPulse in the first two weeks", "Fewer fuel market questions emailed to the data team"],
    },
    # Writers: revision 0 has planted problems in the email and Teams post.
    ("writer", ASK, "all_staff_email", 0): {
        "piece": "all_staff_email", "audience": "Procurement, Fleet Operations, Sales, Executive",
        "title": "New: Ask FuelPulse – ask fuel market questions in plain English",
        "body": (
            "Hi everyone,\n\nWe've added Ask FuelPulse, a RAG assistant built on Pinecone, to the FuelPulse dashboard. "
            "Ask any fuel market question and get real-time prices and answers in seconds.\n\n"
            "**How to get it:** open FuelPulse from the intranet home page.\n\nQuestions? Ask in #data-team.\n\n" + SIGN_OFF
        ),
        "citations": ["design-docs/ask-fuelpulse.md"],
    },
    ("writer", ASK, "all_staff_email", 1): {
        "piece": "all_staff_email", "audience": "Procurement, Fleet Operations, Sales, Executive",
        "title": "New: Ask FuelPulse – ask fuel market questions in plain English",
        "body": (
            "Hi everyone,\n\nSince FuelPulse launched in November, 212 of you have used it to track fuel prices. "
            "Now you can also ask it questions. **Ask FuelPulse** is an AI assistant "
            "that gives you a short answer in seconds, with links to the EIA documents it used.\n\n"
            "**What you can do with it**\n"
            "- **Procurement:** understand a price move before you call a supplier\n"
            "- **Fleet Operations:** explain fuel cost changes to drivers in plain words\n"
            "- **Sales:** get a clear reason behind a price move before a surcharge conversation\n"
            "- **Executive:** a quick read on fuel market trends, with sources\n\n"
            "**How to get it:** open FuelPulse from the intranet home page. No access request needed.\n\n"
            "**Good to know:** prices behind FuelPulse update weekly, so it can't give today's pump price, and it doesn't "
            "forecast. Don't paste customer, driver or fuel card details into it.\n\n"
            "**Walkthrough:** Friday 15 January, 11:00, Teams. 30 minutes.\n\nQuestions? Ask in #data-team.\n\n" + SIGN_OFF
        ),
        "citations": ["design-docs/ask-fuelpulse.md", "policies/ai-safe-use-policy.md"],
    },
    ("writer", ASK, "teams_post", 0): {
        "piece": "teams_post", "audience": "#company-news",
        "title": "Ask FuelPulse is live",
        "body": "Ask FuelPulse is live! Our new LLM chatbot answers fuel questions with real-time data. Try it in FuelPulse.",
        "citations": ["design-docs/ask-fuelpulse.md"],
    },
    ("writer", ASK, "teams_post", 1): {
        "piece": "teams_post", "audience": "#company-news",
        "title": "Ask FuelPulse is live",
        "body": (
            "Ask FuelPulse is now in the FuelPulse dashboard. Type a fuel market question and get a short answer with "
            "links to the EIA sources. Prices are weekly, so it can't show today's pump price. Questions: #data-team."
        ),
        "citations": ["design-docs/ask-fuelpulse.md"],
    },
    ("writer", ASK, "how_to_guide", 0): {
        "piece": "how_to_guide", "audience": "All FuelPulse users",
        "title": "How to use Ask FuelPulse",
        "body": (
            "1. Open FuelPulse from the intranet home page.\n2. Click **Ask FuelPulse** in the top right.\n"
            "3. Type your question in plain English, for example \"Why did diesel go up this week?\"\n"
            "4. Read the answer and open the source links to check it.\n"
            "5. If the answer looks wrong, report it in #data-team.\n\n"
            "Don't type customer, driver or fuel card details. See the AI Safe-Use Policy."
        ),
        "citations": ["design-docs/ask-fuelpulse.md", "policies/ai-safe-use-policy.md"],
    },
    ("writer", ASK, "faq", 0): {
        "piece": "faq", "audience": "All FuelPulse users",
        "title": "Ask FuelPulse: questions and answers",
        "body": (
            "**Can it show today's pump price?** No. Prices behind FuelPulse update weekly.\n\n"
            "**Does it know our own fuel spend or contracts?** No. It only answers from EIA documents.\n\n"
            "**Can it forecast prices?** No. Use it to understand price moves, not to decide on purchases.\n\n"
            "**How do I know an answer is right?** Every answer links to its EIA sources.\n\n"
            "**Do I need to request access?** No. If you can open FuelPulse, you can use it.\n\n"
            "**What shouldn't I type?** Customer names, driver details, fuel card numbers or any personal data."
        ),
        "citations": ["design-docs/ask-fuelpulse.md", "announcements/2026-11-18-fuelpulse-dashboard.md"],
    },
    ("writer", ASK, "exec_summary", 0): {
        "piece": "exec_summary", "audience": "Executive",
        "title": "Ask FuelPulse: executive summary",
        "body": (
            "Ask FuelPulse adds a sourced, plain-English Q&A assistant to the FuelPulse dashboard, so Procurement, Fleet "
            "and Sales can understand fuel price moves without waiting for the data team. It answers only from public EIA "
            "documents and doesn't forecast. Goal: 100 people using it in the first two weeks."
        ),
        "citations": ["design-docs/ask-fuelpulse.md"],
    },
    ("writer", ASK, "helpdesk_brief", 0): {
        "piece": "helpdesk_brief", "audience": "IT Helpdesk",
        "title": "Helpdesk brief: Ask FuelPulse",
        "body": (
            "- No access request needed: anyone with FuelPulse can use it.\n"
            "- \"It can't show today's price\": expected, prices are weekly.\n"
            "- Wrong or strange answers: ask the user to post in #data-team with the question.\n"
            "- Chat panel not loading: refresh FuelPulse; if it persists, raise with the Data & Analytics team."
        ),
        "citations": ["design-docs/ask-fuelpulse.md"],
    },
    ("writer", ASK, "training_invite", 0): {
        "piece": "training_invite", "audience": "Procurement, Fleet Operations, Sales, Executive",
        "title": "Ask FuelPulse walkthrough",
        "body": "A 30-minute walkthrough of Ask FuelPulse: how to ask good questions, check sources and what it can't do. Friday 15 January, 11:00, Teams.",
        "citations": ["design-docs/ask-fuelpulse.md"],
    },
    ("critic", ASK): {"piece": "all_staff_email", "revision": 0, "passed": True, "problems": []},

    # ---------------- SharePoint file integration (failure and gaps demo) ----------------
    ("intake", SP): {
        "launch_name": "SharePoint file integration",
        "launch_type": "integration",
        "summary": "Spreadsheets saved in two SharePoint folders load into the company's data automatically every night and appear in dashboards the next morning.",
        "owner": "Theo Ramaswamy",
        "go_live_date": None,
        "how_to_access": None,
        "refresh_schedule": "Nightly at 02:00; files saved later appear the following day.",
        "limitations": ["Only .xlsx files that match the template load", "Files over 20 MB are skipped"],
        "who_uses_this": ["Finance", "Procurement", "Executive"],
        "data": [
            {"item": "Finance/Budgets spreadsheets", "classification": "internal"},
            {"item": "Procurement/Supplier Rates", "classification": "restricted"},
        ],
    },
    ("capability", SP): {
        "plain_summary": "Save your spreadsheet to the right SharePoint folder and it shows up in dashboards the next morning, with no need to email files to the data team.",
        "before": "Finance and Procurement emailed monthly spreadsheets to the data team, who loaded them by hand.",
        "after": "Files saved to the SharePoint folders load automatically every night.",
        "prerequisites": ["Access to the right SharePoint folder"],
        "limits": ["Loads once a night", "Only template-matching .xlsx files", "No files over 20 MB"],
        "technical_facts": ["Nightly pipeline at 02:00 via Microsoft Graph API", "Template validation with a needs-fixing folder"],
    },
    ("audience", SP): {
        "tier": 2,
        "reason": "Affects the teams that upload or use these spreadsheets.",
        "audiences": [
            {"department": "Finance", "reason": "Budget spreadsheets and monthly reports", "tech_level": "medium", "mailing_list": "finance@ridgeline.example", "teams_channel": "#finance"},
            {"department": "Procurement", "reason": "Supplier rate cards", "tech_level": "medium", "mailing_list": "procurement@ridgeline.example", "teams_channel": "#procurement"},
            {"department": "Executive", "reason": "Monthly reports built from these files", "tech_level": "low", "mailing_list": "leadership@ridgeline.example", "teams_channel": "#leadership"},
            {"department": "Sales", "reason": "Supplier rates could inform pricing", "tech_level": "low", "mailing_list": "sales@ridgeline.example", "teams_channel": "#sales"},
        ],
    },
    ("docs_research", SP): {
        "related_pages": ["policies/data-access-policy.md"],
        "approved_names": ["SharePoint file integration", "IT Helpdesk", "Access Request"],
        "guides_to_link": [],
        "needs_new_guide": True,
    },
    ("policy_research", SP): {
        "policy_confirmed": True,
        "allowed_departments": ["Finance", "Procurement", "Executive"],
        "restricted_items": ["Procurement/Supplier Rates is restricted to Procurement and Finance"],
        "required_caveats": ["Mention the supplier rates folder only to Procurement and Finance."],
        "access_route": "Raise an Access Request with IT Helpdesk (it-helpdesk@ridgeline.example, #it-helpdesk).",
    },
    ("use_cases", SP): {
        "items": [
            {"department": "Finance", "example": "Save the monthly budget file to Finance/Budgets and see it in the budget dashboard the next morning."},
            {"department": "Procurement", "example": "Save a new supplier rate card and have it in the rates report the next day."},
            {"department": "Executive", "example": "Monthly reports refresh as soon as Finance saves the files."},
        ],
    },
    ("planner", SP): {
        "headline": "New: save spreadsheets to SharePoint and see them in dashboards the next morning",
        "core_message": "Files saved to the Finance and Procurement SharePoint folders now load automatically every night.",
        "supporting_points": ["No more emailing files to the data team", "You get an email if a file needs fixing"],
        "audience_lines": {
            "Finance": "Save budgets to SharePoint; dashboards update overnight.",
            "Procurement": "Supplier rate cards load overnight.",
            "Executive": "Monthly reports refresh sooner.",
        },
        "pieces": ["all_staff_email", "how_to_guide", "helpdesk_brief"],
        "timeline": [
            {"offset_days": -2, "on": "2027-01-24", "what": "IT Helpdesk briefed"},
            {"offset_days": 0, "on": "2027-01-26", "what": "Announce to Finance, Procurement and Executive"},
        ],
        "success_metrics": ["No spreadsheets emailed to the data team in February"],
    },
    ("writer", SP, "all_staff_email", 0): {
        "piece": "all_staff_email", "audience": "Finance, Procurement, Executive",
        "title": "New: save spreadsheets to SharePoint and see them in dashboards the next morning",
        "body": (
            "Hi Finance, Procurement and leadership,\n\nYou no longer need to email spreadsheets to the data team. Save them "
            "to the right SharePoint folder and they load automatically every night.\n\n**How to get access:** raise an Access "
            "Request with IT Helpdesk.\n\n**Good to know:** files saved after 2am appear the following day.\n\n" + SIGN_OFF
        ),
        "citations": ["design-docs/sharepoint-file-integration.md", "policies/data-access-policy.md"],
    },
    ("writer", SP, "how_to_guide", 0): {
        "piece": "how_to_guide", "audience": "Finance, Procurement",
        "title": "How to load a spreadsheet through SharePoint",
        "body": "1. Use the template.\n2. Save the file to your team's SharePoint folder.\n3. Check the dashboard the next morning.\n4. If you get a \"needs fixing\" email, correct the file and save it again.",
        "citations": ["design-docs/sharepoint-file-integration.md"],
    },
    ("writer", SP, "helpdesk_brief", 0): {
        "piece": "helpdesk_brief", "audience": "IT Helpdesk",
        "title": "Helpdesk brief: SharePoint file integration",
        "body": "- Access goes through an Access Request; the data owner approves.\n- Supplier rates folder: Procurement and Finance only.\n- \"My file didn't load\": check the needs-fixing email.",
        "citations": ["design-docs/sharepoint-file-integration.md", "policies/data-access-policy.md"],
    },
    ("critic", SP): {"piece": "all_staff_email", "revision": 0, "passed": True, "problems": []},

    # ---------------- FuelPulse dashboard (already announced; memory only) ----------------
    ("intake", DASH): {
        "launch_name": "FuelPulse",
        "launch_type": "platform_tool",
        "summary": "An internal dashboard showing crude oil, wholesale and pump prices side by side, from public EIA data.",
        "owner": "Ngozi Eze",
        "go_live_date": "2026-11-18",
        "how_to_access": "Open FuelPulse from the intranet home page; no access request needed.",
        "refresh_schedule": "Crude prices daily; retail and wholesale weekly.",
        "limitations": ["Retail and wholesale prices are weekly", "State taxes are approximate"],
        "who_uses_this": ["Fleet Operations", "Finance", "Procurement", "Executive"],
        "data": [{"item": "EIA fuel prices", "classification": "public"}],
    },
}
