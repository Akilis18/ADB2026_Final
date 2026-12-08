# Scientific analysis

The primary research questions concern physical storage (RQ1) and
targeted logical redundancy (RQ2). Complexity, latency, single-client
throughput, and cross-scale observations (RQ3–RQ6) explain how these
trade-offs appear in the accepted MySQL setting. The evidence is pinned
to the accepted M5 closure. See the [metric dictionary](../../docs/design/m5/final_metric_dictionary.json)
and [evidence registry](../../docs/design/m5/evidence_registry.json).

## RQ1 — Physical storage

| SF | Design | Clustered/data bytes | Secondary index bytes | Combined bytes | Combined / same-scale S2 |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.01 | S0 | 17,580,032 | 507,904 | 18,087,936 | 94.36% |
| 0.01 | S1 | 19,726,336 | 5,521,408 | 25,247,744 | 131.71% |
| 0.01 | S2 | 16,023,552 | 3,145,728 | 19,169,280 | 100% |
| 1 | S0 | 1,597,407,232 | 62,832,640 | 1,660,239,872 | 103.21% |
| 1 | S1 | 1,788,264,448 | 446,873,600 | 2,235,138,048 | 138.96% |
| 1 | S2 | 1,344,372,736 | 264,159,232 | 1,608,531,968 | 100% |

Each transition below divides the change by the combined allocation
of its starting design. The displayed ratios use exact integer inputs.

| SF | S0 → S1 | S1 → S2 | S0 → S2 |
| --- | ---: | ---: | ---: |
| 0.01 | +39.58% | −24.08% | +5.98% |
| 1 | +34.63% | −28.03% | −3.11% |

S1 is largest at both scales. Flattening expands the number of
physical rows and repeats order headers, and the S1 indexes also
occupy the most bytes. Both data and secondary index allocations
fall from S1 to S2. Against S2, S0 saves **2,637,824** secondary
bytes at SF 0.01 while consuming **1,556,480** more data bytes.
At SF 1, the secondary saving is **201,326,592** bytes, while
the data increase is **253,034,496** bytes. The component
arithmetic explains the ranking reversal. Relative page utilization,
encoding effects and other contributors within the data component
were not separately measured. Combined SF 1 / pilot ratios are
91.79×, 88.53× and 83.91× for S0, S1 and S2. Per-table and
internal free byte records remain in the report tables.

## RQ2 — Targeted logical redundancy and JSON

The adopted order key determines the eight non-key header fields.
In S1 that determinant is a proper subset of the line key. For an
order with \(l\) lines, S1 repeats its header \(l-1\) extra times
when \(l>0\). When \(l=0\), the residual-order table preserves
the header once. S2 stores one header per order. This makes the
targeted reduction a property of the verified transformation.

| SF | Excess headers | Excess non-key values | Canonical repeated payload (B) | Serialized S0 JSON (B) | Native S0 JSON (B) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.01 | 45,175 | 361,400 | 4,339,540 | 8,975,249 | 10,238,749 |
| 1 | 4,501,215 | 36,009,720 | 441,468,668 | 918,506,406 | 1,044,530,706 |

S2 removes the listed excess. Canonical bytes encode copied facts
using the accepted serialization rules, while native JSON measures
the storage representation of the S0 document. Native overhead
relative to serialized UTF-8 is 14.08% and 13.72%. InnoDB allocation
includes physical storage decisions and schema index differences.
The targeted byte counts and observed S1 to S2 savings therefore
support complementary comparisons. Other repeated attributes and
dependencies remain outside the targeted measure.

## RQ3 — Logical structure and physical plans

Across the 66 logical vectors, S0/S1/S2 reference 62/65/72 distinct
base relations summed per query and 73/80/86 relation occurrences.
Each uses 36 selections and seven correlated subqueries. Relational
join counts are 42/42/51, aggregate counts are 41/40/40, and nested
SELECT counts are 27/22/19. S0 has 20 JSON expansions and 71 typed
JSON paths. Extraction counters are zero under the accepted counting
rules, which record those expansions and typed paths separately.
S1 has four DISTINCT modifiers and three set operations. S0 and S2
each have one DISTINCT modifier and zero set operations. The CSVs
preserve every accepted operation category and logical input list.

Across the 66 plans per scale, the pilot has 125 full-scan access
entries, 82 `ref`, 72 `eq_ref`, seven `index` and one `range`.
SF 1 has 130, 65, 83, eight and one respectively. Counting repeated
entries as separate access occurrences, 18 plans per design and
scale carry a filesort flag. Nine of 66 matched pairs change an
access relation, method, index or preserved feature flag
(three S0, two S1, four S2), excluding cardinality-only changes.
The plan tables retain relevant keys, estimated rows and costs,
grouping, sorting and materialization. A single relational join
count cannot capture JSON expansion, correlation, grouping or the
physical cost of processing estimated rows.

## RQ4 — Matched single-client latency

All 396 measured attempts are retained, with **390 correct** and
**six timeouts**. Only successful measured SELECT/fetch attempts
contribute to per-query medians and ranges. Group winner counts with
completion are 1/6/15 at SF 0.01 (66/66 each) and 5/8/9 at SF 1
(60/66, 66/66, 66/66) for S0/S1/S2. Matched design median divided
by S2 median is the design/S2 latency ratio and the speedup of S2
over the design. SF 1 S0 Q17 and Q20 have no successful medians
or dependent ratios. The end-to-end durations retain the observed
timeout times in their own fields. Warm-ups, D0, the interrupted
run and cleanup probes are outside the measured summaries.
Q15 has 18 measured lifecycle records, with independent no-residue
verification in the accepted D1 checkpoint.

## RQ5 — Complete-workload productivity

All 18 runs admitted all query identities and all 4,158 operations
reached terminal accounting. There were 4,151 correct completions
and seven timeouts. SF 1 S0 completion was 20/22, 20/22 and 19/22.
All other runs had full correct completion. The throughput CSVs
preserve individual makespan, rates, operating duration, completion,
coverage, and the distinction between correct and offered rates.
The 189 Q15 lifecycles passed independent absence and ownership
checks. The one-client Q15 lock wait median was 0.263 ms and its
maximum was 0.877 ms.

Pilot S2 is descriptively ahead of S1, with overlapping observed
ranges. At SF 1, S1 has 1.981× S2's correct rate using the ratio
of group medians and 1.985× using the median of matched repetition
ratios. S2 won nine successful SF 1 query medians versus eight
for S1. A fastest-query count gives one vote per identity, while
complete-workload time includes the magnitude of the differences,
timeout exposure and execution overhead. For example, D1 Q9 at
SF 1 has a 40.739 s S1 median versus 81.620 s for S2. The complete
SF 1 S1 runs made 22 correct completions in about 204–206 s, while
S2 needed about 398–409 s. SF 1 S0 paid roughly 900 s for each
timeout without a correct completion credit. D2a separately
documents why a fixed window gave insufficient offered coverage.

## RQ6 — Cross-scale synthesis

S0 changes position relative to S2 in allocation. S1 to S2 savings
grow from 24.08% to 28.03%. Excess headers grow about 99.64× and
canonical repeated payload grows about 101.73×. Native JSON's
relative overhead declines slightly. Plan features and access
choices sometimes change while estimated cardinalities move
substantially. Q3 changes its winning design, and Q17/Q20 lose
successful S0 medians at SF 1. The S1/S2 throughput ordering also
changes. These are observations from two scales with different
scale-specific parameters and twenty versus one throughput cycles.
The naturally warmed cache condition allows carryover. The
comparisons support descriptions of these settings only.

## Selected query cases

D1 medians below are seconds, in S0/S1/S2 order. Each numerical
median summarizes three correct measured attempts. The case CSVs
contain exact nanoseconds, min/max, individual outcomes, plan
paths and binding hashes. TPC-H revision 3.0.1 defines the
business questions in clauses 2.4.3, 2.4.6, 2.4.9, 2.4.15,
2.4.17 and 2.4.20 on pages 33, 38, 43, 53, 57 and 62.

| Query | SF 0.01 medians (s) | SF 1 medians (s) | Interpretation from retained SQL structure and default plans |
| --- | --- | --- | --- |
| Q3, shipping priority | 0.009931 / 0.020166 / 0.008306 | 35.614860 / 39.270527 / 50.404003 | 1/1/2 joins. S0 expands eligible orders, S1 uses wide rows, and S2 navigates order and line tables. Customer-driven reference lookups and grouping with sorting appear at SF 1. S0 leads S2 at SF 1 while S2 leads at the pilot. |
| Q6, discount revenue forecast | 0.064194 / 0.013566 / 0.011808 | 6.871768 / 2.313506 / 1.793227 | Zero relational joins throughout. S0 scans orders and expands JSON before the aggregate, while S1 and S2 scan line-oriented rows. The SF 1 estimates show about 1.38 million outer order rows and about 5.94–5.97 million rows for atomic scans. |
| Q9, profit by nation and year | 0.212275 / 0.010191 / 0.013092 | 130.238469 / 40.738859 / 81.620162 | 4/4/5 joins. SF 1 S0 starts with an order scan and expansion. S1 and S2 use part-driven paths with different downstream joins. The third throughput repetition timed out on S0 after two successes. That variability does not isolate a mechanism. |
| Q15, top supplier | 0.108564 / 0.029346 / 0.026276 | 13.402724 / 4.964502 / 3.956463 | One relational join each. S0's retained plan contains two JSON table functions and more temporary-table flags. All designs use the same invoker-view lifecycle, with analytical fetch and lifecycle timing reported separately. |
| Q17, small-quantity revenue | 2.372143 / 0.003480 / 0.002993 | unavailable / 1.058489 / 1.058977 | One join and one correlated operation each. SF 1 S0 shows two order/JSON access paths. S1 and S2 use part-supplier index prefixes for line access. Three D1 and three formal throughput S0 attempts timed out at SF 1. |
| Q20, promotion candidate suppliers | 6.547527 / 0.003050 / 0.002912 | unavailable / 8.118744 / 7.946911 | One join and one correlated operation each. A dependent filter and subquery materialization are recorded across designs. S0 uses nested-order expansion where the atomic plans show indexed line access. Three D1 and three formal throughput S0 attempts timed out at SF 1. |

Use Q6, Q15 and the Q17/Q20 pair as primary paper cases. Q3
demonstrates ranking reversal and Q9 illustrates run variability.
The plan evidence identifies plausible repeated access work.
It does not measure which operators caused the timeouts. The
qualification-only optimizer retry records are supplementary.

## Integrated interpretation and threats

The directly observed footprints and timings support a nonmonotonic
trade-off within this environment. The measured differences and
derived ratios are reported separately from schema-established facts:
flattening copies fields determined by order key, and decomposition
restores one header per order. Page occupancy, index traversal,
materialization, JSON traversal, cache state and background activity
are plausible influences. The study does not estimate their
individual causal contributions.

| Validity dimension | Consequences |
| --- | --- |
| Construct | Physical encodings differ. Allocation metadata represents engine pages. Targeted redundancy depends on the adopted FD model and encoding. No independently defensible separate 4NF contrast exists. Logical counts and optimizer estimates have different meanings. |
| Internal | Required indexes and varied access paths are part of each implementation. Cache history is natural, throughput has no dedicated warm-up, and evidence checks and a synthetic exporter test overlapped measurement with unisolated effects. |
| External | One Windows host, one MySQL version, two scales, one client, and TPC-H-derived read-only work. The equal-work protocol adapts Taipalus's fixed-duration design. SF 10, sensitivity, concurrency, energy, and write behavior remain outside measured evidence. |
| Conclusion | Three repetitions give descriptive ranges. Timeouts censor successful latency with explicit missing cells. Throughput includes timeout time. Parameter sets and cycle budgets differ across scales. Numerical replication, official TPC-H scores, general scaling laws and universal normalization rankings are unsupported. |
