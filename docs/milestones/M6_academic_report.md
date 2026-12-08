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
