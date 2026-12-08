# Course submission — DJ Content Studio
**Ironhack Project 2 · 8 December 2026 · Angello + Moritz**

A standalone Python content workflow for grounded, personal DJ writing: document → monitor → editable brief → generation → review/export → iterate.

## Presentation and project board

- [Editable Google Slides presentation](https://docs.google.com/presentation/d/10olqGsnBqPBDQDj-yg3ZN_QhfEXkfCaPdRjxlkeDPhA/edit)
- [Archived presentation PDF — 14 slides](Examples/submission_2026-12-08/presentation.pdf)
- [Speaker notes](Examples/submission_2026-12-08/presentation_notes.md)
- [Trello board](https://trello.com/b/7JLx5ODj/dj-content-studio-ironhack-project-2)
- [Screenshots, concept art and provenance](Examples/submission_2026-12-08/README.md)

The PDF is a snapshot of the linked deck on 8 December. Later edits to Google Slides or Trello do not update this archived evidence.

## Working coursework scope

The Python CLI supports booking email, artist bio, Instagram caption and Reel production brief. It loads selected Markdown knowledge, warns about missing/stale facts, validates event and output fields, accepts feedback, and saves only the latest approved content with metadata. No outreach or automatic publishing occurs.

The production TypeScript DJ Assistant and its WhatsApp/onboarding integrations are background context, not integrations delivered by this coursework. Reel output is a production brief. The presentation's artwork was created separately in ChatGPT; no Python image/video-generation integration is demonstrated. ElevenLabs preparation is a dry run, not a demonstrated voice result.

## Evidence to review

- [Original comparison run: three paired tasks / six outputs, reviewer scores and limitations](Examples/Comparison/20261205-094810_a97c438d/)
- [Bio iteration](Examples/bio_before_after.md)
- [Instagram revision](Examples/instagram_revision_2026-12-05.md)
- [Reel production brief](Examples/reel_plan_2026-12-05.md)
- [CLI revision screenshots](Examples/revision_proof/)
- [Initial PoC screenshot](Examples/poc_screenshot_2026-12-03.png)
- [Earlier Trello checkpoint](Examples/trello_checkpoint_2026-12-03.png)
- [Requirements and prompt log](PROJECT_REQUIREMENTS.md)

The comparison evaluates the complete contextual workflow, including specialist instructions; it does not isolate documents as the only changed variable. Two non-blind reviewers scored three task pairs for one fictional artist and one event series. Factual-score definitions differed and were not pooled.

## Snapshot validation and handoff

The presentation PDF was exported and rendered: 14 pages matched the source deck. Images were extracted from that PDF and the submitted files have SHA-256 checksums in the [manifest](Examples/submission_2026-12-08/manifest.json).

This archival change contains documents and images only. No application code changed, no paid model calls were made for automated tests, and pytest was not rerun for this packaging change. The previously reported local result was 86 passing tests; that is historical evidence, not a fresh run here.

At packaging time, Moritz's [README/setup PR #11](https://github.com/geotechnicsolutions/dj-content-studio/pull/11) and [prompt-log PR #6](https://github.com/geotechnicsolutions/dj-content-studio/pull/6) were still open. They remain separate reviews and should be resolved before treating all course documentation as complete. The archived Trello image also retains outstanding cards as they appeared; it is not evidence that every card was Done.
