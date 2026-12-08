# M5 final experimental results

M5 is complete within the approved single-client scope. The study compares
S0 nested, S1 atomic flattened, and S2 decomposed relational representations
of the same verified TPC-H-derived data at SF 0.01 and SF 1. It uses MySQL
9.3.0 on one native Windows host. Storage and targeted redundancy are the
primary research objectives. Logical complexity, default optimizer plans,
single-client latency, and single-client equal-work throughput support them.

## Evidence inventory

| Evidence | Classification | Retained result |
| --- | --- | --- |
| M0–M4 and M5-B | Environment, construction, design, qualification | Six qualified populations, 132 typed oracles, source hashes, canonical invariants and 66 logical comparisons |
| A3/A4 | Engineering | Bounded and full SF 1 rollback, safety probes, resource logs, and cleanup |
| M5-C | Formal | Six physical storage snapshots, logical redundancy, native JSON, 66 structural vectors and 132 default plans |
| D0 | Supplementary feasibility | 24 attempts, comprising 22 successes and two timeouts |
| Interrupted D1 and cleanup | Aborted and engineering | First journal retained, with 12 separate successful cleanup verification operations |
| Fresh D1 | Formal | 528 outcomes, eight timeouts across measured and warm-up phases |
| D2a | Supplementary feasibility | Six fixed-window runs, 114,516 operations, two timeouts and an SF 1 S0 coverage failure |
| D2b-1 | Formal | 18 single-client runs, 4,158 offered operations, 4,151 correct completions and seven timeouts |
| Initial M5-C collection | Aborted | Identifier quoting error before view creation |

The [machine-readable evidence registry](evidence_registry.json) records
phase, scales, schemas, workloads, implementation identities, file paths,
SHA-256 fingerprints, commands, interpretation and limits. The M5-C plan
inventory contains the 132 individual path-and-digest pairs. Query and
parameter fingerprints resolve through the recorded per-scale provenance
pointers. For collections performed before checkpointing, the registry
identifies the recorded baseline and executed file fingerprint where
available. The archived D1 and qualification-only plans remain separate
from formal measurements.

## Storage, redundancy, and JSON

| SF | Design | Tables | Stored rows | Reconstructed rows | Clustered/data B | Secondary B | Combined B | Internal free B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.01 | S0 | 7 | 26,630 | 86,805 | 17,580,032 | 507,904 | 18,087,936 | 8,388,608 |
| 0.01 | S1 | 8 | 71,805 | 86,805 | 19,726,336 | 5,521,408 | 25,247,744 | 8,388,608 |
| 0.01 | S2 | 8 | 86,805 | 86,805 | 16,023,552 | 3,145,728 | 19,169,280 | 12,582,912 |
| 1 | S0 | 7 | 2,660,030 | 8,661,245 | 1,597,407,232 | 62,832,640 | 1,660,239,872 | 23,068,672 |
| 1 | S1 | 8 | 7,161,245 | 8,661,245 | 1,788,264,448 | 446,873,600 | 2,235,138,048 | 23,068,672 |
| 1 | S2 | 8 | 8,661,245 | 8,661,245 | 1,344,372,736 | 264,159,232 | 1,608,531,968 | 28,311,552 |

S1 to S2 reduces allocated bytes by 24.08% at SF 0.01 and 28.03% at
SF 1, using S1 as the denominator. Against same-scale S2, S0 is 5.64%
smaller at SF 0.01 and 3.21% larger at SF 1. Each design's SF 1
allocation divided by its pilot allocation is 91.79×, 88.53× and
83.91× for S0, S1 and S2. Per-table estimates are retained in the
export. Combined allocation is clustered/data plus secondary indexes.
Internal free bytes are reported separately. MB and GB use powers of
1,000. MiB and GiB use powers of 1,024.

| Metric | SF 0.01 | SF 1 |
| --- | ---: | ---: |
| S1 excess order headers | 45,175 | 4,501,215 |
| Repeated non-key occurrences | 361,400 | 36,009,720 |
| Repeated canonical payload (B) | 4,339,540 | 441,468,668 |
| S0 serialized JSON (B) | 8,975,249 | 918,506,406 |
| S0 native JSON (B) | 10,238,749 | 1,044,530,706 |

Excess headers are flattened line-item rows plus residual orders minus
original orders. The eight non-key fields per excess header yield the
occurrence count. Canonical payload sums the encoded repeated fields.
S2 eliminates those measured copies. Native JSON is the sum of
`JSON_STORAGE_SIZE` for the retained S0 documents. Its overhead relative
to canonical serialized UTF-8 is 14.08% and 13.72%. Neither canonical
payload nor JSON representation measurements include allocated page
overhead. [M5-C definitions and provenance](storage_redundancy_complexity_results.md)

## Query complexity and latency

The export retains all 66 logical vectors and 132 default plans, including
estimated rows and costs where available. S0/S1/S2 use 42/42/51 relational
joins, 73/80/86 relation references, 36 selections each, 41/40/40
aggregates, seven correlated subqueries each, 1/4/1 DISTINCT modifiers,
and 0/3/0 set operations. S0 uses 20 JSON expansions and 71 typed paths.
The full structural matrix preserves the other accepted categories.
No weighted complexity score is used.

D1 scheduled 396 measured attempts (390 correct, six timeouts) and
132 warm-ups (130 correct, two timeouts). SF 1 S0 Q17 and Q20 have
unavailable successful medians. Measured fastest-query median counts
for S0/S1/S2 are 1/6/15 at SF 0.01 and 5/8/9 at SF 1. Relative
latency is the design median divided by the matched S2 median.
The complete export retains successful ranges, end-to-end durations,
completion, Q15 and cross-scale ratios. Its heatmaps contain nulls
for unavailable medians. D0, the interrupted D1 run, cleanup probes,
and formal warm-ups are outside measured latency summaries.
[D1 methods and results](formal_latency_results.md)

## Throughput

| SF | S0 median correct ops/s | S1 median correct ops/s | S2 median correct ops/s |
| --- | ---: | ---: | ---: |
| 0.01 | 2.10242 | 31.70339 | 32.04581 |
| 1 | 0.008784 | 0.106808 | 0.053903 |

All 18 equal-work runs offered all 22 identities. SF 1 S0 timed out
on Q17 and Q20 in every repetition and additionally on Q9 in the third.
All seven timeout durations remain in the elapsed makespan. The 18
unrounded run rates, offered-work rates, operation counts, coverage,
and Q15 lifecycle records are preserved. The exporter reports the
ratio of group medians and the median of per-repetition ratios as
two separately named comparisons. For SF 1 S1 against S2, these are
about 1.981 and 1.985 respectively. [All formal runs](equal_work_one_client_results.md)

D2a's SF 1 S0 window admitted eight identities and completed six correctly
within measurement. Q20 timed out during the window and Q17 timed out
during drain. This motivated the complete-workload estimand. Fixed-window
rates remain supplementary and separate. [D2a feasibility evidence](throughput_feasibility.md)

## Reporting boundary

The [metric dictionary](final_metric_dictionary.json) defines denominators,
units, aggregation, inclusion and missingness. The [research matrix and
limitations register](final_research_matrix.json) trace RQ1–RQ6 to accepted
evidence and distinguish observed comparisons from plausible mechanisms.
The setting includes one engine and host, two scales, three measured
repetitions, natural cache state, and schema-required indexes. The
throughput workload uses 20 pilot cycles versus one SF 1 cycle and no
dedicated warm-up. Unisolated background verification activity remains
a timing limitation. Use descriptive comparisons for this environment.

SF 10, four-client throughput, the proposed two-worker Q15 overlap check,
and optimizer sensitivity are deferred. Recovery and execution
infrastructure is preserved with all gates closed. Eight-client
throughput, energy, write performance, and additional designs are
outside the final scope. [M6 scientific handoff](m6_handoff.md)

## Consolidated artifact verification

The exporter reproduced all three files byte for byte in a fresh
directory. Retained copies are under `build/m5/closure/`.

| Artifact | SHA-256 |
| --- | --- |
| `final-evidence.json` | `50353cc5b506e9597e5096f49520e62f7a6aa808ed46c59e1c8990db27d2869a` |
| `report-tables.json` | `813ff4f8e4dba152977bfbc133a042e83f249f44a0d1bb633f59b2fcc17fa8b4` |
| `figure-data.json` | `447050d339f9206ba0322993ebe32037c07518f0469dd9c89e62468acfcb8032` |

All 144 offline tests passed, including the 142 accepted tests and
two consolidation tests. Dependency consistency, M0 authenticated
smoke, M1 repeat comparison, and the six-target administrative
inventory and lock checks passed. All 132 typed oracles, 132 physical
plan fingerprints, 484 retained fingerprints, 126 vendor files,
both executables, and the A3/A4 and D0/D1/D2a/D2b-1 artifacts
passed preservation checks. The M5-C, D1, D2a and D2b-1 offline
exporters reproduced their accepted outputs. Closure collected no
replacement storage snapshot or benchmark measurement.
