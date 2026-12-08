"""
stub_generator.py
-----------------
Offline placeholder for Angello's src.llm_generator.generate_content().

Same signature and the same output format per content type, but NO API
call and no cost. Used only when you run the CLI with --stub, e.g. to test
the review/save flow and the revision loop without API keys.
"""

STUB_OUTPUTS = {
    "email": (
        "SUBJECT: Booking enquiry – [DJ name] for [venue]\n\n"
        "EMAIL:\n"
        "Hi [booker name],\n\n"
        "This is a STUB draft created without calling any AI model.\n"
        "Brief used: {brief}\n\n"
        "Best,\n[DJ name]\n\n"
        "REVIEW NOTES:\n"
        "- (stub) No sources – real generator not used.\n"
        "- (stub) Fee, availability and booker name not checked."
    ),
    "bio": (
        "BIO:\n"
        "[DJ name] is a STUB biography created without calling any AI model.\n"
        "Brief used: {brief}\n\n"
        "REVIEW NOTES:\n"
        "- (stub) Real generator not used."
    ),
    "instagram": (
        "CAPTION:\n"
        "STUB caption – no AI model called. Brief used: {brief}\n\n"
        "REVIEW NOTES:\n"
        "- (stub) Event details taken from the validated event file."
    ),
    "reel": (
        "STATUS:\nREADY FOR REVIEW\n\n"
        "CONCEPT:\nSTUB concept – no AI model called. Brief used: {brief}\n\n"
        "SHOT PLAN:\n| 0–3 s | (stub) opening shot | cut | text | to create |\n\n"
        "AUDIO:\n(stub) Describe the desired sound.\n\n"
        "CAPTION:\n(stub) Suggested caption.\n\n"
        "GENERATION PROMPTS:\nNo generation needed\n\n"
        "REVIEW NOTES:\n- (stub) Real generator not used."
    ),
}


def generate_content(
    brand_context: str,
    industry_context: str,
    brief: str,
    content_format: str = "email",
    previous_draft: str | None = None,
    feedback: str | None = None,
) -> str:
    """Return a fake draft in the same text format as the real generator."""
    if content_format not in STUB_OUTPUTS:
        raise ValueError("Unknown content format. Choose email, bio, instagram or reel.")
    text = STUB_OUTPUTS[content_format].format(brief=brief)
    if feedback:
        # Mark the revision visibly so the revision loop can be tested offline.
        text = text.replace("STUB", f"REVISED STUB (feedback: {feedback})", 1)
    return text


def generate_pitch(brand_context: str, industry_context: str, brief: str) -> str:
    """Email wrapper, kept for compatibility."""
    return generate_content(brand_context, industry_context, brief, "email")
