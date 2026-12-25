import json
from datetime import datetime
from pathlib import Path

import pytest

from connectors.base import ToolError, switches
from connectors.outbox import OutboxConnector


@pytest.fixture
def outbox(settings):
    return OutboxConnector(settings)


def test_publish_wiki_page_once(outbox):
    first = outbox.publish_wiki_page("ask-fuelpulse-how-to", "How to use Ask FuelPulse", "1. Open FuelPulse", "run1-wiki")
    second = outbox.publish_wiki_page("ask-fuelpulse-how-to", "How to use Ask FuelPulse", "1. Open FuelPulse", "run1-wiki")
    assert first.created and not second.created
    assert "newsroom_key: run1-wiki" in Path(first.location).read_text()


def test_wiki_page_is_never_overwritten_by_a_different_run(outbox):
    outbox.publish_wiki_page("how-to", "Title", "Body", "run1-wiki")
    with pytest.raises(ToolError):
        outbox.publish_wiki_page("how-to", "Title", "Other body", "run2-wiki")


def test_teams_post_once(outbox):
    first = outbox.post_to_teams("#company-news", "New: Ask FuelPulse", "run1-teams")
    second = outbox.post_to_teams("#company-news", "New: Ask FuelPulse", "run1-teams")
    assert first.created and not second.created
    lines = Path(first.location).read_text().splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["channel"] == "#company-news"


def test_email_is_only_a_draft(outbox):
    result = outbox.create_email_draft(["all-staff@ridgeline.example"], "New: Ask FuelPulse", "Hi everyone", "run1-email")
    text = Path(result.location).read_text()
    assert text.startswith("Status: DRAFT (not sent)")
    assert not hasattr(outbox, "send_email")
    assert not outbox.create_email_draft(["x@ridgeline.example"], "s", "b", "run1-email").created


def test_calendar_invite_is_a_valid_ics_file(outbox):
    result = outbox.book_calendar_event(
        "Ask FuelPulse walkthrough", datetime(2027, 1, 15, 11, 0), 30,
        ["fleet-ops@ridgeline.example"], "30-minute walkthrough", "run1-training",
    )
    text = Path(result.location).read_text()
    assert text.startswith("BEGIN:VCALENDAR")
    assert "DTSTART:20270115T110000" in text
    assert "DTEND:20270115T113000" in text
    assert "ATTENDEE:mailto:fleet-ops@ridgeline.example" in text


@pytest.mark.parametrize("switch, call", [
    ("wiki_publish", lambda o: o.publish_wiki_page("p", "t", "b", "k")),
    ("teams", lambda o: o.post_to_teams("#c", "t", "k")),
    ("email", lambda o: o.create_email_draft(["a@ridgeline.example"], "s", "b", "k")),
    ("calendar", lambda o: o.book_calendar_event("t", datetime(2027, 1, 1), 30, [], "d", "k")),
])
def test_each_write_has_its_own_switch(outbox, switch, call):
    switches.set(switch, broken=True)
    with pytest.raises(ToolError) as error:
        call(outbox)
    assert error.value.tool == switch
