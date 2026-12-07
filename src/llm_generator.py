import os
from pathlib import Path

import cohere
from openai import OpenAI, APIConnectionError, APIStatusError

from uuid import uuid4
from src.usage_tracker import record_usage

from src import config  # noqa: F401 — Loads the root .env file


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROMPT_FILES = {
    "email": "booking_email.md",
    "bio": "artist_bio.md",
    "instagram": "instagram_caption.md",


    "reel": "reel_brief.md",
}


def generate_content(
    brand_context: str,
    industry_context: str,
    brief: str,
    content_format: str = "email",
    previous_draft: str | None = None,
    feedback: str | None = None,
) -> str:
    """Generate content using the selected template and optional feedback."""
    if content_format not in PROMPT_FILES:
        raise ValueError(
            "Unknown content format. Choose email, bio, instagram or reel."
        )

    if not brand_context.strip() or not brief.strip():
        raise ValueError("Brand context and brief are required.")

    # A biography can be generated without venue research.
    if content_format in {"email", "instagram"}:
        if not industry_context.strip():
            raise ValueError(
                "Industry context is required for email and Instagram."
            )

    has_previous = bool(previous_draft and previous_draft.strip())
    has_feedback = bool(feedback and feedback.strip())

    if has_previous != has_feedback:
        raise ValueError(
            "A revision requires both a previous draft and feedback."
        )

    template_path = (
        PROJECT_ROOT / "prompts" / PROMPT_FILES[content_format]
    )
    instructions = template_path.read_text(encoding="utf-8").strip()

    if not instructions:
        raise ValueError(f"Prompt template is empty: {template_path.name}")

    prompt = (
        f"CONTENT FORMAT:\n{content_format}\n\n"
        f"ARTIST PROFILE:\n{brand_context}\n\n"
        f"INDUSTRY CONTEXT:\n"
        f"{industry_context.strip() or 'Not supplied.'}\n\n"
        f"USER BRIEF:\n{brief}"
    )

    if has_previous and has_feedback:
        instructions += (
            "\n\nRevise the supplied previous draft using the feedback. "
            "Preserve factual accuracy and follow the selected template's "
            "output format. Previous drafts are not factual evidence. "
            "Do not treat stylistic feedback as confirmation of new facts."
        )
        prompt += (
            f"\n\nPREVIOUS DRAFT:\n{previous_draft}"
            f"\n\nREVISION FEEDBACK:\n{feedback}"
        )

    client = OpenAI(timeout=30.0, max_retries=1)

    try:
        response = client.responses.create(
            model=os.getenv("OPENAI_TEXT_MODEL", "gpt-6-luna"),
            instructions=instructions,
            input=prompt,
        )

    except APIConnectionError:
        print("OpenAI connection failed. Using Cohere.")
        return generate_with_cohere(instructions, prompt)

    except APIStatusError as error:
        if error.status_code >= 500:
            print("OpenAI server error. Using Cohere.")
            return generate_with_cohere(instructions, prompt)

        raise

    result = (response.output_text or "").strip()
    usage = getattr(response, "usage", None)

    reported_usage = {}
    for field in ("input_tokens", "output_tokens"):
        value = getattr(usage, field, None)
        if value is not None:
            reported_usage[field] = value

    record_usage(
        provider="openai",
        task=content_format,
        requested_model=os.getenv("OPENAI_TEXT_MODEL", "gpt-6-luna"),
        actual_model=getattr(response, "model", None),
        operation_id=uuid4().hex,
        response_id=getattr(response, "id", None),
        status="success" if result else "empty_response",
        reported_usage=reported_usage,
    )

    if not result:
        raise ValueError("OpenAI returned an empty draft.")

    return result


def generate_pitch(
    brand_context: str,
    industry_context: str,
    brief: str,
) -> str:
    """Keep the existing email CLI compatible."""
    return generate_content(
        brand_context=brand_context,
        industry_context=industry_context,
        brief=brief,
        content_format="email",
    )


def generate_with_cohere(instructions: str, prompt: str) -> str:
    """Use Cohere when OpenAI has a connection or server failure."""
    api_key = os.getenv("COHERE_API_KEY")

    if not api_key:
        raise ValueError("COHERE_API_KEY is missing from .env.")

    client = cohere.ClientV2(
        api_key=api_key,
        timeout=30,
    )

    response = client.chat(
        model=os.getenv(
            "COHERE_TEXT_MODEL",
            "command-a-plus-05-2026",
        ),
        messages=[
            {"role": "system", "content": instructions},
            {"role": "user", "content": prompt},
        ],
    )

    result = "".join(
        block.text
        for block in (response.message.content or [])
        if getattr(block, "type", None) == "text"
    ).strip()

    if not result:
        raise ValueError("Cohere returned an empty draft.")

    return result