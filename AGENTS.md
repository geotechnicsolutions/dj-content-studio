# DJ Content Studio — Coding-Agent Instructions

## Project
Standalone Python coursework project for Ironhack Project 2.
Team: Angello and Moritz.

Use PROJECT_REQUIREMENTS.md as the source of truth for scope
and acceptance criteria. Inspect the current code before editing.




## Who these instructions are for
These instructions govern coding agents working on this repository.
They are not runtime instructions for the DJ assistant.
Runtime content behaviour is defined by the Python application,
prompt templates and selected knowledge documents.



## Collaboration
- Work on a feature branch with a focused pull request.
- Coordinate shared-file changes with the other developer.
- Preserve existing work and avoid unrelated changes.
- Explain changes briefly in Dutch when working with Angello.

## Structure
- Python application modules: src/
- Tests: tests/
- Content templates: prompts/
- Artist and industry documents: knowledge/
- Demonstration and evaluation evidence: Examples/
- Keep configuration paths relative to the project root.

## Content integrity
- Never invent artist achievements, bookings, links or permissions.
- Distinguish artist-owned assets from reference material.
- Preserve source dates, uncertainty and fictional/demo status.
- Artist participation and announcement approval are separate.
- Keep assistant personality separate from artist-facing content.
- Never alter original evaluation outputs or another reviewer's scores.

## Secrets and external actions
- Never commit .env, API keys or private conversations.
- Keep .env.example free of real credentials.
- Do not send messages, publish content or deploy unless explicitly
  requested by the user.
- Do not make paid API calls solely to run automated tests.
  Live generation is allowed when explicitly requested.

## Validation
- Run checks appropriate to the changes.
- Use python -m pytest -q for the existing test suite.
- Add meaningful tests for new validation and workflow behaviour.
- Distinguish mocked tests, dry runs and live API results.
- Do not claim a check passed unless its result was observed.


- New paid API integrations must record provider, actual model,
  available usage units and estimated cost.
- Keep pricing separate and dated; unknown costs must remain unknown.
- Never include secrets or raw user content in usage logs.

## Review and evidence
- Preserve approval of the exact latest draft.
- Regeneration requires fresh approval.
- Update requirements and documentation when behaviour changes.
- Record meaningful AI assistance, human review and commit/PR links.
- Report remaining limitations honestly.