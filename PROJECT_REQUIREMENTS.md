# Project Requirements

## 1. Project Summary

- Project: DJ Content Studio
- Team: Angello and Moritz
- Target user: DJs preparing personalised venue-booking emails
- Problem: Generic AI pitches lack artist identity and venue context.
- Success: Generate a grounded draft using both knowledge bases,
  review it and save the approved text locally.
- PoC deadline: 3 December 2026, end of class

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
| FR-001 | Load both Markdown knowledge packs. | Valid files load as separate brand and industry context; missing or empty files produce a clear error. | [Markdown loader](https://trello.com/c/ujkTT5IQ) |
| FR-002 | Generate a booking email. | Output includes a subject and body using relevant facts from both packs. Human review checks for unsupported claims. | [Prompt + LLM](https://trello.com/c/PvZcmnOD) |
| FR-003 | Handle missing information. | Missing fees, availability or achievements are flagged rather than invented. | [Prompt + LLM](https://trello.com/c/PvZcmnOD) |
| FR-004 | Review and save. | User sees the exact draft; approved export requires explicit confirmation. Rejected drafts are not marked approved. | [CLI review + save](https://trello.com/c/eEz2ic3Y) |
| FR-005 | Compare outputs. | Save generic and contextual prompts and outputs for the same brief, model and settings; record human assessment. | [Comparisons](https://trello.com/c/wC4k6WMt) |

## 4. Non-Functional Requirements

- Reliability: Clear errors for invalid input and failed API calls.
- Privacy: Fictional or sanitized artist data and public venue research.
- Secrets: API keys stay in an ignored local .env file.
- Maintainability: Separate document loading, prompts, API calls and CLI.
- Usability: Setup and execution documented in README.md.
- Provenance: Research documents include source links and checked dates.
- Content: English for the initial PoC.

## 5. Kanban / Project Management

- Board name: DJ Content Studio — Ironhack Project 2
- Board link: https://trello.com/b/7JLx5ODj/dj-content-studio-ironhack-project-2
- Columns: List of Works → Start → In Progress (WIP 2) → Review → Done
- WIP limit: Two cards in progress across the team.
- Review cadence: Short check-in each project day.
- Definition of Done: Acceptance criteria met, relevant checks recorded,
  another teammate has reviewed, changes pushed, documentation updated.
- Evidence: Genuine planning, midpoint and final full-board screenshots.

## 6. Responsibilities and Interfaces

Proposed ownership, to be confirmed by the team:
- Angello: Knowledge packs, prompts, LLM integration and comparisons.
- Moritz: Markdown loader, CLI, review/save workflow, tests and setup documentation.
- Both: Review the other teammate's work and prepare the demo.

Initial interfaces to agree before implementation:
- load_knowledge(path) returns Markdown text.
- generate_pitch(brand_context, industry_context, brief) returns draft text.
- CLI handles preview, approval and saving.

## 7. AI Coding-Agent Rules

- Record which tools each teammate uses.
- Agents may help draft code, explain errors and propose tests.
- Humans review changes and verify outputs before merging.
- Agents must not expose secrets, contact venues or deploy the product.
- Record meaningful interactions below; do not invent review evidence.

## 8. Prompt Tracking Log

| Date | Tool / Agent | Goal and Prompt Summary | Output Used? | Human Review Notes | Commit / PR |
|---|---|---|---|---|---|
| 2026-12-03 | ChatGPT | Draft initial coursework requirements from agreed scope. | Pending review | Team review pending. | Pending |

| 2026-12-05 | ChatGPT (Angello) | Extend the generator with email, bio, Instagram and Reel templates, plus previous-draft and feedback inputs. | Yes | Angello ran the existing 27 tests successfully. New formats were also tested through live API calls. Moritz's code review pending. | [PR #7](https://github.com/geotechnicsolutions/dj-content-studio/pull/7) |
| 2026-12-05 | ChatGPT (Angello) | Improve an initially repetitive artist bio using human feedback and revised style instructions. | Yes | Angello reviewed both outputs. Updated guidance avoids repetition, booking-goal language and assumed pronouns. Both template and requested length changed, so this is an iteration example rather than a controlled comparison. | [ddd1367](https://github.com/geotechnicsolutions/dj-content-studio/commit/ddd1367) |
| 2026-12-05 | ChatGPT (Angello) | Generate a Reel production brief and refine its instructions after a live test. | Yes | Angello inspected the shot plan and missing-asset warnings. Added rules against assumed pronouns and for labelling proposed visual direction. No video generated. | [1503a9c](https://github.com/geotechnicsolutions/dj-content-studio/commit/1503a9c) |
| 2026-12-05 | ChatGPT (Angello) | Test Instagram generation with an unconfirmed event, then a confirmed fictional scenario, followed by feedback-driven revision. | Yes | Angello observed an empty caption for the unconfirmed input and a caption for the confirmed demo. Revision preserved event facts. CLI validation and approval-loop testing remain pending. | [PR #7](https://github.com/geotechnicsolutions/dj-content-studio/pull/7) |

## 9. Change Log

| Date | Decision | Reason | Approved By |
|---|---|---|---|
| 2026-12-03 | Initial requirements draft | Align team before PoC implementation. | Pending team review |


### Voice-message generation — future feature

Generate a proposed voice-message script using the artist's
approved facts, language and communication style.

The artist reviews the exact script before audio generation.
Generate audio through ElevenLabs using a default voice or
an artist-authorized cloned voice.

Store voice IDs and preferences separately from content prompts.
Keep API credentials in environment variables.

Require explicit voice-owner consent before cloning or using a voice.
Preview generated audio before approving delivery.
Regeneration or script changes require fresh approval.

Track provider, model, usage and estimated cost.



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