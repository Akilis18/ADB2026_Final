# M6-C PowerPoint Copilot prompt

M6-C began on `feat/m5-formal-experiments` at the accepted M6-B
manuscript commit `679fef669875b71956a6f72e53a7dc63c4bda0a9`.
The presentation leads with physical storage and targeted logical
redundancy, then uses query complexity, latency and complete-workload
throughput to explain the trade-offs among S0, S1 and S2.

The [standalone prompt](../../analysis/m6/presentation/powerpoint_copilot_prompt.md)
specifies fifteen main slides and six optional appendix slides.
The [English slide content](../../analysis/m6/presentation/slide_content.md)
matches the prompt, and the [Traditional Chinese notes](../../analysis/m6/presentation/speaker_notes_zh_TW.md)
total 13 minutes 20 seconds. The [figure checklist](../../analysis/m6/presentation/figure_insertion_checklist.md)
maps seven primary and four appendix figures to their original PNG and
PDF names. The [generation handoff](../../analysis/m6/presentation/README.md)
describes placeholder insertion if Copilot cannot see a local file.

## Verification

- Read the accepted manuscript source and inspected the text of all five
  compiled pages. Cross-checked the final analysis, method, figures and
  evidence directly. The [presentation audit](../../analysis/m6/presentation/presentation_claim_audit.md)
  maps the key claims to their accepted sources.
- Matched the slide content in the standalone prompt and verified the
  slide counts, notes timing, 11 figure dimensions and file pairs, storage
  and rate table displays, and workload accounting.
- Verified all 49 accepted publication outputs and all three consolidated
  artifacts by SHA-256. The historical M5-C, D1, D2a, D2b-1 and closure
  exporters reproduced their accepted outputs.
- All 147 offline tests and dependency consistency passed. Retained
  evidence checks covered 484 JSON fingerprints, 126 vendor file hashes,
  both executables, A3/A4 and the archived D1 evidence.
- All experimental execution gates remained closed. There was no
  new benchmark run, figure revision, PowerPoint file, merge or push.

No repository course rubric, proposal, or mandated duration was found.
Author names/order, affiliation or institution, course section, and
presentation date remain placeholders. Stop for owner review before
creating the actual presentation.
