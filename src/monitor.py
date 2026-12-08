"""
monitor.py
----------
"Monitor" stage of the pipeline (Moritz's part).

Runs BEFORE any LLM call and checks the loaded documents for problems:

* WARNING  – the user may continue, but should know (and the model is told to
             keep it in the review notes): missing facts, overdue or unknown
             research dates, research that was not freshly checked, a region
             mismatch, a demo event.
* BLOCKING – generation must not start: e.g. announcing an event whose date
             is already in the past.

The checks are deliberately simple text rules (no LLM, no internet), so they
are fast, free and easy to test.
"""

import re
from dataclasses import dataclass
from datetime import date

WARNING = "warning"
BLOCKING = "blocking"

# Research older than this many days counts as stale.
STALE_AFTER_DAYS = 30

# Values that mean "this fact is not known".
MISSING_VALUES = {"not provided", "unknown", "tbd", "tba", "n/a", "none", "not known",
                  "pending", "to be confirmed"}

# Phrases in a research pack that say the source was not re-checked.
NOT_FRESH_PHRASES = ("no fresh website check", "not freshly browsed", "not freshly rechecked")

ISO_DATE = r"(\d{4}-\d{2}-\d{2})"


@dataclass
class Finding:
    """One monitor result."""
    level: str      # WARNING or BLOCKING
    source: str     # e.g. "brand pack", "industry pack", "event"
    message: str

    def __str__(self) -> str:
        return f"[{self.level.upper()}] {self.source}: {self.message}"


def _to_date(text: str):
    """Parse YYYY-MM-DD, return None if it is not a real date."""
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def find_missing_facts(text: str, source: str) -> list:
    """Warn about `key: Not provided` style lines (one finding per document)."""
    missing = []
    for line in text.splitlines():
        match = re.match(r"^\s*[-*]?\s*([A-Za-z][^:]{1,60}):\s*(.+?)\s*\.?$", line)
        if match and match.group(2).strip().lower() in MISSING_VALUES:
            missing.append(match.group(1).strip())
    if not missing:
        return []
    return [Finding(WARNING, source, "missing facts – " + ", ".join(missing)
                    + ". Do not invent them; keep them in the review notes.")]


def check_research_dates(text: str, source: str, today: date) -> list:
    """Warn about overdue reviews, stale/future/missing checked dates and non-fresh checks.

    A review-due date only says when research SHOULD be re-checked; it does not
    prove when it WAS checked. So a missing checked date is always a warning,
    even if a future review deadline exists.
    """
    findings = []
    lower = text.lower()

    # Review deadlines: warn if one has already passed.
    review_dates = [d for d in (_to_date(x) for x in
                    re.findall(r"review due[^0-9\n]{0,20}" + ISO_DATE, lower)) if d]
    overdue = sorted(d for d in review_dates if d < today)
    if overdue:
        findings.append(Finding(WARNING, source,
                                f"research review overdue since {overdue[0].isoformat()}."))

    # Checked dates: only dates up to today count as real checks.
    checked_dates = [d for d in (_to_date(x) for x in
                     re.findall(r"check(?:ed)?[^0-9\n|]{0,30}" + ISO_DATE, lower)) if d]
    future_checked = sorted(d for d in checked_dates if d > today)
    valid_checked = [d for d in checked_dates if d <= today]

    if future_checked:
        findings.append(Finding(WARNING, source,
                                f"checked date {future_checked[0].isoformat()} is in the future – "
                                "not treated as fresh research."))

    if valid_checked:
        latest = max(valid_checked)
        age = (today - latest).days
        if age > STALE_AFTER_DAYS:
            findings.append(Finding(WARNING, source,
                                    f"research last checked {latest.isoformat()} "
                                    f"({age} days ago, older than {STALE_AFTER_DAYS} days)."))
    else:
        findings.append(Finding(WARNING, source,
                                "research date unknown: no valid checked date found "
                                "(a review-due date alone does not show when it was checked)."))

    if any(phrase in lower for phrase in NOT_FRESH_PHRASES):
        findings.append(Finding(WARNING, source, "sources were not freshly re-checked; "
                                                 "do not present them as currently verified."))
    return findings


def _first_match(pattern: str, text: str):
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    return match.group(1).strip().rstrip(".") if match else None


def check_region(brand_text: str, industry_text: str, venue_country: str | None = None) -> list:
    """Warn if the artist's target country differs from the venue's/event's country."""
    target = _first_match(r"^\s*[-*]?\s*Goal:.*\bin (?:the )?([A-Z][A-Za-z ]+?)\s*$", brand_text)
    venue = venue_country or _first_match(
        r"^\s*[-*]?\s*Country(?:, original)?:\s*([A-Za-z ]+)$", industry_text)
    if target and venue and target.lower() != venue.lower():
        return [Finding(WARNING, "region",
                        f"artist targets {target}, venue is in {venue}. Only continue if the "
                        "brief explicitly allows this exception.")]
    return []


def check_event(event: dict, today: date) -> list:
    """Event checks: past dates block an announcement, demo data must be labelled."""
    findings = []
    event_date = _to_date(event.get("date", ""))
    if event_date and event_date < today:
        findings.append(Finding(BLOCKING, "event",
                                f"event date {event_date.isoformat()} is in the past – "
                                "it cannot be announced."))
    if event.get("data_status", "").strip().lower() in {"demo", "fictional", "test"}:
        findings.append(Finding(WARNING, "event", "demo/fictional event – the output must be "
                                                  "labelled as a coursework example."))
    return findings


def run_monitor(content_format: str, brand_text: str, industry_text: str = "",
                event: dict | None = None, today: date | None = None) -> list:
    """Run all checks and return a list of Findings (blocking ones first)."""
    today = today or date.today()
    findings = find_missing_facts(brand_text, "brand pack")
    if industry_text.strip():
        findings += find_missing_facts(industry_text, "industry pack")
        findings += check_research_dates(industry_text, "industry pack", today)
    # Region: for an event announcement the event's own country counts.
    event_country = (event or {}).get("country")
    if event_country or industry_text.strip():
        findings += check_region(brand_text, industry_text, event_country)
    if event:
        findings += check_event(event, today)
    return sorted(findings, key=lambda f: f.level != BLOCKING)


def has_blocking(findings: list) -> bool:
    return any(f.level == BLOCKING for f in findings)


def warnings_for_brief(findings: list) -> str:
    """Format warnings as a labelled brief section so the model keeps them in review notes."""
    warnings = [f for f in findings if f.level == WARNING]
    if not warnings:
        return ""
    lines = ["MONITOR WARNINGS (checked before generation; keep relevant ones in REVIEW NOTES, "
             "do not present these facts as confirmed):"]
    lines += [f"- {f.source}: {f.message}" for f in warnings]
    return "\n".join(lines)
