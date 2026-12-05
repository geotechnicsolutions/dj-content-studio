from unittest.mock import patch

import httpx
from openai import APIConnectionError

from src.llm_generator import generate_pitch


def test_fallback_on_connection_failure():
    request = httpx.Request(
        "POST",
        "https://api.openai.com/v1/responses",
    )

    with patch(
        "src.llm_generator.OpenAI"
    ) as openai_mock, patch(
        "src.llm_generator.generate_with_cohere",
        return_value="Backup draft.",
    ) as cohere_mock:
        openai_mock.return_value.responses.create.side_effect = (
            APIConnectionError(request=request)
        )

        result = generate_pitch(
            "Fictional DJ playing Afro house.",
            "Fictional venue programming Afro house.",
            "Write a short booking email in English.",
        )

    assert result == "Backup draft."
    cohere_mock.assert_called_once()

    instructions, prompt = cohere_mock.call_args.args
    assert instructions.strip()
    assert "Fictional DJ playing Afro house." in prompt
    assert "Fictional venue programming Afro house." in prompt