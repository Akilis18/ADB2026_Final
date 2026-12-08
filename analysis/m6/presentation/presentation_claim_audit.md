# Presentation claim audit

Accepted manuscript commit `679fef669875b71956a6f72e53a7dc63c4bda0a9`.
Reviewed [manuscript source](../paper/report.tex), the five-page local
PDF, [claim audit](../paper/claim_audit.md), [scientific analysis](../scientific_analysis.md),
[reference review](../reference_review.md), and [figure manifest](../figure_manifest.json).
The three frozen closure JSONs under `build/m5/closure/` supply the exact
values. The [metric dictionary](../../../docs/design/m5/final_metric_dictionary.json)
defines measurement boundaries.

| Slides | Source and check | Presentation boundary |
| --- | --- | --- |
| 1–4 | Manuscript title, research matrix, two verified references, reference comparison table | Author and course details remain placeholders. The adaptation compares methods and observations within each study. |
| 5 | Accepted M3 schema and transformation contracts, manuscript Fig. 1 | Repeated facts follow from the adopted order-key partial dependency. Residual orders preserve headers without lines. |
| 6–7 | D1/D2b-1 conditions, accepted inventories, M1 toolkit report, audit and metric dictionary | Hardware described by verified logical CPUs and buffer pool. Allocation, logic, latency and throughput have separate boundaries. |
| 8 | Closure `report-tables.json:storage,storage_transitions` | Sum of clustered/data and secondary bytes. S1-to-S2 saving uses S1 as baseline. S0/S2 reversal is an observed allocation result. |
| 9, A1 | Closure redundancy, payload and native JSON tables | Verified header count × eight = non-key occurrences. Native JSON overhead uses serialized UTF-8 as denominator. No equivalence between logical facts and physical pages. |
| 10 | Closure structural totals; 66 full logical rows; 132 default physical plans | Joins 42/42/51, derived 25/12/6, nested SELECT 27/22/19 and JSON expansion 20 in S0. Categories remain unweighted. |
| 11, A2–A4 | 396 individual measured observations and 132 successful medians; closure winner table; matched Q6/Q15 and Q15 lifecycle exports | Six timeouts, all SF 1 S0 Q17/Q20. Each unavailable median reflects three timeouts. Plot marks no successful median. Relative ratios use same-query, same-scale S2 and retain sign. |
| 12, A6 | 18 formal runs and per-operation evidence | Rates use correct ÷ makespan. All 4,158 offered operations were admitted, with 4,151 correct and seven timeouts. Actual elapsed timeout time remains in denominator. |
| 13 | Six combined allocations and six rate group medians | At SF 1, S2 is smaller and faster than S0 on the two metrics. S1 trades more allocation for higher median rate than S2. No extrapolation beyond these observed group medians. |
| 14–15 | Research findings, accepted limitations and M6-B validity section | Reasonable descriptive claims only. SF 10, concurrency and sensitivity remain deferred. |
| A5 | D2a verified fixed-window feasibility results | SF 1 S0 admitted eight identities, completed six correctly within measurement, and had Q20 and Q17 timeouts in measurement and drain respectively. |

Observed min/median/max successful ops/s corroborate Slide 12 and its
figure. The table uses display rounding and the figure uses source data.

| SF | Design | Min | Median | Max |
| --- | --- | ---: | ---: | ---: |
| 0.01 | S0 | 1.99011 | 2.10242 | 2.20452 |
| 0.01 | S1 | 27.74043 | 31.70339 | 32.15449 |
| 0.01 | S2 | 31.99282 | 32.04581 | 32.25088 |
| 1 | S0 | 0.006183 | 0.008784 | 0.008796 |
| 1 | S1 | 0.106551 | 0.106808 | 0.107676 |
| 1 | S2 | 0.053812 | 0.053903 | 0.055273 |

The SF 1 S1/S2 ratio of group medians is 1.981494172371165.
The median of the three matched repetition ratios is 1.9848302064956436.
The prompt reports them as 1.981× and 1.985× and retains both definitions.

The scientific verifier independently matches all 49 publication artifact
fingerprints, all 132 recomputed latency medians, both unavailable cells,
all 18 runs, and the SF 1 dominance direction. Presentation-specific
review checked the slide values, reference identifiers, transitions,
figure names, plot dimensions, and speaking-time total. See the
[condition and preservation checkpoint](../../../docs/milestones/M6_presentation_prompt.md).
