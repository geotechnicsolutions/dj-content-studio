"""Tests for the CLI: formats, event validation, review/save and revision loop.
No real LLM call is made (the generator is replaced by fakes)."""

import json

import pytest

import src.main as cli

GOOD_EMAIL = (
    "SUBJECT: Booking enquiry\n\n"
    "EMAIL:\nHi Anna,\n\nExact email text.\n\nBest,\nNova\n\n"
    "REVIEW NOTES:\n- Source: venue website\n- Fee unknown"
)
GOOD_BIO = "BIO:\nNova is an Amsterdam-based DJ.\n\nREVIEW NOTES:\nNone"
GOOD_CAPTION = "CAPTION:\nSee you at Example Club on 12 March 2027!\n\nREVIEW NOTES:\nNone"
GOOD_REEL = (
    "STATUS:\nREADY FOR REVIEW\n\nCONCEPT:\nDiscovery reel.\n\n"
    "SHOT PLAN:\n| 0–3 s | decks | cut | none | to create |\n\nAUDIO:\nWarm percussion.\n\n"
    "CAPTION:\nNew sound.\n\nGENERATION PROMPTS:\nNo generation needed\n\nREVIEW NOTES:\nNone"
)
BLOCKED_REEL = GOOD_REEL.replace("READY FOR REVIEW", "BLOCKED")
REFUSAL = "I can't write this: FOMO is a geographic mismatch."
EVENT_OK = "# Gig\n- date: 2027-03-12\n- venue: Example Club\n- city: Amsterdam\n- confirmed: yes\n"


def fake_inputs(*answers):
    """Return a function that 'types' the given answers one after another."""
    answers = list(answers)
    return lambda prompt="": answers.pop(0)


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def run(tmp_path, monkeypatch, generator, *answers, fmt="email", event=None, industry=True):
    """Run the CLI with a fake generator and simulated keyboard answers."""
    brand = write(tmp_path, "brand.md", "# Brand\nFictional DJ")
    out_dir = tmp_path / "approved"
    argv = ["--format", fmt, "--brand", brand, "--brief", "test", "--out-dir", str(out_dir)]
    if industry:
        argv += ["--industry", write(tmp_path, "industry.md", "# Venue\nSourced facts")]
    if event is not None:
        argv += ["--event", write(tmp_path, "event.md", event)]
    monkeypatch.setattr(cli, "get_generator", lambda use_stub: (generator, "fake"))
    code = cli.main(argv, input_func=fake_inputs(*answers))
    return code, out_dir


def returns(text):
    """Fake generator that always returns `text` (accepts the new keyword arguments)."""
    return lambda **kwargs: text


# ---------------------------------------------------------------- email (as before)
def test_parse_draft_separates_email_and_notes():
    draft = cli.parse_draft(GOOD_EMAIL)
    assert draft["subject"] == "Booking enquiry"
    assert draft["email"] == "Subject: Booking enquiry\n\nHi Anna,\n\nExact email text.\n\nBest,\nNova"
    assert "Fee unknown" not in draft["email"]


@pytest.mark.parametrize("bad_output, reason", [
    (REFUSAL, "Missing heading"),
    ("SUBJECT: Hi\n\nREVIEW NOTES:\n- x", "Missing heading 'EMAIL:'"),
    ("SUBJECT: Hi\n\nEMAIL:\nHello", "Missing heading 'REVIEW NOTES:'"),
    ("EMAIL:\nHello\n\nREVIEW NOTES:\n- x", "Missing heading 'SUBJECT:'"),
    ("EMAIL:\nHello\nSUBJECT: Hi\nREVIEW NOTES:\n- x", "wrong order"),
    ("SUBJECT: Hi\nREVIEW NOTES:\n- x\nEMAIL:\nHello", "wrong order"),
    ("SUBJECT:\nEMAIL:\nHello\nREVIEW NOTES:\n- x", "subject is empty"),
    ("SUBJECT: Hi\nEMAIL:\n\nREVIEW NOTES:\n- x", "email body is empty"),
    ("SUBJECT: Hi\nEMAIL:\nA\nEMAIL:\nB\nREVIEW NOTES:\n- x", "more than once"),
    ("", "empty response"),
])
def test_parse_draft_rejects_malformed_output(bad_output, reason):
    with pytest.raises(cli.DraftFormatError, match=reason):
        cli.parse_draft(bad_output)


def test_email_approve_saves_exact_email_only(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, returns(GOOD_EMAIL), "a")
    assert code == 0
    saved = next(out_dir.glob("*_approved_email.md")).read_text(encoding="utf-8")
    assert saved == cli.parse_draft(GOOD_EMAIL)["email"]
    meta = json.loads(next(out_dir.glob("*.meta.json")).read_text(encoding="utf-8"))
    assert meta["content_format"] == "email" and meta["approved_draft"] == 1


def test_reject_saves_nothing(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, returns(GOOD_EMAIL), "r")
    assert code == 0
    assert not out_dir.exists()


def test_invalid_answer_then_reject(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, returns(GOOD_EMAIL), "maybe", "r")
    assert code == 0
    assert not out_dir.exists()


def test_refusal_cannot_be_approved(tmp_path, monkeypatch):
    # 'a' is not offered for an invalid draft, so it is ignored; 'r' then rejects.
    code, out_dir = run(tmp_path, monkeypatch, returns(REFUSAL), "a", "r")
    assert code == 2
    assert not out_dir.exists()


def test_generator_failure_returns_error(tmp_path, monkeypatch):
    def broken(**kwargs):
        raise RuntimeError("API down")
    code, out_dir = run(tmp_path, monkeypatch, broken)
    assert code == 1
    assert not out_dir.exists()


def test_missing_pack_returns_error(tmp_path):
    code = cli.main(["--brand", str(tmp_path / "nope.md"), "--industry", str(tmp_path / "x.md")])
    assert code == 1


def test_two_saves_in_same_second_get_unique_names(tmp_path):
    first = cli.save_approved("Email A", {"n": 1}, tmp_path)
    second = cli.save_approved("Email B", {"n": 2}, tmp_path)
    assert first != second
    assert first.read_text(encoding="utf-8") == "Email A"
    assert second.read_text(encoding="utf-8") == "Email B"


# ---------------------------------------------------------------- input rules
def test_email_requires_industry(tmp_path, monkeypatch):
    code, _ = run(tmp_path, monkeypatch, returns(GOOD_EMAIL), industry=False)
    assert code == 1


def test_instagram_requires_event(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, returns(GOOD_CAPTION), fmt="instagram")
    assert code == 1
    assert not out_dir.exists()


def test_event_not_allowed_for_bio(tmp_path, monkeypatch):
    code, _ = run(tmp_path, monkeypatch, returns(GOOD_BIO), fmt="bio", event=EVENT_OK)
    assert code == 1


@pytest.mark.parametrize("event_text, reason", [
    ("- date: 2027-03-12\n- venue: Club\n- city: Amsterdam\n", "missing: confirmed"),
    ("- date: 2027-03-12\n- city: Amsterdam\n- confirmed: yes\n", "missing: venue"),
    ("- date: 2027-03-12\n- venue: Club\n- city: Amsterdam\n- confirmed: no\n", "not confirmed"),
    ("- date: 12 March\n- venue: Club\n- city: Amsterdam\n- confirmed: yes\n", "year"),
])
def test_event_validation(tmp_path, event_text, reason):
    path = write(tmp_path, "event.md", event_text)
    with pytest.raises(cli.EventValidationError, match=reason):
        cli.load_event(path)


def test_event_details_are_added_to_brief(tmp_path, monkeypatch):
    seen = {}

    def spy(**kwargs):
        seen.update(kwargs)
        return GOOD_CAPTION
    code, _ = run(tmp_path, monkeypatch, spy, "a", fmt="instagram", event=EVENT_OK)
    assert code == 0
    assert "CONFIRMED EVENT DETAILS" in seen["brief"]
    assert "Example Club" in seen["brief"]
    assert seen["content_format"] == "instagram"


# ---------------------------------------------------------------- formats
def test_bio_without_industry_is_saved(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, returns(GOOD_BIO), "a", fmt="bio", industry=False)
    assert code == 0
    saved = next(out_dir.glob("*_approved_bio.md")).read_text(encoding="utf-8")
    assert saved == "Nova is an Amsterdam-based DJ."


def test_bio_over_150_words_is_blocked():
    long_bio = "BIO:\n" + "word " * 151 + "\n\nREVIEW NOTES:\nNone"
    with pytest.raises(cli.DraftFormatError, match="151 words"):
        cli.parse_output(long_bio, "bio")


def test_empty_caption_is_blocked():
    with pytest.raises(cli.DraftFormatError, match="caption is empty"):
        cli.parse_output("CAPTION:\n\nREVIEW NOTES:\nEvent date missing.", "instagram")


def test_caption_over_limit_is_blocked():
    long_caption = "CAPTION:\n" + "x" * 1501 + "\n\nREVIEW NOTES:\nNone"
    with pytest.raises(cli.DraftFormatError, match="1501 characters"):
        cli.parse_output(long_caption, "instagram")


def test_reel_ready_exports_brief_without_notes():
    draft = cli.parse_output(GOOD_REEL, "reel")
    assert draft["export"].startswith("STATUS:\nREADY FOR REVIEW")
    assert "GENERATION PROMPTS:" in draft["export"]
    assert "REVIEW NOTES" not in draft["export"]


def test_reel_blocked_cannot_be_approved(tmp_path, monkeypatch):
    code, out_dir = run(tmp_path, monkeypatch, returns(BLOCKED_REEL), "a", "r",
                        fmt="reel", industry=False)
    assert code == 2
    assert not out_dir.exists()


def test_reel_missing_heading_is_blocked():
    with pytest.raises(cli.DraftFormatError, match="Missing heading 'AUDIO:'"):
        cli.parse_output(GOOD_REEL.replace("AUDIO:", "MUSIC:"), "reel")


# ---------------------------------------------------------------- revision loop
def test_feedback_regenerates_and_only_latest_draft_is_saved(tmp_path, monkeypatch):
    calls = []

    def generator(**kwargs):
        calls.append(kwargs)
        if kwargs["feedback"]:
            return GOOD_EMAIL.replace("Exact email text.", "Shorter text.")
        return GOOD_EMAIL
    code, out_dir = run(tmp_path, monkeypatch, generator, "f", "shorter", "a")
    assert code == 0
    assert len(calls) == 2
    assert calls[1]["previous_draft"] == GOOD_EMAIL
    assert calls[1]["feedback"] == "shorter"
    saved = next(out_dir.glob("*_approved_email.md")).read_text(encoding="utf-8")
    assert "Shorter text." in saved and "Exact email text." not in saved
    meta = json.loads(next(out_dir.glob("*.meta.json")).read_text(encoding="utf-8"))
    assert meta["approved_draft"] == 2
    assert meta["revision_history"] == [{"draft": 1, "feedback": "shorter", "approvable": True}]


def test_invalid_revision_cannot_be_approved(tmp_path, monkeypatch):
    def generator(**kwargs):
        return REFUSAL if kwargs["feedback"] else GOOD_EMAIL
    code, out_dir = run(tmp_path, monkeypatch, generator, "f", "warmer", "a", "r")
    assert code == 2
    assert not out_dir.exists()


def test_feedback_on_invalid_draft_can_fix_it(tmp_path, monkeypatch):
    def generator(**kwargs):
        return GOOD_EMAIL if kwargs["feedback"] else REFUSAL
    code, out_dir = run(tmp_path, monkeypatch, generator, "f", "use the format", "a")
    assert code == 0
    assert len(list(out_dir.glob("*_approved_email.md"))) == 1


def test_stub_generator_follows_every_format():
    from src.stub_generator import generate_content
    for fmt in cli.FORMATS:
        draft = cli.parse_output(generate_content("a", "b", "c", fmt), fmt)
        assert draft["export"]
    revised = generate_content("a", "b", "c", "bio", previous_draft="x", feedback="warmer")
    assert "REVISED" in revised
