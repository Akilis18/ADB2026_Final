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
- M6-B needs owner review before full drafting. Reuse the accepted
  analysis and figures without new measurements.
