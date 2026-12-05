# Project Requirements

## 1. Project Summary

- Project: DJ Content Studio
- Team: Angello, Moritz and Bhabishwor
- Target user: DJs preparing personalised venue-booking emails
- Problem: Generic AI pitches lack artist identity and venue context.
- Success: Generate a grounded draft using both knowledge bases,
  review it and save the approved text locally.
- PoC deadline: 3 December 2026, end of class
- Final deadline: Confirm with instructor

Isabella approved the standalone Python coursework approach.
Existing TypeScript DJ Assistant work is background material;
new implementation and contributions are tracked here.

## 2. Scope

### Must Have — PoC
- [ ] One fictional DJ-brand Markdown knowledge pack.
- [ ] One sourced venue/industry Markdown knowledge pack.
- [ ] Markdown loading and validation.
- [ ] Reusable booking-email prompt and LLM API call.
- [ ] CLI to generate, review and save a draft.
- [ ] Explicit approval of the exact text before approved export.
- [ ] One generic-versus-contextual output comparison.

### Should Have — After PoC
- [ ] Additional venue contexts and comparison cases.
- [ ] Tests for missing data and API failures.
- [ ] Editing workflow that invalidates previous approval.

### Could Have
- [ ] Simple web interface.
- [ ] Instagram event captions.

### Out of Scope
- Live outreach or automatic publishing.
- Production deployment.
- WhatsApp integration work.
- Vector databases and embeddings.

## 3. Functional Requirements

| ID | Requirement | Acceptance Criteria | Trello Card |
|---|---|---|---|
| FR-001 | Load both Markdown knowledge packs. | Valid files load as separate brand and industry context; missing or empty files produce a clear error. | Add link |
| FR-002 | Generate a booking email. | Output includes a subject and body using relevant facts from both packs. Human review checks for unsupported claims. | Add link |
| FR-003 | Handle missing information. | Missing fees, availability or achievements are flagged rather than invented. | Add link |
| FR-004 | Review and save. | User sees the exact draft; approved export requires explicit confirmation. Rejected drafts are not marked approved. | Add link |
| FR-005 | Compare outputs. | Save generic and contextual prompts and outputs for the same brief, model and settings; record human assessment. | Add link |

## 4. Non-Functional Requirements

- Reliability: Clear errors for invalid input and failed API calls.
- Privacy: Fictional or sanitized artist data and public venue research.
- Secrets: API keys stay in an ignored local .env file.
- Maintainability: Separate document loading, prompts, API calls and CLI.
- Usability: Setup and execution documented in README.md.
- Provenance: Research documents include source links and checked dates.
- Content: English for the initial PoC.

## 5. Kanban / Project Management

- Board name: Add cohort code — Project 2 — DJ Content Studio
- Board link: Add Trello URL
- Columns: Backlog → Ready → In Progress → Review → Done
- WIP limit: Two cards in progress across the team.
- Review cadence: Short check-in each project day.
- Definition of Done: Acceptance criteria met, relevant checks recorded,
  another teammate has reviewed, changes pushed, documentation updated.
- Evidence: Genuine planning, midpoint and final full-board screenshots.

## 6. Responsibilities and Interfaces

Proposed ownership, to be confirmed by the team:
- Angello: Knowledge packs, prompts and LLM integration.
- Moritz: Markdown loader, CLI and review/save workflow.
- Bhabishwor: Tests, comparisons and setup documentation.
- Everyone: Review another teammate's work and prepare the demo.

Initial interfaces to agree before implementation:
- load_knowledge(path) returns Markdown text.
- generate_pitch(brand_context, industry_context, brief) returns draft text.
- CLI handles preview, approval and saving.

## 7. AI Coding-Agent Rules

- Record which tools each teammate uses.
  - Moritz: Claude (Anthropic, claude.ai) for code drafting, debugging, Git guidance and review checklists.
- Agents may help draft code, explain errors and propose tests.
- Humans review changes and verify outputs before merging.
- Agents must not expose secrets, contact venues or deploy the product.
- Record meaningful interactions below; do not invent review evidence.

## 8. Prompt Tracking Log

| Date | Tool / Agent | Goal and Prompt Summary | Output Used? | Human Review Notes | Commit / PR |
|---|---|---|---|---|---|
| 2026-12-03 | ChatGPT | Draft initial coursework requirements from agreed scope. | Pending review | Team review pending. | Pending |
| 2026-12-01 | Claude (Moritz) | Assess Angello's DJ Assistant proposal against the Project 2 brief and draft a team plan. | Partly – used to identify missing brief items (pipeline stages, templates, VSCode config, uniqueness evidence) | Moritz checked the gaps against the brief; plan superseded by the Trello board and team agreement. | – |
| 2026-12-03 | Claude (Moritz) | Generate `load_knowledge(path) -> str`, CLI review/save flow, offline stub and tests for the agreed interfaces. | Yes | Moritz read the code, ran tests locally (15 passed) and a stub run; adapted the CLI to Angello's `llm_generator.py` string output (SUBJECT/EMAIL/REVIEW NOTES split). Peer-reviewed by Angello. | [ae25a6c](https://github.com/geotechnicsolutions/dj-content-studio/commit/ae25a6c), [PR #2](https://github.com/geotechnicsolutions/dj-content-studio/pull/2) |
| 2026-12-03 | Claude (Moritz) | Implement Angello's review fixes: block approval of malformed/refused drafts (headings, order, empty subject/body) and unique export filenames (timestamp + UUID, no overwrite). | Yes | Moritz ran 27 tests locally, live run with README placeholder (rejected) and Tudo Bem? pack (approved, saved). Confirmed the format check blocks refusals but not well-formed emails with flagged region mismatch. | [717f1ae](https://github.com/geotechnicsolutions/dj-content-studio/commit/717f1ae), [PR #2](https://github.com/geotechnicsolutions/dj-content-studio/pull/2) |
| 2026-12-05 | Claude (Moritz) | Move `llm_generator.py`/`config.py` into `src/` and the test into `tests/` (teacher feedback), fixing imports while keeping root `.env` and `prompts/` loading. | Yes | Moritz ran 27 tests, `python -m src.config` (keys found) and a CLI stub run; merged latest `main` (automatic, no manual conflicts). Reviewed and merged by Angello. | [3347d43](https://github.com/geotechnicsolutions/dj-content-studio/commit/3347d43), [ca1c0db](https://github.com/geotechnicsolutions/dj-content-studio/commit/ca1c0db), [PR #4](https://github.com/geotechnicsolutions/dj-content-studio/pull/4) |
| 2026-12-05 | Claude (Moritz) | Support independent scoring of the six comparison outputs: summarise each output and fact-check claims against the knowledge packs. | Partly – fact checks and wording of notes | Scores chosen by Moritz (Claude did not score); Moritz defined factual score as correct AND use of available grounded facts. Original outputs unchanged. | [1fed802](https://github.com/geotechnicsolutions/dj-content-studio/commit/1fed802), [PR #5](https://github.com/geotechnicsolutions/dj-content-studio/pull/5) |
| 2026-12-05 | Claude (Moritz) | Compare Angello's venue pack, DJ-brand pack and prompt/LLM integration against their Trello acceptance criteria. | Yes – as review checklists | Moritz posted the reviews on the Trello cards. Open points: source recheck (venue), two approved writing examples (brand), revision loop and prompt log (integration). | Trello review comments |

## 9. Change Log

| Date | Decision | Reason | Approved By |
|---|---|---|---|
| 2026-12-03 | Initial requirements draft | Align team before PoC implementation. | Pending team review |






Morrits review 3/12/2026

Hi Angello, I reviewed your venue pack card (France + Germany files) – comment is also on the Trello card.
Looks good overall – 6/7 criteria met:
 :white_check_mark: Doc IDs, source URLs, checked dates and programme evidence in both files
 :white_check_mark: Genre evidence, programme, booking route and submission policy are separated; unknowns stay unknown
 :white_check_mark: eLOK: contact page not treated as genre fit or permission to submit
 :white_check_mark: Cross-record conflict preserved (eLOK)
 :white_check_mark: Genre overlap explained, no booking interest claimed
 :white_check_mark: No private contacts/credentials; both files load with load_knowledge(), and Tudo Bem? worked in my live CLI test
One open point: the card says “recheck chosen public source before demo”, but both files say public websites were not freshly browsed. Could you quickly recheck the Shotgun listing for Tudo Bem? before the demo? Or we mention it as a known limitation in the presentation.
Small note: the card expects a single venue_profile.md, but you delivered two country files + INDEX.md (which is better). Maybe update the card description.
I’ll leave the card in Review until the recheck is sorted. Next I’ll review the DJ-brand pack