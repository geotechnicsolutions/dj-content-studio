"""
main.py
-------
Command-line interface for DJ Content Studio (Moritz's part).

Pipeline (small versions of the brief's stages):
    1. Document  – load the brand pack, the industry pack and (optionally) an event file
    2. Monitor   – flag missing facts, overdue/unknown research, region mismatch (warnings)
                   and stop on blocking problems such as a past event date
    3. Brief     – collect a short brief, show the full brief (incl. event details and
                   monitor warnings) and let the user edit it BEFORE the API call
    3b. Generate – call generate_content() (Angello) for the chosen format
    4. Review    – strict format check per content type, then human review
    5. Iterate   – optional feedback ("shorter", "warmer") -> regenerate -> check -> review
    6. Export    – save ONLY the exact approved text locally (never published or sent)

Formats: email | bio | instagram | reel

Examples (from the project root):
    python -m src.main --format email --brand knowledge/brand/dj_profile.md \
        --industry knowledge/industry/france_tudo_bem.md --brief "Ask about a future edition"
    python -m src.main --format bio --brand knowledge/brand/dj_profile.md
    python -m src.main --format instagram --brand knowledge/brand/dj_profile.md \
        --industry knowledge/industry/france_tudo_bem.md --event events/my_gig.md
    python -m src.main --format reel --brand knowledge/brand/dj_profile.md

Add --stub to test without calling OpenAI/Cohere.
"""

import argparse
import json
import re
import sys
import uuid
from datetime import date, datetime
from pathlib import Path

from src.document_processor import KnowledgeLoadError, load_knowledge
from src.monitor import has_blocking, run_monitor, warnings_for_brief

FORMATS = ("email", "bio", "instagram", "reel")
DEFAULT_OUTPUT_DIR = Path("outputs/approved")
MAX_REVISIONS = 5

DEFAULT_BRIEFS = {
    "email": "Write a short booking email in English introducing the DJ to the venue.",
    "bio": "Write a short artist bio in English.",
    "instagram": "Write an Instagram caption in English announcing the confirmed event.",
    "reel": "Plan a short Instagram Reel in English that introduces the DJ's sound.",
}

# The headings each prompt template requires, in exactly this order.
FORMAT_HEADINGS = {
    "email": ["SUBJECT:", "EMAIL:", "REVIEW NOTES:"],
    "bio": ["BIO:", "REVIEW NOTES:"],
    "instagram": ["CAPTION:", "REVIEW NOTES:"],
    "reel": ["STATUS:", "CONCEPT:", "SHOT PLAN:", "AUDIO:", "CAPTION:",
             "GENERATION PROMPTS:", "REVIEW NOTES:"],
}

# Project limits agreed with Angello.
BIO_MAX_WORDS = 150
CAPTION_MAX_CHARS = 1500

# Formats that need venue/industry research (mirrors the generator's rule).
NEEDS_INDUSTRY = {"email", "instagram"}
# Formats that may use an event file; instagram (v1: gig announcements) requires it.
EVENT_ALLOWED = {"instagram", "reel"}
EVENT_REQUIRED = {"instagram"}
# Required in every --event file (gig announcement). Values must be explicit.
EVENT_REQUIRED_FIELDS = ("date", "venue", "city", "confirmed",
                         "artist_participation_confirmed", "announcement_approved")
# Fields that must literally say "yes" – nothing is inferred from other fields.
EVENT_YES_FIELDS = ("confirmed", "artist_participation_confirmed", "announcement_approved")
# Confirmation/status fields may appear only once (duplicates are rejected, never resolved).
EVENT_SINGLE_FIELDS = EVENT_YES_FIELDS + ("data_status", "approval_scope")
# Values that mean "we don't actually know" and are rejected for required fields.
PLACEHOLDER_VALUES = {
    "", "-", "?", "n/a", "na", "none", "null", "unknown", "tbd", "tba", "tbc",
    "not provided", "not known", "not confirmed", "pending", "to be confirmed",
    "to be announced", "to be decided", "placeholder",
}


# --------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------
class DraftFormatError(Exception):
    """The generator output is not an approvable draft (wrong format, empty, too long, refusal)."""


class DraftBlockedError(DraftFormatError):
    """A reel brief with STATUS: BLOCKED. It is shown, but can never be approved."""


class EventValidationError(Exception):
    """The --event file is missing required, confirmed event details."""


# --------------------------------------------------------------------------
# Generator
# --------------------------------------------------------------------------
def get_generator(use_stub: bool):
    """Return the generate_content function to use, plus a short name for logging.

    The real generator lives in src/llm_generator.py (Angello). We import it only
    here, so that `--stub` works even if the OpenAI or Cohere packages are missing.
    """
    if use_stub:
        from src.stub_generator import generate_content
        return generate_content, "stub_generator"
    from src.llm_generator import generate_content
    return generate_content, "llm_generator"


# --------------------------------------------------------------------------
# Event file (Document stage)
# --------------------------------------------------------------------------
def is_placeholder(value: str) -> bool:
    """True if a value is empty or a placeholder like 'Not provided', 'TBD' or '[date]'."""
    clean = value.strip().strip(".").strip().lower()
    return clean in PLACEHOLDER_VALUES or (clean.startswith("[") and clean.endswith("]"))


def read_event_fields(text: str) -> dict:
    """Collect every `key: value` line. Returns {key: [all values found]}.

    Accepts "key: value", "- key: value" and "**key:** value". Headings and
    prose lines without a key are ignored.
    """
    fields = {}
    for line in text.splitlines():
        clean = line.strip().lstrip("-* ").replace("**", "")
        match = re.match(r"^([A-Za-z][A-Za-z _-]*):\s*(.*)$", clean)
        if match:
            key = match.group(1).strip().lower().replace(" ", "_").replace("-", "_")
            fields.setdefault(key, []).append(match.group(2).strip())
    return fields


def load_event(path) -> dict:
    """Load and strictly validate an event Markdown file (gig announcement).

    Required, explicitly stated (nothing is inferred from another field):
        date: 2027-01-16                      (real ISO date YYYY-MM-DD)
        venue: Ember Room
        city: Amsterdam
        confirmed: yes
        artist_participation_confirmed: yes
        announcement_approved: yes
    Optional but preserved in the brief: data_status (e.g. demo), approval_scope, ...

    These values record the USER's confirmation; they are not independent verification.
    Raises EventValidationError with all problems found.
    """
    try:
        text = load_knowledge(path)
    except KnowledgeLoadError as error:
        raise EventValidationError(str(error))

    raw = read_event_fields(text)
    problems = []

    # Step 1: confirmation/status fields must appear exactly once; required facts
    # must not appear twice with different values. We never pick one silently.
    for key, values in raw.items():
        distinct = {v.strip().lower() for v in values}
        if key in EVENT_SINGLE_FIELDS and len(values) > 1:
            kind = "contradictory values" if len(distinct) > 1 else "a duplicate entry"
            problems.append(f"'{key}' has {kind} ({', '.join(values)}).")
        elif key in EVENT_REQUIRED_FIELDS and len(distinct) > 1:
            problems.append(f"'{key}' has contradictory values ({', '.join(values)}).")

    fields = {key: values[0] for key, values in raw.items()}

    # Step 2: required fields must be present and not a placeholder.
    missing = [k for k in EVENT_REQUIRED_FIELDS if k not in fields]
    placeholders = [k for k in EVENT_REQUIRED_FIELDS
                    if k in fields and is_placeholder(fields[k])]
    if missing:
        problems.append(f"Event file is missing: {', '.join(missing)}.")
    if placeholders:
        problems.append("Placeholder values in required fields: "
                        + ", ".join(f"{k} = '{fields[k]}'" for k in placeholders) + ".")

    # Step 3: yes-fields must literally say "yes".
    for key in EVENT_YES_FIELDS:
        if key in fields and not is_placeholder(fields[key]) \
                and fields[key].strip().lower() != "yes":
            problems.append(f"'{key}' must be 'yes' (found '{fields[key]}').")

    # Step 4: the date must be a real ISO date (YYYY-MM-DD).
    if "date" in fields and not is_placeholder(fields["date"]):
        value = fields["date"].strip()
        valid = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value))
        if valid:
            try:
                date.fromisoformat(value)
            except ValueError:
                valid = False
        if not valid:
            problems.append(f"Event date '{value}' is not a valid ISO date (YYYY-MM-DD).")

    if problems:
        raise EventValidationError(" ".join(problems))
    return fields


def event_brief_section(event: dict) -> str:
    """Format validated event details as a clearly labelled section of the brief.

    Every value is copied from the event file as stated – nothing is inferred.
    Demo status and approval scope are preserved explicitly.
    """
    lines = [
        "EVENT DETAILS (from the --event file, validated by the CLI; values as stated "
        "by the user, not independently verified):",
        f"- Date: {event['date']}",
        f"- Venue: {event['venue']}",
        f"- City: {event['city']}",
        f"- Confirmed: {event['confirmed']}",
        f"- Artist participation confirmed: {event['artist_participation_confirmed']}",
        f"- Announcement approved: {event['announcement_approved']}",
    ]
    if "data_status" in event:
        lines.append(f"- Data status: {event['data_status']}")
    if "approval_scope" in event:
        lines.append(f"- Approval scope: {event['approval_scope']}")
    if event.get("data_status", "").strip().lower() in {"demo", "fictional", "test"}:
        lines.append("- IMPORTANT: this is a DEMO/FICTIONAL event. Any announcement must be "
                     "clearly labelled as a fictional coursework example.")
    shown = set(EVENT_REQUIRED_FIELDS) | {"data_status", "approval_scope"}
    for key, value in event.items():
        if key not in shown and value:
            lines.append(f"- {key.replace('_', ' ').capitalize()}: {value}")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Output parsing / validation (Review stage)
# --------------------------------------------------------------------------
def find_heading(text: str, heading: str) -> list:
    """Return the start positions of all lines that begin with `heading`."""
    pattern = re.compile(r"^[ \t]*" + re.escape(heading), re.IGNORECASE | re.MULTILINE)
    return [match.start() for match in pattern.finditer(text)]


def split_sections(text: str, headings: list) -> dict:
    """Strictly split `text` into sections. Every heading exactly once, in order."""
    text = (text or "").strip()
    if not text:
        raise DraftFormatError("The generator returned an empty response.")

    positions = []
    for heading in headings:
        found = find_heading(text, heading)
        if not found:
            raise DraftFormatError(f"Missing heading '{heading}'. "
                                   "The model may have refused or explained a mismatch.")
        if len(found) > 1:
            raise DraftFormatError(f"Heading '{heading}' appears more than once.")
        positions.append(found[0])

    if positions != sorted(positions):
        raise DraftFormatError("Headings are in the wrong order (expected "
                               + ", then ".join(h.rstrip(":") for h in headings) + ").")

    sections = {}
    ends = positions[1:] + [len(text)]
    for heading, start, end in zip(headings, positions, ends):
        sections[heading] = text[start:end].strip()[len(heading):].strip()
    return sections


def parse_draft(text: str) -> dict:
    """Email: strict SUBJECT -> EMAIL -> REVIEW NOTES check (kept for compatibility)."""
    sections = split_sections(text, FORMAT_HEADINGS["email"])
    subject, body = sections["SUBJECT:"], sections["EMAIL:"]
    if not subject:
        raise DraftFormatError("The subject is empty.")
    if "\n" in subject:
        raise DraftFormatError("The subject must be a single line.")
    if not body:
        raise DraftFormatError("The email body is empty.")
    return {
        "subject": subject,
        "body": body,
        "email": f"Subject: {subject}\n\n{body}",
        "notes": sections["REVIEW NOTES:"],
    }


def parse_output(text: str, content_format: str) -> dict:
    """Validate the generator output for one format.

    Returns {"export": exact text to save, "notes": review notes, "extra": dict}.
    Raises DraftFormatError (or DraftBlockedError) if it can't be approved.
    """
    if content_format == "email":
        draft = parse_draft(text)
        return {"export": draft["email"], "notes": draft["notes"],
                "extra": {"subject": draft["subject"]}}

    sections = split_sections(text, FORMAT_HEADINGS[content_format])
    notes = sections["REVIEW NOTES:"]

    if content_format == "bio":
        bio = sections["BIO:"]
        if not bio:
            raise DraftFormatError("The bio is empty (essential identity information "
                                   "may be unresolved, see review notes).")
        words = len(bio.split())
        if words > BIO_MAX_WORDS:
            raise DraftFormatError(f"The bio has {words} words (maximum {BIO_MAX_WORDS}).")
        return {"export": bio, "notes": notes, "extra": {"words": words}}

    if content_format == "instagram":
        caption = sections["CAPTION:"]
        if not caption:
            raise DraftFormatError("The caption is empty (required event facts may be "
                                   "unresolved, see review notes).")
        if len(caption) > CAPTION_MAX_CHARS:
            raise DraftFormatError(f"The caption has {len(caption)} characters "
                                   f"(maximum {CAPTION_MAX_CHARS}).")
        return {"export": caption, "notes": notes, "extra": {"characters": len(caption)}}

    # reel
    status = sections["STATUS:"].strip().upper()
    if status.startswith("BLOCKED"):
        raise DraftBlockedError("The reel brief is BLOCKED (essential facts are missing "
                                "or contradictory, see review notes). It cannot be approved.")
    if not status.startswith("READY FOR REVIEW"):
        raise DraftFormatError(f"Unknown reel STATUS '{sections['STATUS:']}' "
                               "(expected READY FOR REVIEW or BLOCKED).")
    for heading in ("CONCEPT:", "SHOT PLAN:", "AUDIO:", "CAPTION:", "GENERATION PROMPTS:"):
        if not sections[heading]:
            raise DraftFormatError(f"The reel section {heading.rstrip(':')} is empty.")
    # The export is the production brief without the review notes.
    export = "\n\n".join(f"{h}\n{sections[h]}" for h in FORMAT_HEADINGS["reel"][:-1])
    return {"export": export, "notes": notes, "extra": {"status": "READY FOR REVIEW"}}


# --------------------------------------------------------------------------
# Human review
# --------------------------------------------------------------------------
def show_draft(draft: dict, content_format: str, number: int) -> None:
    """Print the draft for the human reviewer, clearly separated into blocks."""
    line = "=" * 60
    print(f"\n{line}\nDRAFT {number} – {content_format.upper()} "
          f"(this exact text will be exported if approved)\n{line}")
    print(draft["export"])
    if draft["notes"]:
        print(f"\n{'-' * 60}\nREVIEW NOTES (sources + missing info – NOT exported)\n{'-' * 60}")
        print(draft["notes"])
    print(line)


def show_unapprovable(raw_text: str, error: Exception, number: int) -> None:
    """Show output that failed the format check, with the reason."""
    line = "=" * 60
    print(f"\n{line}\nDRAFT {number} – GENERATOR OUTPUT (not approvable)\n{line}")
    print(raw_text)
    print(line)
    print(f"Cannot approve: {error}")


def ask_for_decision(input_func=input, can_approve: bool = True,
                     can_revise: bool = True) -> str:
    """Ask the reviewer what to do. Returns 'approve', 'reject' or 'feedback'.

    Ctrl+C / Ctrl+D count as reject, so nothing is ever saved by accident.
    """
    options = []
    if can_approve:
        options.append("[a]pprove")
    if can_revise:
        options.append("[f]eedback")
    options.append("[r]eject")
    prompt = "What next? " + " / ".join(options) + ": "
    while True:
        try:
            answer = input_func(prompt).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return "reject"
        if can_approve and answer in ("a", "approve"):
            return "approve"
        if can_revise and answer in ("f", "feedback"):
            return "feedback"
        if answer in ("r", "reject", "q", "quit"):
            return "reject"
        print("Please choose one of: " + ", ".join(options))


def ask_for_feedback(input_func=input) -> str:
    """Ask for revision feedback, e.g. 'shorter' or 'warmer'. Empty = cancel."""
    try:
        return input_func("Feedback for the revision (e.g. 'shorter', 'warmer'): ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return ""


# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------
def save_approved(text: str, metadata: dict, output_dir: Path = DEFAULT_OUTPUT_DIR,
                  content_format: str = "email") -> Path:
    """Save the exact approved text locally, plus a metadata file next to it.

    Filenames: timestamp + short UUID, created in "x" mode so nothing is overwritten.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base_name = f"{stamp}_{uuid.uuid4().hex[:8]}_approved_{content_format}"
    text_path = output_dir / f"{base_name}.md"
    meta_path = output_dir / f"{base_name}.meta.json"
    with open(text_path, "x", encoding="utf-8") as file:
        file.write(text)
    with open(meta_path, "x", encoding="utf-8") as file:
        file.write(json.dumps(metadata, indent=2, ensure_ascii=False))
    return text_path


# --------------------------------------------------------------------------
# Monitor + brief review
# --------------------------------------------------------------------------
def show_monitor(findings: list) -> None:
    """Print monitor findings (blocking problems and warnings)."""
    line = "-" * 60
    print(f"\n{line}\nMONITOR (checked before generation)\n{line}")
    if not findings:
        print("No problems found.")
    for finding in findings:
        print(f"- {finding}")
    print(line)


def build_full_brief(brief: str, event: dict | None, findings: list) -> str:
    """User brief + validated event section + monitor warnings (fixed, not editable)."""
    parts = [brief]
    if event:
        parts.append(event_brief_section(event))
    warnings = warnings_for_brief(findings)
    if warnings:
        parts.append(warnings)
    return "\n\n".join(parts)


def review_brief(brief: str, event: dict | None, findings: list, input_func=input):
    """Show the full brief and let the user continue, edit the instruction, or quit.

    Only the user's own instruction can be edited. Event details and monitor
    warnings stay fixed, so validated facts can't be changed by accident.
    Returns (brief, edited) or (None, edited) if the user quits.
    """
    edited = False
    while True:
        line = "=" * 60
        print(f"\n{line}\nBRIEF TO BE SENT (review before the API call)\n{line}")
        print(build_full_brief(brief, event, findings))
        print(line)
        try:
            answer = input_func("Brief OK? [c]ontinue / [e]dit instruction / [q]uit: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return None, edited
        if answer in ("c", "continue", ""):
            return brief, edited
        if answer in ("q", "quit"):
            return None, edited
        if answer in ("e", "edit"):
            try:
                new_brief = input_func("New instruction (event details and warnings stay): ").strip()
            except (EOFError, KeyboardInterrupt):
                new_brief = ""
            if new_brief:
                brief, edited = new_brief, True
            else:
                print("Empty instruction – keeping the previous one.")
            continue
        print("Please type 'c', 'e' or 'q'.")


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def parse_args(argv=None) -> argparse.Namespace:
    """Define the command-line options."""
    parser = argparse.ArgumentParser(description="Generate and review DJ content.")
    parser.add_argument("--format", choices=FORMATS, default="email", dest="content_format",
                        help="Content type (default: email)")
    parser.add_argument("--brand", required=True, help="Path to the DJ brand Markdown pack")
    parser.add_argument("--industry", default=None,
                        help="Path to the venue/industry pack (required for email and instagram)")
    parser.add_argument("--event", default=None,
                        help="Event Markdown file (date, venue, city, confirmed, "
                             "artist_participation_confirmed, announcement_approved; "
                             "required for instagram, optional for reel)")
    parser.add_argument("--brief", default=None, help="Short instruction (optional)")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUTPUT_DIR),
                        help="Where approved exports are saved")
    parser.add_argument("--stub", action="store_true",
                        help="Use the offline stub instead of the real LLM")
    return parser.parse_args(argv)


def check_inputs(args) -> str | None:
    """Return an error message if the option combination is invalid, else None."""
    fmt = args.content_format
    if fmt in NEEDS_INDUSTRY and not args.industry:
        return f"--industry is required for --format {fmt}."
    if args.event and fmt not in EVENT_ALLOWED:
        return f"--event is only used for instagram and reel, not {fmt}."
    if fmt in EVENT_REQUIRED and not args.event:
        return ("--format instagram supports gig announcements only and requires "
                "--event <file.md> (date, venue, city, confirmed: yes, "
                "artist_participation_confirmed: yes, announcement_approved: yes).")
    return None


def main(argv=None, input_func=input) -> int:
    """Run the whole flow. Exit codes: 0 = ok, 1 = error, 2 = nothing approvable."""
    args = parse_args(argv)
    fmt = args.content_format

    problem = check_inputs(args)
    if problem:
        print(f"Error: {problem}", file=sys.stderr)
        return 1

    # 1) Document: load knowledge packs and the event file.
    try:
        brand_context = load_knowledge(args.brand)
        industry_context = load_knowledge(args.industry) if args.industry else ""
    except KnowledgeLoadError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Format:               {fmt}")
    print(f"Loaded brand pack:    {args.brand}")
    print(f"Loaded industry pack: {args.industry or '(none)'}")

    event = None
    if args.event:
        try:
            event = load_event(args.event)
        except EventValidationError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        status = f", data status: {event['data_status']}" if "data_status" in event else ""
        print(f"Validated event:      {event['date']}, {event['venue']}, {event['city']} "
              f"(user-confirmed{status})")

    # 2) Monitor: check the documents before any API call.
    findings = run_monitor(fmt, brand_context, industry_context, event)
    show_monitor(findings)
    if has_blocking(findings):
        print("Stopped by the monitor: fix the blocking problem(s) above. "
              "No API call was made.", file=sys.stderr)
        return 1

    # 3) Brief: from the command line, or ask, or use the default.
    brief = args.brief
    if brief is None:
        try:
            brief = input_func(f"Brief (Enter for default: '{DEFAULT_BRIEFS[fmt]}'): ").strip()
        except (EOFError, KeyboardInterrupt):
            brief = ""
    brief = brief or DEFAULT_BRIEFS[fmt]

    # 3a) Let the user review/edit the brief before the API call.
    brief, brief_edited = review_brief(brief, event, findings, input_func)
    if brief is None:
        print("Cancelled before generation. No API call was made.")
        return 0
    full_brief = build_full_brief(brief, event, findings)

    try:
        generate_content, generator_name = get_generator(args.stub)
    except ImportError as error:
        print(f"Error: could not load the generator ({error}). "
              "Run: pip install -r requirements.txt", file=sys.stderr)
        return 1

    # 4–5) Generate -> check -> review, with an optional revision loop.
    history = []
    previous_draft, feedback = None, None
    number = 1
    while True:
        print(f"Generating draft {number} with {generator_name} ...")
        try:
            raw_text = generate_content(
                brand_context=brand_context,
                industry_context=industry_context,
                brief=full_brief,
                content_format=fmt,
                previous_draft=previous_draft,
                feedback=feedback,
            )
        except Exception as error:  # API down, missing key, empty answer, ...
            print(f"Error: draft generation failed: {error}", file=sys.stderr)
            return 1

        draft, problem = None, None
        try:
            draft = parse_output(raw_text, fmt)
        except DraftFormatError as error:
            problem = error

        if draft:
            show_draft(draft, fmt, number)
        else:
            show_unapprovable(raw_text, problem, number)

        can_revise = number <= MAX_REVISIONS
        decision = ask_for_decision(input_func, can_approve=draft is not None,
                                    can_revise=can_revise)

        if decision == "feedback":
            new_feedback = ask_for_feedback(input_func)
            if not new_feedback:
                print("No feedback given – keeping the current draft for review.")
                decision = ask_for_decision(input_func, can_approve=draft is not None,
                                            can_revise=False)
            else:
                history.append({"draft": number, "feedback": new_feedback,
                                "approvable": draft is not None})
                previous_draft, feedback = raw_text, new_feedback
                number += 1
                print("Revision requested – the new draft needs fresh approval.")
                continue

        if decision != "approve":
            print("Rejected. Nothing was exported.")
            return 0 if draft is not None else 2
        break

    # 6) Export: save the exact approved text (only the latest draft can be approved).
    metadata = {
        "approved": True,
        "approved_at": datetime.now().isoformat(timespec="seconds"),
        "content_format": fmt,
        "approved_draft": number,
        "revision_history": history,
        "brief": brief,
        "brief_edited": brief_edited,
        "monitor_warnings": [str(f) for f in findings],
        "event": event,
        "brand_pack": args.brand,
        "industry_pack": args.industry,
        "generator": generator_name,
        "review_notes": draft["notes"],
        **draft["extra"],
        "export_note": "Local export only – not published or sent.",
    }
    try:
        saved_path = save_approved(draft["export"], metadata, Path(args.out_dir), fmt)
    except OSError as error:
        print(f"Error: could not save the approved draft: {error}", file=sys.stderr)
        return 1
    print(f"Approved {fmt} exported locally to: {saved_path}")
    print("Nothing was published or sent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
