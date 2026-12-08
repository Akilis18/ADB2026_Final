# IEEE-style paper plan and M6-B handoff

Use the scientific questions as the argument. The table and figure
numbers below refer to the M6-A artifacts. Choose the final venue
template and page budget during M6-B.

| Section | Purpose and main argument | Evidence, visuals and references | Claims to avoid |
| --- | --- | --- | --- |
| Abstract | Present the storage and redundancy trade-off and the observed full-workload performance contrast. | Two scales, three equivalent designs, S1-to-S2 allocation and targeted header counts, SF 1 throughput and timeout coverage. | Universal design ranking or official score. |
| I. Introduction | Motivate storage and fact duplication as primary questions, with performance as supporting evidence. | State RQ1–RQ6. Cite Taipalus v1 and TPC-H 3.0.1. | Exact replication. |
| II. Related Work | Compare the empirical normalization setting and the benchmark workload. | Methodology matrix, Taipalus §§3–5 and TPC-H clauses 1, 2, 4 and 5. | Cross-study absolute rates or an unverified bibliography. |
| III. Schema Design and Normalization | Explain the order-header dependency and the lossless contrast. | Figure 01, canonical invariants and constraint policy from the accepted schema specification. | A separate unsupported 4NF stage or absent residual-order handling. |
| IV. Experimental Methodology | Define the physical and logical measurements and matched timing boundaries. | Configuration table, result hashes, common default settings, latency and throughput denominators, M5 metric dictionary. | Treating fixed-window feasibility as formal data or assigning completed latency to a timeout. |
| V. Results | Answer storage and redundancy first. Follow with structure, timed outcomes, and cross-scale comparisons. | Figures 02, 04, 08, 10 and 11. Allocation/redundancy and throughput tables. Case samples and completion coverage. | Reporting winner counts as workload rates or costs as elapsed time. |
| VI. Discussion | Explain why the measured footprint and successful rate can move independently. | Allocation-component arithmetic, Q6 and Q15, Q17/Q20 timeout pair, optional Q3 and Q9. Figure 13 where space permits. | Causal attribution to a plan feature, index, cache or physical encoding without an isolated contrast. |
| VII. Threats to Validity | Delimit constructs, internal conditions, generalizability and strength of conclusions. | Four-part threats register, two scales, three repetitions and different cycle counts, successful-only latency, background activity. | Inferential significance, unsupported percentile estimates or general scaling. |
| VIII. Conclusion and Future Work | State the scoped results and the conditions under which they were observed. | Report the main allocation and targeted redundancy metrics with scoped performance findings. Preserve deferred SF 10, concurrency and sensitivity. | Claims of measured concurrent, write or energy performance. |

For a short conference-style paper, prioritize the schema diagram,
storage breakdown, SF 1 latency heatmap and throughput range figure.
Give the exact targeted redundancy and JSON results in one table.
Use a compact configuration table and a throughput/completion table.
Move individual runs, per-query tables, vector counts, additional
plan cases and remaining figures to supplementary material. The
cross-scale summary is provided by matched tables and paired panels,
so no standalone cross-scale figure repeats them.

## Handoff

- Start from the [scientific analysis](scientific_analysis.md) and
  [reference review](reference_review.md). Use the exact tokens and
  page references in the versioned sources for the bibliography.
- Use the [figure manifest](figure_manifest.json) for proposed use,
  source keys and fingerprints. Generated plots, tables and previews
  stay under ignored `build/m6/`.
- Use the complete CSVs when refining the paper's display precision.
  Preserve the two unavailable D1 successful medians, all throughput
  timeouts, both ratio aggregation methods, and the separation of D2a.
- The owner accepted the M6-A publication package after visually reviewing
  all 13 figures and matching all 49 manifest-listed checksums. Independent
  calculations confirmed the six storage totals, 132 latency-condition
  medians including unavailable values, measured timeout counts, and formal
  throughput rates.

## M6-B publication requirements

Use the accepted figures by default. Give dense figures, especially latency
heatmaps, full-width placement where needed. Inspect query IDs, legends,
colorbars, and missing-value symbols at their final typeset size.

| Figure or table | Required publication treatment |
| --- | --- |
| Figure 08, SF 1 latency | Caption the unavailable S0 Q17 and Q20 medians explicitly. Each query timed out in all three measured repetitions, leaving zero successful observations for its median. |
| Figure 09, relative latency | State that positive log₂(design median / S2 median) means slower than S2, negative means faster, and zero means equal successful medians. |
| Figure 10, completion | If included, render a publication copy with the axis label “Measured latency attempts” in place of “Measured D1 attempts.” |
| Figure 11, throughput | Caption the error bars as the observed minimum–maximum range across three repetitions. The point shows the median, and the individual repetition markers show the observed rates. |
| Figure 12, makespan | State that each SF 0.01 run offered 440 operations across 20 cycles and each SF 1 run offered 22 operations across one cycle. Both used one client. |
| Storage figures and tables | Retain exact bytes in source tables. Define 1 MiB as 1,048,576 bytes, 1 MB as 1,000,000 bytes, and 1 GB as 1,000,000,000 bytes. Use MiB for the project figures and retain the reference paper’s reported GB where cited. |

In the complexity discussion, pair the S0/S1/S2 relational join
counts (42/42/51) with derived relations (25/12/6) and nested
SELECT blocks (27/22/19). These unweighted counts describe
different structural features.

For the SF 1 storage/throughput discussion, minimize combined allocation
and maximize the group median of successful operations per second:

| Design | Combined allocation (bytes) | Median correct operations/s |
| --- | ---: | ---: |
| S0 | 1,660,239,872 | 0.008784 |
| S1 | 2,235,138,048 | 0.106808 |
| S2 | 1,608,531,968 | 0.053903 |

S1 and S2 are nondominated among the three evaluated designs. S1 has the
higher median successful rate, and S2 has the lower allocation. S2
dominates S0 because it has both lower allocation and a higher median
successful rate. Limit this Pareto statement to the observed SF 1
single-client conditions and the two displayed metrics. Use the exact
unrounded values from the closure tables for comparisons.

Write any required figure revision to a separate publication location.
Retain the original accepted files and manifest, verify the same source
binding for the revision, and record its new output SHA-256. Include any
revision and these refinements in the M6-B checkpoint together. No new
benchmarks or separate figure-correction milestone are required.
