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


def test_split_draft_separates_email_and_notes():
    draft = cli.split_draft(GOOD_OUTPUT)
    assert draft["format_ok"] is True
    assert draft["email"] == "Subject: Booking enquiry\n\nHi Anna,\n\nExact email text.\n\nBest,\nNova"
    assert "Fee unknown" in draft["notes"]
    assert "Fee unknown" not in draft["email"]


def test_split_draft_without_format_keeps_whole_text():
    draft = cli.split_draft("Just some text")
    assert draft == {"email": "Just some text", "notes": "", "format_ok": False}


def test_approve_saves_exact_email_only(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, lambda b, i, br: GOOD_OUTPUT, "a")
    assert code == 0
    saved = next(out_dir.glob("*_approved_email.md")).read_text(encoding="utf-8")
    assert saved == cli.split_draft(GOOD_OUTPUT)["email"]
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
    assert cli.split_draft(generate_pitch("a", "b", "c"))["format_ok"] is True
