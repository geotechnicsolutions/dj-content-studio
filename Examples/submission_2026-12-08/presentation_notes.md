# Presentation speaker notes

Snapshot of Google Slides on 8 December 2026. Notes are preparation material, not proof that the live demonstration or presentation took place.

## Slide 1

ANGELLO • 0:45 • Total running time 0:45



DJs need booking pitches, bios and social content, but a generic prompt can sound like anyone. We built DJ Content Studio to use an artist’s facts and voice together with documented industry context. The result is a draft that a person can inspect, revise and approve. This Python coursework is a separate prototype informed by Angello’s existing DJ Assistant; it is not the production system. Today we will show the workflow, compare real outputs, and explain what human review changed.



Presentation target: 9:15, leaving 45 seconds within a 10-minute slot. Moritz demonstrates slide 3; Angello covers the examples; Moritz covers Kanban. Use saved screenshots if the live API is slow.


## Slide 2

We’re building trust in two directions: the DJ should recognise their own voice, and the recipient should receive something relevant and credible. Our coursework builds the content workflow in the middle. The production assistant already has onboarding and storage; connecting those is the next step.” 



DJ → WhatsApp → Zernio → DJ Assistant → artist profile + research → draft → DJ review
 

“In our production assistant, the DJ interacts through WhatsApp via Zernio. For this coursework, we built and tested the content workflow separately in Python. The next step is connecting those improvements to the WhatsApp experience.” 



## Slide 3

Optionl


## Slide 4

ANGELLO • 1:00 • Total running time 1:45



Our brand pack describes Luna Vale, a fictional coursework artist, including musical character, tone and missing facts. The industry pack describes Tudo Bem?, a Paris event series, with sources and research dates. It is not a permanent venue. Its announced programming supports a musical connection, but does not establish a vacancy, a performance having happened, or permission to pitch. Luna’s default target is the Netherlands; Paris is an explicit exception for the booking comparison. The Amsterdam social-content demo uses its own fictional event file, not the Paris details.



The loader reads selected Markdown files. There is no vector database or embedding retrieval in this MVP. Production onboarding and spreadsheet export are future adapters.



Sources: https://github.com/geotechnicsolutions/dj-content-studio/blob/main/knowledge/brand/dj_profile.md

https://github.com/geotechnicsolutions/dj-content-studio/blob/main/knowledge/industry/france_tudo_bem.md


## Slide 5

ANGELLO • 0:30 • SAVED SCRIPT + SEPARATE CONCEPT ART



“A short brief and Luna’s profile produced a three-shot Reel script. The exact on-screen text is shown across these frames: introduce Luna and the genres, warm percussion, then gradual builds and room for melody. We used the saved script to create this concept art separately in ChatGPT, so you can see the visual direction. The Python app generates the script and production prompts; it has not generated or rendered this artwork or a finished video.”



The three concept images illustrate the saved amber/deep-plum ripples, layered rhythmic pulses and rising melodic arc. No performer, venue or real gig is depicted. The artwork is a creative visualisation, not a verified artist asset or an implemented Python image-API integration. No supplied footage or cleared music was available. No voice-over was proposed in the original result.



Show after Moritz’s live caption/feedback demo. No second live generation. Fictional coursework artist. Rendering, audio/voice generation and publishing are future integrations.



Original source script: https://github.com/geotechnicsolutions/dj-content-studio/blob/main/Examples/reel_plan_2026-12-05.md



Concept-art prompt: three portrait abstract frames, consistent amber/gold and deep-plum palette; concentric ripples with a fine luminous line; layered circular pulses and particles; rising sweeping arc above ripples. No people, equipment, venue, crowd, lettering or logos. Created with ChatGPT image generation for this slide.


## Slide 6

ANGELLO • 1:00 • Total running time 4:45



These are real excerpts from our warm booking-email comparison, not newly written showcase copy. Both runs use GPT-6 Luna and the same task and common facts. The contextual version also receives the artist pack, venue research and our booking prompt. The generic version politely introduces Luna, while the contextual one names a source-backed programme detail and keeps it as an advertisement, not a confirmed past performance. It still cannot claim a current booking opportunity.



This evaluates the full workflow, not the isolated effect of adding documents: the specialist instructions also change. We ran three paired tasks—introduction, short and warm—not six separate cases. Outputs were retained unchanged for scoring.



Sources:

https://github.com/geotechnicsolutions/dj-content-studio/blob/main/Examples/Comparison/20261205-094810_a97c438d/03_warm_generic.md

https://github.com/geotechnicsolutions/dj-content-studio/blob/main/Examples/Comparison/20261205-094810_a97c438d/03_warm_contextual.md


## Slide 7

MORITZ • 2:00 MAXIMUM INCLUDING DEMO • CAPTION + FEEDBACK INTERACTION



Walk through the six stages quickly. The monitor warns about missing facts, stale research and demo status. Invalid or past event data blocks a gig announcement before generation. The full brief is editable before an API call. “Publish” in our coursework means exporting an approved file locally: nothing is posted or sent automatically. Feedback supplies the previous draft and requested change; every new version needs fresh approval.



LIVE DEMO (prepare terminal before presenting):

python -m src.main --format instagram --brand knowledge/brand/dj_profile.md --industry knowledge/industry/france_tudo_bem.md --event knowledge/events/luna_vale_amsterdam_2027-01-16.md --brief "Write a concise English announcement for the Amsterdam demo event. Keep the fictional coursework label. Use the event file for event facts; Paris research is background only."



At Brief OK choose c. Show the caption and separated REVIEW NOTES. Choose f and type: “Make it warmer while preserving all event facts and the fictional label.” Preview the revision, then approve only if acceptable; otherwise reject. Do not paste terminal output as feedback.



Budget: 20 seconds explanation + 80 seconds demo + 20 seconds close. If slow, use Examples/revision_proof screenshots and the saved caption examples.



Reliability: UTF-8/nonempty Markdown loader; strict output headings per format; unique filenames; exact-text approval; event validation; revision history in .meta.json. Cohere fallback is tested for connection/server errors, not a live outage proof.

Source: https://github.com/geotechnicsolutions/dj-content-studio





NEXT SLIDE: Angello shows a saved Reel production brief for about 30 seconds. No second live generation. The CLI shown here is the coursework interface; WhatsApp/Zernio belongs to the production assistant and is not connected to this Python demo.


## Slide 8


## Slide 9

ANGELLO • 0:45 • Total running time 5:30



We each scored the six outputs independently for factual accuracy, naturalness and artist voice, venue relevance, and clarity/usefulness. Relevance improved in both reviews. I heard a much stronger artist voice; Moritz scored voice equally. We did not identify unsupported claims in this small sample, but that is not proof the system never hallucinates. Our factual-accuracy definitions differed: Moritz also rewarded use of available grounded facts, whereas I focused on correctness. We therefore do not pool those scores. The honest conclusion is promising relevance and a need for more examples and clearer scoring rules.



Sources:

https://github.com/geotechnicsolutions/dj-content-studio/blob/main/Examples/Comparison/20261205-094810_a97c438d/scores_angello.csv

https://github.com/geotechnicsolutions/dj-content-studio/blob/main/Examples/Comparison/20261205-094810_a97c438d/scores_moritz.csv

Limitations: 3 task pairs; one fictional artist; one event series; no blinding; full prompt workflow differs.


## Slide 10

ANGELLO • 0:45 • Total running time 6:15



This is a different experiment from the generic comparison: it demonstrates our revision loop. I asked for a shorter caption while preserving event facts and the fictional label. The system complied, but removed the musical character that made the first draft more useful to me. I preferred draft one. A successful instruction-following revision is not automatically better content. That is why the person reviews the exact text and approval never carries across regenerated versions. These are demo event facts, not a real booking or public announcement.



These excerpts are the actual terminal outputs from 8 December shared by Angello. Draft 1 and 2 both retain the coursework label. The original deck’s typo and overflowing text boxes have been repaired.


## Slide 11

MORITZ • 1:15 • Total running time 7:30



Show how the board changed from initial planning into reviewed and completed work. These two screenshots are genuine 3 December checkpoints; they are not final-day board snapshots. Open the linked board for the current state if time allows. Add your saved 5 December midpoint and final 8 December board screenshots before submission if the course requires three checkpoints.



Our WIP policy is two cards. We corrected duplicate cards and used Review to expose unfinished acceptance criteria, rather than declaring every working feature Done. Examples: checking research dates, separating announcement from performance, requiring two writing examples, and validating event confirmation separately from publication approval.



Contribution split: Angello—knowledge quality, prompts, generation and usage tracking; Moritz—loader, CLI, validation, monitor, revision flow and setup documentation. Both reviewed each other’s PRs and scored the comparison. Bhabishwor did not participate and is not included as a contributor. PROJECT_REQUIREMENTS links requirements, acceptance criteria and Trello cards; the prompt log records meaningful AI assistance and human review.



A key scope tradeoff: working text formats and human approval first; voice/video generation remains a later integration. We also accepted a documented Paris example instead of inventing a Netherlands genre match.



Board: https://trello.com/b/7JLx5ODj/dj-content-studio-ironhack-project-2

PRs: https://github.com/geotechnicsolutions/dj-content-studio/pull/2

https://github.com/geotechnicsolutions/dj-content-studio/pull/4

https://github.com/geotechnicsolutions/dj-content-studio/pull/8

https://github.com/geotechnicsolutions/dj-content-studio/pull/9


## Slide 12


## Slide 13

ANGELLO + MORITZ • 0:30 • CLOSE WITHIN THE 10-MINUTE LIMIT



We have a working text workflow across booking email, bio, Instagram caption and Reel production brief, with monitoring, revision and approved local export. OpenAI response usage is logged with cost estimates; this is not a reconciled provider invoice, and automatic logging is not yet wired to every provider or failed attempt. Our coding-agent instructions support development; AGENTS.md is not the runtime assistant.



The separate Reel example shows a previously generated shot plan, timing, on-screen text, audio direction and generation prompts; it is not a second live demo and does not render a video. The artwork is a separate ChatGPT-generated concept for the fictional demo event. The Python app did not create it, and no image API, video renderer or automatic Instagram posting is integrated. ElevenLabs preparation exists in dry-run form; no voice generation is demonstrated here.



For production, we would adapt real onboarding profiles into the same content contract, retain link ownership and provenance, test more artists and destinations, then add media generation with appropriate approvals. The reusable part is the workflow and contracts; moving Python code into the existing production architecture still requires integration work.



Final handoff: review factual details and your own speaking time. Confirm README and prompt-log PRs #11 and #6 are merged before claiming documentation is complete. End by about 9:15 with rehearsal/demo allowance.



Repository: https://github.com/geotechnicsolutions/dj-content-studio






## Slide 14

Angello

