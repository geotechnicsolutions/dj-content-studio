import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from uuid import uuid4

from src import config  # noqa: F401 — Loads root .env


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def generate_voice_message(
    text: str,
    *,
    approved: bool = False,
    dry_run: bool = True,
) -> dict:
    """Prepare a speech request, or generate a local MP3 when enabled."""
    script = text.strip()

    if not script:
        raise ValueError("Voice-message text is required.")

    if len(script) > 2000:
        raise ValueError("Keep voice-message scripts under 2,000 characters.")

    model = os.getenv("ELEVENLABS_MODEL_ID", "eleven_v4").strip()
    if not model:
        raise ValueError("ELEVENLABS_MODEL_ID is empty.")

    # Stops here by default: no credentials or network required.
    if dry_run:
        return {
            "status": "dry_run",
            "provider": "elevenlabs",
            "model": model,
            "characters": len(script),
            "script_approved": approved,
            "api_called": False,
            "audio_path": None,
        }

    if not approved:
        raise ValueError("Approve the exact script before generating audio.")

    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "").strip()

    if not api_key or not voice_id:
        raise ValueError("ElevenLabs API key and voice ID are required.")

    output_dir = PROJECT_ROOT / "outputs" / "audio"
    output_dir.mkdir(parents=True, exist_ok=True)

    url = (
        "https://api.elevenlabs.io/v1/text-to-speech/"
        f"{quote(voice_id, safe='')}?output_format=mp3_44100_128"
    )

    request = Request(
        url,
        data=json.dumps({
            "text": script,
            "model_id": model,
        }).encode("utf-8"),
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )

    try:
        # No automatic retries: avoid duplicate paid requests.
        with urlopen(request, timeout=60) as response:
            content_type = response.headers.get_content_type()
            audio = response.read()
    except HTTPError as error:
        raise RuntimeError(
            f"ElevenLabs returned HTTP {error.code}; no audio saved."
        ) from None
    except (URLError, TimeoutError):
        raise RuntimeError(
            "ElevenLabs connection failed. Check before retrying; "
            "the request may have been processed."
        ) from None

    if not audio or not content_type.startswith("audio/"):
        raise RuntimeError("ElevenLabs did not return valid audio content.")

    output_path = output_dir / f"{uuid4().hex}_preview.mp3"
    with output_path.open("xb") as file:
        file.write(audio)

    return {
        "status": "generated_preview",
        "provider": "elevenlabs",
        "model": model,
        "characters": len(script),
        "api_called": True,
        "audio_path": str(output_path),
        "estimated_cost": None,
        "delivery_approved": False,
    }