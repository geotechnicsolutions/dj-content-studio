"""
stub_generator.py
-----------------
Offline placeholder for Angello's src.llm_generator.generate_pitch().

Same signature and same output format (SUBJECT / EMAIL / REVIEW NOTES),
but NO API call and no cost. Used only when you run the CLI with --stub,
e.g. to test the review/save flow without API keys.
"""


def generate_pitch(brand_context: str, industry_context: str, brief: str) -> str:
    """Return a fake draft in the same text format as the real generator."""
    return (
        "SUBJECT: Booking enquiry – [DJ name] for [venue]\n\n"
        "EMAIL:\n"
        "Hi [booker name],\n\n"
        "This is a STUB draft created without calling any AI model.\n"
        f"Brief used: {brief}\n\n"
        "Best,\n[DJ name]\n\n"
        "REVIEW NOTES:\n"
        "- (stub) No sources – real generator not used.\n"
        "- (stub) Fee, availability and booker name not checked."
    )
