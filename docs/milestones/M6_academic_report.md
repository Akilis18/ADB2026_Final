# M6-B academic report

M6-B prepared the complete English paper from the accepted M6-A
analysis and publication package on `feat/m5-formal-experiments`.
The [manuscript](../../analysis/m6/paper/report.tex) uses IEEEtran
conference mode. The [paper plan](../../analysis/m6/paper_plan.md)
records the ten additional publication requirements and owner
acceptance of the original figures.

## PDF and review

Tectonic 0.17.0 compiled the manuscript to a five-page PDF,
`build/m6b/paper/report.pdf`. Its SHA-256 is
`67d33b4696fea562a8f73489b7a11ddbd6606f67acd2d27bdfab113c45c7e394`.
The PDF is retained locally outside Git. All five pages were rendered
and inspected at typeset size. The final rebuild set Times-compatible
body fonts, moved the configuration table beside the method text,
and balanced the last page. No clipped figures, unresolved citations,
or overfull boxes were found. The compiler emitted a Fontconfig
configuration message and underfull spacing diagnostics. Embedded
fonts and the final page renderings were verified.

The paper uses the original accepted schema, storage, throughput,
and two latency figures. Dense figures are full width. The text
explains unavailable medians, relative-latency signs, observed
throughput ranges, the offered counts behind makespan, and the
SF 1 Pareto comparison. Figure 10 was omitted. All 49 original
manifest-listed output fingerprints still match.

The bibliographic entries were checked against the retained PDFs
and versioned sources. Author names, order, affiliation, institution,
contact details, any course section, and any course-specific page
limit remain unconfirmed. The title page leaves authorship visibly
pending. No page limit was assumed.

## Verification

- [x] Numerical claim audit checked the three accepted closure inputs,
  six storage allocations, 132 latency cells, 18 throughput runs,
  unit conversions, and the SF 1 dominance direction.
- [x] 147 offline tests, dependency consistency, M0 authenticated
  smoke, and M1 repeat verification passed.
- [x] Read-only six-target audits, object inventories, grants, and
  free advisory locks passed. All execution gates remained closed.
- [x] Verified retained evidence, including 484 JSON fingerprints,
  126 original vendor files, both executables, all 132 typed
  oracles and 132 default physical plans.
- [x] M5-C, D1, D2a, D2b-1 and consolidated exports reproduced
  their accepted derived outputs byte for byte.
- [x] Whitespace and Git exclusions checked. No additional
  benchmark measurements, schema changes, merge, or push.

The [claim audit](../../analysis/m6/paper/claim_audit.md) and
[reproduction guide and M6-C handoff](../../analysis/m6/paper/README.md)
accompany the report. M6-C awaits owner review.

## Detailed schema revision

Revised on `feat/m5-formal-experiments` from
`0105fffdf33647761ede48e87322823e8f253ec6`, with the previous
five-page PDF and original schema drawings retained. The revised
PDF is `build/m6b/schema-revision/report.pdf` (eight pages,
SHA-256 `c3abd8861f4767afc951245cd960602c28196e1a87ef7ea793bc5964a1906339`).
The three supplemental PNGs, vector PDFs and combined diagram
PDF are in `build/m6b/schema-figures/`. The
[schema figure manifest](../../analysis/m6/schema_figure_manifest.json)
records the exact DDL, generator and output hashes. A second
generation reproduced all three PDF/PNG pairs and the combined
PDF byte for byte. The PDFs have vector paths and selectable
labels. The [build instructions](../../analysis/m6/paper/README.md)
cover regeneration and separate compilation.

| Design | Relations | Top-level columns | PK constraints | FK constraints |
| --- | ---: | ---: | ---: | ---: |
| S0 | 7 | 46 | 7 | 6 |
| S1 | 8 | 69 | 8 | 8 |
| S2 | 8 | 61 | 8 | 8 |

Compared all labels and declared edges to the three DDLs.
No schema discrepancy was found. The revised pictures mark
composite key order explicitly and highlight the changed columns.
Figures 1–4 show the original conceptual transformation and
the detailed schemas. Figures 5–7 retain storage, latency
(two accepted panels), and throughput. Tables I–V give
schema characteristics, configuration, allocation, redundancy/JSON,
and throughput. Section III distinguishes construction provenance,
normal-form reasoning, residual handling, binary losslessness
and empirical validation. Sections IV–VII link the existing
measurements to the observed structures and constraint coverage.
The [claim audit](../../analysis/m6/paper/claim_audit.md) records the
comparison. S1 had zero residual orders at both scales.

| PDF page | Visual review |
| --- | --- |
| 1 | Title, placeholder, references in text and structural table |
| 2 | Conceptual transformation, S0 labels, FD equation and caption |
| 3 | S1 fields and key markers, lossless argument and configuration table |
| 4 | S2 composite markers, allocation definitions and results transition |
| 5 | Exact allocation table, unchanged storage chart and redundancy table |
| 6 | Latency heatmaps and timeout legend, throughput table |
| 7 | Throughput ranges, discussion, threats and conclusion |
| 8 | Conclusion continuation and references, with unused white space |

Tectonic 0.17.0 compiled successfully. Checked embedded fonts,
captions, equations and reference text. There were no unresolved
references, overfull boxes or clipped content. Fontconfig and
underfull spacing diagnostics remain nonblocking.

The available 15-slide Copilot prompt agrees on representations,
findings and interpretation. The described 19-slide presentation
and English speech were unavailable locally. Both were left
untouched. The owner supplied a candidate roster. Confirm
official English names and author order, affiliation and contact
details, whether Chinese names or student IDs are allowed, and
the final-report page limit and submission rules. No rubric or
page limit was verified. The title-page author placeholder remains.

- [x] Full schema figures, DDL audit, manuscript and provenance verified.
- [x] All 147 tests, dependency consistency, historical export reproduction,
  all three closure hashes, all 49 publication hashes, vendor and binaries
  verified. Experimental gates are closed.
- [x] Original paper, publication figures, SQL and accepted results preserved.
- [ ] Owner review and metadata confirmation before submission.

## Final bibliography revision

Started from `1500151cb9d773f844cabdc21aba4694797321b5` on
`feat/m5-formal-experiments`. The three verified schema drawings,
SQL sources and 49 accepted publication artifacts retain their
fingerprints. This revision adds the six-source IEEE bibliography,
organizes related work around relational organization, denormalization
and empirical comparison, and cites exact MySQL 9.3 manual sections.
The [reference verification record](../../analysis/m6/paper/reference_verification.md)
documents the accessible full-text copies, DOI limitations and Oracle
HTML redirect. Title, abstract and experimental results are unchanged.

The final eight-page PDF is `build/m6b/final-revision/report.pdf`,
SHA-256 `d24a832c302179bd95d1ff7f1dbb38b1f4e87d782ba3cf6354dffb3d3989a4fc`.
Tectonic 0.17.0 compiled it. All six citations resolve in first-use
order. Inspection found no clipping or overlapping content.
Fonts are embedded. The log has no overfull boxes, missing
characters, or unresolved citations or cross-references. Fontconfig,
initial IEEEtran font substitution and underfull diagnostics remain.

| Page | Final visual review |
| --- | --- |
| 1 | Title, author placeholder, abstract, reference comparison and related work |
| 2 | Conceptual transformation, structural table and wide-relation dependency equation |
| 3 | Full-width S0 diagram, reconstruction proof, methodology and configuration |
| 4 | Full-width S1 diagram, measurements and redundancy discussion |
| 5 | Full-width S2 diagram, storage and redundancy tables and latency coverage |
| 6 | Storage figure, throughput table, discussion and threats |
| 7 | Full-width latency charts, timeout caption and validity limitations |
| 8 | Throughput plot, conclusion and six bibliography entries, with some unused space |

Figures 1–7 are the transformation overview, S0, S1, S2, storage,
the two-panel latency figure group, and throughput. Tables I–VI
are the reference adaptation, schema characteristics, configuration,
allocation, redundancy/JSON and throughput.

The available Copilot prompt was checked against the paper's
terminology, numbers, result qualifications and scoped conclusions.
`ADB_Final(2).pdf` and `ADB_Oral_Speech_EN_Updated.docx` were
not found in the workspace or attachment inventory. Direct review
of those versions remains pending. Author metadata and course
constraints remain unconfirmed, as documented above.

- [x] Six references verified and cited with source-access limits documented.
- [x] Detailed diagrams, ordered keys, equations, layout, and provenance verified.
- [x] 147 offline tests, dependency consistency, 484 retained fingerprints,
  vendor and executable hashes, and historical exporter reproduction passed.
- [x] Three closure files and all 49 original publication outputs passed
  fingerprint verification. Experimental gates remain closed.
- [ ] Owner review, presentation/speech comparison when available, and
  metadata confirmation before final submission.
