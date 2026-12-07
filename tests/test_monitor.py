"""Tests for the monitor stage (no LLM involved)."""

from datetime import date

from src import monitor

TODAY = date(2026, 12, 5)
BRAND = "- Name: Luna\n- Goal: Find suitable club bookings in the Netherlands\n" \
        "- Music links: Not provided\n- Booking fee: unknown\n"


def levels(findings):
    return [(f.level, f.source) for f in findings]


def test_missing_facts_are_warnings():
    findings = monitor.find_missing_facts(BRAND, "brand pack")
    assert len(findings) == 1
    assert findings[0].level == monitor.WARNING
    assert "Music links" in findings[0].message and "Booking fee" in findings[0].message


def test_no_missing_facts_no_finding():
    assert monitor.find_missing_facts("- Name: Luna\n", "brand pack") == []


def test_overdue_review_and_stale_check():
    text = "- Research freshness: checked 2026-10-01; review due 2026-11-01."
    messages = [f.message for f in monitor.check_research_dates(text, "industry pack", TODAY)]
    assert any("overdue since 2026-11-01" in m for m in messages)
    assert any("last checked 2026-10-01" in m for m in messages)


def test_recent_research_is_fine():
    text = "- checked 2026-12-01; review due 2027-01-01."
    assert monitor.check_research_dates(text, "industry pack", TODAY) == []


def test_unknown_research_date_is_warned():
    messages = [f.message for f in monitor.check_research_dates("Venue: X", "industry", TODAY)]
    assert any("research date unknown" in m for m in messages)


def test_not_fresh_phrase_is_warned():
    text = "- checked 2026-12-01. No fresh website check."
    messages = [f.message for f in monitor.check_research_dates(text, "industry", TODAY)]
    assert any("not freshly re-checked" in m for m in messages)


def test_region_mismatch_warning():
    findings = monitor.check_region(BRAND, "- Country, original: France\n")
    assert len(findings) == 1 and "Netherlands" in findings[0].message


def test_same_region_no_warning():
    assert monitor.check_region(BRAND, "- Country: Netherlands\n") == []


def test_event_country_is_used_for_region():
    findings = monitor.run_monitor("instagram", BRAND, "- Country: France\n",
                                   {"date": "2027-01-16", "country": "Netherlands"}, TODAY)
    assert not any(f.source == "region" for f in findings)


def test_past_event_is_blocking_and_sorted_first():
    findings = monitor.run_monitor("instagram", BRAND, "", {"date": "2026-01-01"}, TODAY)
    assert findings[0].level == monitor.BLOCKING
    assert monitor.has_blocking(findings)


def test_demo_event_warning():
    findings = monitor.check_event({"date": "2027-01-16", "data_status": "demo"}, TODAY)
    assert levels(findings) == [(monitor.WARNING, "event")]


def test_real_packs_produce_expected_warnings():
    brand = open("knowledge/brand/dj_profile.md", encoding="utf-8").read()
    germany = open("knowledge/industry/germany_elok.md", encoding="utf-8").read()
    findings = monitor.run_monitor("email", brand, germany, today=TODAY)
    text = " ".join(f.message for f in findings)
    assert not monitor.has_blocking(findings)
    assert "overdue since 2026-12-03" in text
    assert "Germany" in text


def test_warnings_for_brief_skips_blocking():
    findings = [monitor.Finding(monitor.WARNING, "brand pack", "missing facts – X."),
                monitor.Finding(monitor.BLOCKING, "event", "past date.")]
    section = monitor.warnings_for_brief(findings)
    assert "MONITOR WARNINGS" in section and "missing facts" in section
    assert "past date" not in section


def test_missing_checked_date_warned_even_with_future_review_date():
    text = "- Research freshness: review due 2027-01-15."
    findings = monitor.check_research_dates(text, "industry pack", TODAY)
    messages = [f.message for f in findings]
    assert any("no valid checked date" in m for m in messages)
    assert not any("overdue" in m for m in messages)     # the deadline itself is fine


def test_future_checked_date_is_warned_not_fresh():
    text = "- checked 2027-02-01; review due 2027-03-01."
    messages = [f.message for f in monitor.check_research_dates(text, "industry pack", TODAY)]
    assert any("2027-02-01 is in the future" in m for m in messages)
    assert any("no valid checked date" in m for m in messages)   # not counted as fresh


def test_future_checked_date_does_not_hide_old_valid_check():
    text = "- checked 2026-09-01. Later note: checked 2027-02-01."
    messages = [f.message for f in monitor.check_research_dates(text, "industry pack", TODAY)]
    assert any("is in the future" in m for m in messages)
    assert any("last checked 2026-09-01" in m for m in messages)  # stale, based on the real check
