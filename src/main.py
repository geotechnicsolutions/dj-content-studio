"""
main.py
-------
Command-line interface for DJ Content Studio (Moritz's part).

Flow:
    1. Load the brand pack and the industry pack   (load_knowledge)
    2. Collect a short brief from the user
    3. Generate a booking-email draft               (generate_pitch, Angello)
    4. Show the email and the review notes separately (human review)
    5. Approve -> save the EXACT approved email text locally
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
import sys
from datetime import datetime
from pathlib import Path

from src.document_processor import KnowledgeLoadError, load_knowledge

DEFAULT_BRIEF = "Write a short booking email in English introducing the DJ to the venue."
DEFAULT_OUTPUT_DIR = Path("outputs/approved")

# The section headings Angello's prompt asks the model to use.
EMAIL_HEADING = "EMAIL:"
NOTES_HEADING = "REVIEW NOTES:"
SUBJECT_PREFIX = "SUBJECT:"


def get_generator(use_stub: bool):
    """Return the generate_pitch function to use, plus a short name for logging.

    The real generator lives in llm_generator.py (Angello). We import it only
    here, inside the function, so that `--stub` works even if the OpenAI or
    Cohere packages are not installed yet.
    """
    if use_stub:
        from src.stub_generator import generate_pitch
        return generate_pitch, "stub_generator"
    from llm_generator import generate_pitch
    return generate_pitch, "llm_generator"


def split_draft(text: str) -> dict:
    """Split the generator's text into the email part and the review notes.

    Expected format (defined in prompts/booking_email.md):
        SUBJECT: ...
        EMAIL:
        ...
        REVIEW NOTES:
        ...

    The 'email' part = subject line + email body: this is what gets saved.
    The 'notes' part = sources and missing info: shown, but never saved
    inside the email. If the model ignores the format, we keep the whole
    text as the email and warn the reviewer.
    """
    text = text.strip()
    if EMAIL_HEADING not in text or NOTES_HEADING not in text:
        return {"email": text, "notes": "", "format_ok": False}

    before_email, after_email = text.split(EMAIL_HEADING, 1)
    body, notes = after_email.split(NOTES_HEADING, 1)

    # Find the subject line in the part before "EMAIL:".
    subject = ""
    for line in before_email.splitlines():
        if line.strip().upper().startswith(SUBJECT_PREFIX):
            subject = line.strip()[len(SUBJECT_PREFIX):].strip()

    email = (f"Subject: {subject}\n\n" if subject else "") + body.strip()
    return {"email": email, "notes": notes.strip(), "format_ok": True}


def show_draft(draft: dict) -> None:
    """Print the draft for the human reviewer, clearly separated into blocks."""
    line = "=" * 60
    print(f"\n{line}\nDRAFT EMAIL (this exact text will be saved if approved)\n{line}")
    print(draft["email"])
    if draft["notes"]:
        print(f"\n{'-' * 60}\nREVIEW NOTES (sources + missing info – NOT part of the email)\n{'-' * 60}")
        print(draft["notes"])
    if not draft["format_ok"]:
        print("\nWarning: the draft did not follow the SUBJECT/EMAIL/REVIEW NOTES format.")
        print("The whole text would be saved. Check it carefully.")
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
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    email_path = output_dir / f"{stamp}_approved_email.md"
    meta_path = output_dir / f"{stamp}_approved_email.meta.json"

    # The email file contains ONLY the approved text – exactly what was shown.
    email_path.write_text(email_text, encoding="utf-8")
    # Everything else (inputs, time, review notes) goes into a separate JSON file.
    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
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
    """Run the whole flow. Returns an exit code (0 = ok, 1 = error)."""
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
    draft = split_draft(raw_text)

    # 4) Human review.
    show_draft(draft)
    decision = ask_for_decision(input_func)
    if decision != "approve":
        print("Draft rejected. Nothing was saved as approved.")
        return 0

    # 5) Save the exact approved text.
    metadata = {
        "approved": True,
        "approved_at": datetime.now().isoformat(timespec="seconds"),
        "brief": brief,
        "brand_pack": args.brand,
        "industry_pack": args.industry,
        "generator": generator_name,
        "review_notes": draft["notes"],
        "format_ok": draft["format_ok"],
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
