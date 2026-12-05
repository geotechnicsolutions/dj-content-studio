from pathlib import Path # this imports the Path class from the pathlib module, which is used for handling filesystem paths in a more convenient way than using strings.

from openai import OpenAI, APIConnectionError, APIStatusError # this imports the OpenAI client and error classes


from src import config  # noqa: F401  Loads the root .env file
import os     # this for checking environment variables
import cohere #


# This file lives in src/; prompts/ stays in the project root (one level up).
PROJECT_ROOT = Path(__file__).resolve().parent.parent

def generate_pitch(
    brand_context: str,
    industry_context: str,
    brief: str,
) -> str:
    if not all(
        value.strip()
        for value in (brand_context, industry_context, brief)
    ):
        raise ValueError(
            "Brand context, venue context and brief are required."
        )

    instructions = (
        PROJECT_ROOT / "prompts" / "booking_email.md"
    ).read_text(encoding="utf-8")

    prompt = (
        f"ARTIST PROFILE:\n{brand_context}\n\n"
        f"VENUE RESEARCH:\n{industry_context}\n\n"
        f"USER BRIEF:\n{brief}"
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

    result = response.output_text.strip()

    if not result:
        raise ValueError("OpenAI returned an empty draft.")

    return result

def generate_with_cohere(instructions: str, prompt: str) -> str:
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