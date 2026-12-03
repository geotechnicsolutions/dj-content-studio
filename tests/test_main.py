"""Tests for the CLI review/save flow. No real LLM call is made."""

import src.main as cli

GOOD_OUTPUT = (
    "SUBJECT: Booking enquiry\n\n"
    "EMAIL:\nHi Anna,\n\nExact email text.\n\nBest,\nNova\n\n"
    "REVIEW NOTES:\n- Source: venue website\n- Fee unknown"
)


def fake_inputs(*answers):
    """Return a function that 'types' the given answers one after another."""
    answers = list(answers)
    return lambda prompt="": answers.pop(0)


def run(tmp_path, monkeypatch, generator, *answers):
    brand = tmp_path / "brand.md"
    industry = tmp_path / "industry.md"
    brand.write_text("# Brand\nFictional DJ", encoding="utf-8")
    industry.write_text("# Venue\nSourced facts", encoding="utf-8")
    out_dir = tmp_path / "approved"
    # Replace the real generator with our fake one (no API call).
    monkeypatch.setattr(cli, "get_generator", lambda use_stub: (generator, "fake"))
    code = cli.main(
        ["--brand", str(brand), "--industry", str(industry), "--brief", "test", "--out-dir", str(out_dir)],
        input_func=fake_inputs(*answers),
    )
    return code, out_dir


import pytest

REFUSAL_OUTPUT = (
    "I can't write this booking email. FOMO is in a different country than the "
    "DJ's target region, so the venue is a geographic mismatch."
)


def test_parse_draft_separates_email_and_notes():
    draft = cli.parse_draft(GOOD_OUTPUT)
    assert draft["subject"] == "Booking enquiry"
    assert draft["email"] == "Subject: Booking enquiry\n\nHi Anna,\n\nExact email text.\n\nBest,\nNova"
    assert "Fee unknown" in draft["notes"]
    assert "Fee unknown" not in draft["email"]


@pytest.mark.parametrize("bad_output, reason", [
    (REFUSAL_OUTPUT, "Missing heading"),                                        # refusal / mismatch
    ("SUBJECT: Hi\n\nREVIEW NOTES:\n- x", "Missing heading 'EMAIL:'"),         # no EMAIL
    ("SUBJECT: Hi\n\nEMAIL:\nHello", "Missing heading 'REVIEW NOTES:'"),        # no notes
    ("EMAIL:\nHello\n\nREVIEW NOTES:\n- x", "Missing heading 'SUBJECT:'"),     # no subject
    ("EMAIL:\nHello\nSUBJECT: Hi\nREVIEW NOTES:\n- x", "wrong order"),        # reversed
    ("SUBJECT: Hi\nREVIEW NOTES:\n- x\nEMAIL:\nHello", "wrong order"),        # reversed
    ("SUBJECT:\nEMAIL:\nHello\nREVIEW NOTES:\n- x", "subject is empty"),      # empty subject
    ("SUBJECT: Hi\nEMAIL:\n\nREVIEW NOTES:\n- x", "email body is empty"),     # empty body
    ("SUBJECT: Hi\nEMAIL:\nA\nEMAIL:\nB\nREVIEW NOTES:\n- x", "more than once"),
    ("", "empty response"),
])
def test_parse_draft_rejects_malformed_output(bad_output, reason):
    with pytest.raises(cli.DraftFormatError, match=reason):
        cli.parse_draft(bad_output)


def test_refusal_cannot_be_approved_or_saved(tmp_path, monkeypatch):
    # No answers are provided: if the CLI asked for approval, the test would crash.
    code, out_dir = run(tmp_path, monkeypatch, lambda b, i, br: REFUSAL_OUTPUT)
    assert code == 2
    assert not out_dir.exists()


def test_reversed_headings_cannot_be_saved(tmp_path, monkeypatch):
    reversed_output = "EMAIL:\nHello\nSUBJECT: Hi\nREVIEW NOTES:\n- x"
    code, out_dir = run(tmp_path, monkeypatch, lambda b, i, br: reversed_output)
    assert code == 2
    assert not out_dir.exists()


def test_two_saves_in_same_second_get_unique_names(tmp_path):
    first = cli.save_approved("Email A", {"n": 1}, tmp_path)
    second = cli.save_approved("Email B", {"n": 2}, tmp_path)
    assert first != second
    assert first.read_text(encoding="utf-8") == "Email A"
    assert second.read_text(encoding="utf-8") == "Email B"
    assert len(list(tmp_path.glob("*_approved_email.md"))) == 2


def test_approve_saves_exact_email_only(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, lambda b, i, br: GOOD_OUTPUT, "a")
    assert code == 0
    saved = next(out_dir.glob("*_approved_email.md")).read_text(encoding="utf-8")
    assert saved == cli.parse_draft(GOOD_OUTPUT)["email"]
    assert "REVIEW NOTES" not in saved
    assert len(list(out_dir.glob("*.meta.json"))) == 1


def test_reject_saves_nothing(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, lambda b, i, br: GOOD_OUTPUT, "r")
    assert code == 0
    assert not out_dir.exists()


def test_invalid_answer_then_reject(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, lambda b, i, br: GOOD_OUTPUT, "maybe", "r")
    assert code == 0
    assert not out_dir.exists()


def test_generator_failure_returns_error(tmp_path, monkeypatch):
    def broken(b, i, br):
        raise RuntimeError("API down")
    code, out_dir = run(tmp_path, monkeypatch, broken)
    assert code == 1
    assert not out_dir.exists()


def test_missing_pack_returns_error(tmp_path):
    code = cli.main(["--brand", str(tmp_path / "nope.md"), "--industry", str(tmp_path / "nope2.md")])
    assert code == 1


def test_stub_generator_follows_format():
    from src.stub_generator import generate_pitch
    assert cli.parse_draft(generate_pitch("a", "b", "c"))["subject"]
