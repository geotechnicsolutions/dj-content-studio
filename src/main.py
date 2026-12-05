"""
main.py
-------
Command-line interface for DJ Content Studio (Moritz's part).

Flow:
    1. Load the brand pack and the industry pack   (load_knowledge)
    2. Collect a short brief from the user
    3. Generate a booking-email draft               (generate_pitch, Angello)
    4. Check the format strictly; malformed output / refusals cannot be approved
    5. Show the email and the review notes separately (human review)
    6. Approve -> save the EXACT approved email text locally
       Reject / quit -> nothing is saved as approved
Nothing is ever sent or published.

Usage (from the project root):
    python -m src.main --brand knowledge/brand/dj_profile.md \
                       --industry knowledge/industry/venue_profile.md \
                       --brief "Ask for a warm-up slot in March"

Add --stub to test the flow without calling OpenAI/Cohere.
"""

import argparse
import json
import re
import sys
import uuid
from datetime import datetime
from pathlib import Path

from src.document_processor import KnowledgeLoadError, load_knowledge

DEFAULT_BRIEF = "Write a short booking email in English introducing the DJ to the venue."
DEFAULT_OUTPUT_DIR = Path("outputs/approved")

def get_generator(use_stub: bool):
    """Return the generate_pitch function to use, plus a short name for logging.

    The real generator lives in src/llm_generator.py (Angello). We import it only
    here, inside the function, so that `--stub` works even if the OpenAI or
    Cohere packages are not installed yet.
    """
    if use_stub:
        from src.stub_generator import generate_pitch
        return generate_pitch, "stub_generator"
    from src.llm_generator import generate_pitch
    return generate_pitch, "llm_generator"


# The three headings Angello's prompt (prompts/booking_email.md) requires,
# in exactly this order. Each must start a line, e.g. "SUBJECT: ...".
HEADINGS = ["SUBJECT:", "EMAIL:", "REVIEW NOTES:"]


class DraftFormatError(Exception):
    """Raised when the generator's output is not an approvable email.

    Typical reasons: a heading is missing, the headings are in the wrong
    order, the subject or email body is empty, or the model explained why
    the venue does not fit instead of writing an email (refusal/mismatch).
    """


def find_heading(text: str, heading: str) -> list:
    """Return the start positions of all lines that begin with `heading`."""
    pattern = re.compile(r"^[ \t]*" + re.escape(heading), re.IGNORECASE | re.MULTILINE)
    return [match.start() for match in pattern.finditer(text)]


def parse_draft(text: str) -> dict:
    """Strictly split the generator's text into subject, email body and notes.

    Expected format:
        SUBJECT: <subject>
        EMAIL:
        <email body>
        REVIEW NOTES:
        <notes>

    Returns {"subject", "body", "email", "notes"} where "email" is the exact
    text that will be saved (subject line + body).
    Raises DraftFormatError with a clear reason if anything is wrong –
    then the draft can NOT be approved or saved.
    """
    text = (text or "").strip()
    if not text:
        raise DraftFormatError("The generator returned an empty response.")

    # Step 1: every heading must appear exactly once.
    positions = {}
    for heading in HEADINGS:
        found = find_heading(text, heading)
        if not found:
            raise DraftFormatError(f"Missing heading '{heading}'. "
                                   "The model may have refused or explained a venue mismatch.")
        if len(found) > 1:
            raise DraftFormatError(f"Heading '{heading}' appears more than once.")
        positions[heading] = found[0]

    # Step 2: the headings must be in the order SUBJECT -> EMAIL -> REVIEW NOTES.
    subject_pos, email_pos, notes_pos = (positions[h] for h in HEADINGS)
    if not (subject_pos < email_pos < notes_pos):
        raise DraftFormatError("Headings are in the wrong order "
                               "(expected SUBJECT, then EMAIL, then REVIEW NOTES).")

    # Step 3: cut the text into its three parts (without the heading words).
    def section(start: int, heading: str, end: int) -> str:
        return text[start:end].strip()[len(heading):].strip()

    subject = section(subject_pos, "SUBJECT:", email_pos)
    body = section(email_pos, "EMAIL:", notes_pos)
    notes = section(notes_pos, "REVIEW NOTES:", len(text))

    # Step 4: subject and body must not be empty; the subject must be one line.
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
        "notes": notes,
    }


def show_draft(draft: dict) -> None:
    """Print the draft for the human reviewer, clearly separated into blocks."""
    line = "=" * 60
    print(f"\n{line}\nDRAFT EMAIL (this exact text will be saved if approved)\n{line}")
    print(draft["email"])
    if draft["notes"]:
        print(f"\n{'-' * 60}\nREVIEW NOTES (sources + missing info – NOT part of the email)\n{'-' * 60}")
        print(draft["notes"])
    print(line)


def ask_for_decision(input_func=input) -> str:
    """Ask the reviewer to approve or reject. Returns 'approve' or 'reject'.

    input_func is a parameter so tests can simulate typing without a keyboard.
    Ctrl+C / Ctrl+D count as reject, so nothing is ever saved by accident.
    """
    while True:
        try:
            answer = input_func("Approve this draft? [a]pprove / [r]eject: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return "reject"
        if answer in ("a", "approve"):
            return "approve"
        if answer in ("r", "reject", "q", "quit"):
            return "reject"
        print("Please type 'a' to approve or 'r' to reject.")


def save_approved(email_text: str, metadata: dict, output_dir: Path = DEFAULT_OUTPUT_DIR) -> Path:
    """Save the exact approved email text, plus a small metadata file next to it.

    Returns the path of the saved email file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    # Timestamp (readable, sortable) + short random UUID part (unique),
    # so two saves within the same second can never get the same name.
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    unique_id = uuid.uuid4().hex[:8]
    base_name = f"{stamp}_{unique_id}_approved_email"
    email_path = output_dir / f"{base_name}.md"
    meta_path = output_dir / f"{base_name}.meta.json"

    # Mode "x" = create a NEW file and fail if it already exists: never overwrite.
    # The email file contains ONLY the approved text – exactly what was shown.
    with open(email_path, "x", encoding="utf-8") as file:
        file.write(email_text)
    # Everything else (inputs, time, review notes) goes into a separate JSON file.
    with open(meta_path, "x", encoding="utf-8") as file:
        file.write(json.dumps(metadata, indent=2, ensure_ascii=False))
    return email_path


def parse_args(argv=None) -> argparse.Namespace:
    """Define the command-line options."""
    parser = argparse.ArgumentParser(description="Generate and review a DJ booking email.")
    parser.add_argument("--brand", required=True, help="Path to the DJ brand Markdown pack")
    parser.add_argument("--industry", required=True, help="Path to the venue/industry Markdown pack")
    parser.add_argument("--brief", default=None, help="Short instruction for this email (optional)")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUTPUT_DIR), help="Where approved drafts are saved")
    parser.add_argument("--stub", action="store_true", help="Use the offline stub instead of the real LLM")
    return parser.parse_args(argv)


def main(argv=None, input_func=input) -> int:
    """Run the whole flow. Returns an exit code (0 = ok, 1 = error, 2 = output not approvable)."""
    args = parse_args(argv)

    # 1) Load both knowledge packs.
    try:
        brand_context = load_knowledge(args.brand)
        industry_context = load_knowledge(args.industry)
    except KnowledgeLoadError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Loaded brand pack:    {args.brand}")
    print(f"Loaded industry pack: {args.industry}")

    # 2) Get the brief: from the command line, or ask, or use the default.
    brief = args.brief
    if brief is None:
        try:
            brief = input_func(f"Brief (Enter for default: '{DEFAULT_BRIEF}'): ").strip()
        except (EOFError, KeyboardInterrupt):
            brief = ""
    brief = brief or DEFAULT_BRIEF

    # 3) Generate the draft.
    try:
        generate_pitch, generator_name = get_generator(args.stub)
    except ImportError as error:
        print(f"Error: could not load the generator ({error}). "
              "Run: pip install -r requirements.txt", file=sys.stderr)
        return 1
    print(f"Generating draft with {generator_name} ...")
    try:
        raw_text = generate_pitch(brand_context, industry_context, brief)
    except Exception as error:  # API down, missing key, empty answer, ...
        print(f"Error: draft generation failed: {error}", file=sys.stderr)
        return 1
    # 4) Check the format. A malformed answer or a refusal/mismatch explanation
    #    is shown for information, but it can NOT be approved or saved.
    try:
        draft = parse_draft(raw_text)
    except DraftFormatError as error:
        print("\n" + "=" * 60)
        print("GENERATOR OUTPUT (not an approvable email)")
        print("=" * 60)
        print(raw_text)
        print("=" * 60)
        print(f"Cannot approve: {error}")
        print("Nothing was saved. Adjust the brief or knowledge packs and try again.")
        return 2

    # 5) Human review.
    show_draft(draft)
    decision = ask_for_decision(input_func)
    if decision != "approve":
        print("Draft rejected. Nothing was saved as approved.")
        return 0

    # 6) Save the exact approved text.
    metadata = {
        "approved": True,
        "approved_at": datetime.now().isoformat(timespec="seconds"),
        "brief": brief,
        "brand_pack": args.brand,
        "industry_pack": args.industry,
        "generator": generator_name,
        "subject": draft["subject"],
        "review_notes": draft["notes"],
    }
    try:
        saved_path = save_approved(draft["email"], metadata, Path(args.out_dir))
    except OSError as error:
        print(f"Error: could not save the approved draft: {error}", file=sys.stderr)
        return 1
    print(f"Approved draft saved to: {saved_path}")
    print("Nothing was sent – copy the text yourself when you are ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
