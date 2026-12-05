import json
import os
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from openai import OpenAI


ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

# Iedere run krijgt een unieke map.
run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + "_" + uuid4().hex[:8]
output_dir = ROOT / "Examples" / "comparison" / run_id
output_dir.mkdir(parents=True)

brand = (ROOT / "knowledge/brand/dj_profile.md").read_text(
    encoding="utf-8"
)
industry = (ROOT / "knowledge/industry/france_tudo_bem.md").read_text(
    encoding="utf-8"
)
system_instructions = (ROOT / "prompts/booking_email.md").read_text(
    encoding="utf-8"
)

shared = """
Artist: Luna Vale, Amsterdam.
Genres: Afro house and melodic house.
Recipient: Tudo Bem? event-series team, Paris.
Paris is explicitly allowed for this request.
Language: English.
Do not invent achievements, availability, fees or music links.
No current booking opportunity is confirmed.
Return SUBJECT:, EMAIL: and REVIEW NOTES:.
The requested email-body length overrides other length guidance.
"""

cases = {
    "01_introduction": (
        "Write a friendly booking introduction of 80–120 words. "
        "Explain why the artist might suit the programme. "
        "End with one clear question."
    ),
    "02_short": (
        "Write a direct booking introduction of 50–70 words. "
        "Avoid generic praise and repeated requests."
    ),
    "03_warm": (
        "Write a warm, energetic booking introduction of 80–120 words. "
        "Sound approachable without exaggerated enthusiasm or forced jokes."
    ),
}

client = OpenAI(timeout=30.0, max_retries=1)
model = os.getenv("OPENAI_TEXT_MODEL", "gpt-6-luna")

for case_name, task in cases.items():
    brief = shared + "\n" + task

    variants = {
        "generic": {
            "instructions": "Complete the writing task using only supplied facts.",
            "input": brief,
        },
        "contextual": {
            "instructions": system_instructions,
            "input": (
                f"ARTIST PROFILE:\n{brand}\n\n"
                f"VENUE RESEARCH:\n{industry}\n\n"
                f"USER BRIEF:\n{brief}"
            ),
        },
    }

    for variant_name, request in variants.items():
        response = client.responses.create(
            model=model,
            **request,
        )

        text = (response.output_text or "").strip()
        if not text:
            raise ValueError(f"Empty output: {case_name}/{variant_name}")

        prefix = output_dir / f"{case_name}_{variant_name}"
        prefix.with_suffix(".md").write_text(text, encoding="utf-8")

        record = {
            "case": case_name,
            "variant": variant_name,
            "provider": "openai",
            "requested_model": model,
            "returned_model": response.model,
            "response_id": response.id,
            "request": request,
            "usage": response.usage.model_dump() if response.usage else None,
            "settings": "Other generation parameters use API defaults.",
        }
        prefix.with_suffix(".json").write_text(
            json.dumps(record, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        print(f"Saved: {case_name} / {variant_name}")

print(f"\nResults: {output_dir}")