# DJ Content Studio

**Ironhack AI Consulting & Integration – Project 2 "AI Content Creator"**

A standalone Python CLI that turns two Markdown knowledge bases into **brand-aligned, grounded content** for a (fictional) DJ: booking emails, artist bios, Instagram gig captions and Reel production briefs.
Every draft is checked, reviewed by a human and only exported **locally** after explicit approval. Nothing is ever sent or published.

**Team:** Angello Pagano van Amersfoort · Moritz Glas

---

## Why this is not "AI slop"

Generic AI content sounds the same for everyone. DJ Content Studio grounds every draft in:

1. **Primary knowledge base (brand):** the artist's facts, sound, voice rules, approved writing examples and forbidden claims: `knowledge/brand/`
2. **Secondary knowledge base (industry):** sourced venue/event-series research with source URLs, checked dates and explicit unknowns: `knowledge/industry/`
3. **Event files:** confirmed gig details for announcements: `knowledge/events/`

On top of that:
- **Specialised prompt templates** per format (`prompts/`)
- **Monitor checks** before generation (missing facts, stale research, region mismatch)
- **Strict output validation** per format
- **Human in the loop:** brief review, draft review, feedback-driven revisions and explicit approval

Evidence: matched generic vs. knowledge-based comparison in `Examples/Comparison/` (outputs, both reviewers' scores, evaluation summary).

---

## Pipeline

| Stage | What happens | Where |
| --- | --- | --- |
| **Document** | Load brand pack, industry pack and (optional) event file; validate UTF-8 Markdown and event fields | `src/document_processor.py`, `src/main.py` |
| **Monitor** | Warn about missing facts, overdue/stale/unknown research, region mismatch, demo data; **block** e.g. past event dates | `src/monitor.py` |
| **Brief** | Show the full brief (instruction + event details + monitor warnings); user can edit the instruction or quit **before** any API call | `src/main.py` |
| **Generate** | `generate_content()` with the format's template; OpenAI, Cohere fallback on connection/server errors | `src/llm_generator.py`, `prompts/` |
| **Review** | Strict format check; email/caption/bio/reel shown separately from review notes | `src/main.py` |
| **Iterate** | Feedback ("shorter", "warmer") → regenerate with previous draft → re-check → fresh approval | `src/main.py` |
| **Publish (export)** | Only the exact approved text is saved locally, plus a `.meta.json` with brief, sources, warnings and revision history. **Local export only, not published.** | `outputs/approved/` |

---

## Setup

Requirements: **Python 3.10+**, an **OpenAI API key** (a **Cohere key** is optional, used as fallback).

```bash
git clone https://github.com/geotechnicsolutions/dj-content-studio.git
cd dj-content-studio

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env               # then add your own keys to .env
```

Minimum `.env`:
```
OPENAI_API_KEY=your_key
COHERE_API_KEY=your_key            # optional fallback
OPENAI_TEXT_MODEL=gpt-6-luna       # optional, default shown
```

`.env` is git-ignored. **Never commit API keys.**

Check that your keys are found (prints only True/False, never the key):
```bash
python -m src.config
```

Run the tests (no API calls, no cost):
```bash
python -m pytest
```

---

## Usage

All commands run from the project root.

```bash
python -m src.main --format <email|bio|instagram|reel> --brand <brand.md> [options]
```

| Option | Meaning |
| --- | --- |
| `--format` | `email` (default), `bio`, `instagram`, `reel` |
| `--brand` | Brand pack (required), e.g. `knowledge/brand/dj_profile.md` |
| `--industry` | Venue/industry pack: **required** for `email` and `instagram`, optional otherwise |
| `--event` | Event file: **required** for `instagram` (gig announcements only), optional for `reel`, not allowed for `email`/`bio` |
| `--brief` | Your instruction; if omitted you are asked (Enter = default) |
| `--out-dir` | Export folder (default `outputs/approved`) |
| `--stub` | Offline stub instead of the real LLM. No API call, no cost. Good for demos and testing. |

### Examples

**Booking email** (Paris venue, explicit region exception):
```bash
python -m src.main --format email \
  --brand knowledge/brand/dj_profile.md \
  --industry knowledge/industry/france_tudo_bem.md \
  --brief "Write a booking email in English. Paris is explicitly allowed for this request."
```

**Artist bio** (no venue needed):
```bash
python -m src.main --format bio --brand knowledge/brand/dj_profile.md --brief "Short bio for a club website"
```

**Instagram gig announcement** (fictional demo event):
```bash
python -m src.main --format instagram \
  --brand knowledge/brand/dj_profile.md \
  --industry knowledge/industry/france_tudo_bem.md \
  --event knowledge/events/luna_vale_amsterdam_2027-01-16.md \
  --brief "Announce the gig"
```

**Reel production brief** (general, no event):
```bash
python -m src.main --format reel --brand knowledge/brand/dj_profile.md --brief "Introduce Luna's sound"
```

Add `--stub` to any command to try the flow without an API call.

### What you will see

1. **MONITOR:** warnings (continue) or blocking problems (stop, no API call)
2. **BRIEF TO BE SENT:** `[c]ontinue / [e]dit instruction / [q]uit`. Only your instruction is editable; event details and warnings stay fixed.
3. **DRAFT n:** the exact text that would be exported, with REVIEW NOTES (sources, missing info) shown separately
4. **What next?** `[a]pprove / [f]eedback / [r]eject`
   - `f` → type e.g. `shorter` or `warmer` → a new draft is generated, checked and shown. Only the **latest** draft can be approved.
   - Invalid drafts (wrong format, refusal, reel `STATUS: BLOCKED`) can't be approved, only revised or rejected.
5. **Export:** `outputs/approved/<timestamp>_<id>_approved_<format>.md` + `.meta.json`

Exit codes: `0` ok/rejected · `1` input or generation error · `2` nothing approvable.

---

## Formats and validation

| Format | Required output headings (in order) | Extra checks | Exported text |
| --- | --- | --- | --- |
| `email` | `SUBJECT:` → `EMAIL:` → `REVIEW NOTES:` | one-line, non-empty subject; non-empty body | Subject + body |
| `bio` | `BIO:` → `REVIEW NOTES:` | non-empty, max **150 words** | Bio |
| `instagram` | `CAPTION:` → `REVIEW NOTES:` | non-empty (empty = event facts unresolved), max **1,500 characters** | Caption |
| `reel` | `STATUS:` → `CONCEPT:` → `SHOT PLAN:` → `AUDIO:` → `CAPTION:` → `GENERATION PROMPTS:` → `REVIEW NOTES:` | `STATUS: BLOCKED` can never be approved; all sections non-empty when `READY FOR REVIEW` | Production brief (no review notes). No video is generated. |

Each heading must appear exactly once. Missing, duplicated or reversed headings block approval.

---

## Event files (`--event`)

An event file is a Markdown file with `key: value` lines. Required, stated **explicitly** (nothing is inferred):

```markdown
- date: 2027-01-16
- venue: Ember Room
- city: Amsterdam
- confirmed: yes
- artist_participation_confirmed: yes
- announcement_approved: yes
- data_status: demo
- approval_scope: Labelled coursework demonstration only
```

Notes on the fields:
- `date` must be a real ISO date (`YYYY-MM-DD`).
- `data_status` and `approval_scope` are optional and preserved; `data_status: demo` adds a labelling rule.
- Write values without trailing comments: everything after the colon is read as the value.

Rejected before generation:
- missing fields
- placeholders (`Not provided`, `unknown`, `TBD`, …)
- yes-fields that aren't `yes`
- invalid dates
- duplicate or contradictory confirmation fields
- past event dates (monitor)

These values record the **user's** confirmation; they are not independent verification.

Examples: `knowledge/events/luna_vale_amsterdam_2027-01-16.md`, `knowledge/events/fictional_gig_example.md` (both fictional).

---

## Project structure

```
dj-content-studio/
├── src/
│   ├── main.py                # CLI: formats, event validation, monitor, brief review, review/revision loop, export (Moritz)
│   ├── document_processor.py  # load_knowledge(path) -> str, UTF-8 Markdown loader (Moritz)
│   ├── monitor.py             # monitor stage: warnings vs blocking (Moritz)
│   ├── stub_generator.py      # offline stub for --stub and tests (Moritz)
│   ├── llm_generator.py       # generate_content() / generate_pitch(), OpenAI + Cohere fallback (Angello)
│   ├── usage_tracker.py       # records provider, model, token usage and estimated cost per API call (Angello)
│   ├── voice_generator.py     # optional ElevenLabs voice module, dry run by default, not wired into the CLI (Angello)
│   └── config.py              # loads the root .env
├── config/
│   └── pricing.json           # dated model prices (source URL + checked date) for cost estimates
├── prompts/                   # booking_email, artist_bio, instagram_caption, reel_brief (Angello)
├── knowledge/
│   ├── brand/                 # primary knowledge base: fictional artist Luna Vale
│   ├── industry/              # secondary knowledge base: sourced venue research (+ INDEX.md)
│   └── events/                # event files for announcements (fictional)
├── tests/                     # pytest suite (no API calls; the generator test uses mocks)
├── Examples/                  # PoC run, comparison evidence, revision proof, format examples
├── docs/                      # supporting docs (e.g. assistant personality, kept out of generation)
├── compare_outputs.py         # generic vs knowledge-based comparison runs (Angello)
├── outputs/approved/          # local exports
├── outputs/usage.jsonl        # local API usage log (git-ignored)
├── AGENTS.md                  # rules for AI coding agents working on this repo (Angello)
├── PROJECT_REQUIREMENTS.md    # scope, requirements, Kanban, AI rules, prompt log, change log
├── requirements.txt
└── .env.example
```

---

## Usage and cost tracking

OpenAI responses are logged by `src/usage_tracker.py` to `outputs/usage.jsonl` (one JSON line per response, git-ignored); failed requests and Cohere/ElevenLabs tracking are not yet connected. Each record contains:

- provider, requested and actual model, task (format), status (`success`, `empty_response`, `error`, `dry_run`)
- token usage as reported by the API (missing values stay unknown, not zero)
- estimated cost in USD, calculated from `config/pricing.json`, only when the actual model has a dated price with a source URL and checked date

No prompts, draft content, API keys or personal data are written to the log.
`--stub` runs and the test suite make no API calls and therefore create no usage records.

---

## Scope and limits

- **In scope:** local generation, validation, human review and local export for a fictional artist
- **Out of scope:** sending emails, publishing posts, live venue outreach, production deployment, WhatsApp integration, vector databases/RAG
- Venue research comes from saved records; sources were **not freshly re-checked** for the PoC (dates are shown by the monitor and in review notes)
- The comparison is a first, non-blind evaluation (3 tasks, 1 artist, 1 event series); see `Examples/Comparison/.../evaluation_summary.md`

## Existing work

The project draws on concepts from Angello's existing DJ Assistant (TypeScript). That code is **not** part of this repository; all code here is new coursework.

## Project management

- Kanban board: [Trello "DJ Content Studio — Ironhack Project 2"](https://trello.com/b/7JLx5ODj/dj-content-studio-ironhack-project-2) (List of Works → Start → In Progress (WIP 2) → Review → Done; private board, visible to team members)
- Specs, acceptance criteria, AI coding-agent rules and the **prompt tracking log**: `PROJECT_REQUIREMENTS.md`
- Every change goes through a pull request reviewed by the other teammate
- Rules for AI coding agents (scope, content integrity, secrets, validation): `AGENTS.md`

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `Knowledge file not found` / `empty` | Check the path; run from the project root |
| `could not load the generator` | `pip install -r requirements.txt` inside the activated `.venv` |
| `draft generation failed` | Check `.env` keys with `python -m src.config`; or use `--stub` |
| `--industry is required…` / `--event …` | See the options table: required inputs depend on `--format` |
| Event file rejected | Read the message: it names the missing, placeholder or invalid field |
