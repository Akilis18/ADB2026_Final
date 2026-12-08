# M6 scientific handoff

The project investigates how representation and decomposition affect
database size and repeated facts, with query complexity, elapsed latency,
and complete offered-work throughput as supporting outcomes. Use the six
research questions and evidence links in the [research matrix](final_research_matrix.json).

The experiment compares S0 nested JSON line items, S1 atomic flattened
line items with repeated headers and residual orders, and S2 decomposed
relational tables. Each design represents the same verified data at
SF 0.01 and SF 1. The study used TPC-H-derived inputs and local MySQL
9.3.0. All analytical measurements were single-client. See the [schema
specification](../m3/final_schema_specification.md) and [results](final_experimental_results.md).

Lead with the six storage allocations and targeted header duplication.
S1 is largest at both scales, while the S0/S2 storage comparison changes
direction. S2 removes the targeted S1 header copies. Keep native JSON
encoding costs separate from allocation and logical payload. Then
present the structural counts and matched default plans to contextualize
per-query timings. SF 1 S0 has two unavailable D1 success medians.
Formal SF 1 S1 throughput is about twice S2, and S0 has the lowest
successful rate at both scales. Retain all seven throughput timeouts,
including the additional final-repetition Q9 timeout.

Suggested report tables are the six physical inventories, redundancy/JSON
counts, structural operation totals, latency coverage, and the 18 workload
runs with group summaries. The 13 figure datasets cover storage breakdown,
relative storage, redundant headers/payload, JSON overhead, structural
counts, separate scale heatmaps, matched relative latency, latency
completion, throughput median and range, makespan, the storage-rate
trade-off, and cross-scale comparison. Display unavailable successful
latencies explicitly in the heatmaps. Preserve the fixed-window
feasibility observation separately when explaining the design change.

## Reproduce the tables and figures

From the repository root, with the accepted ignored artifacts restored at
the [registry paths](evidence_registry.json), choose a fresh output directory:

```powershell
& .venv/Scripts/python.exe scripts/tpch_m5_consolidate.py build/m5/report-reproduction
```

The exporter reads fingerprinted local evidence and writes the report
tables, figure datasets, and comprehensive evidence export. It requires
no MySQL connection. The [metric dictionary](final_metric_dictionary.json)
defines units, baselines and treatment of missing values.

## References to reopen in M6

- Toni Taipalus (2025), *On the effects of logical database design on
  database size, query complexity, query performance, and energy
  consumption*, arXiv:2501.07449 v1. Local copy
  `references/2501.07449v1.pdf`. Reopen its logical designs, measurement
  units, workload definitions, and fixed-duration throughput method
  before making comparisons. [Research preprint](https://arxiv.org/abs/2501.07449)
- Transaction Processing Performance Council, *TPC Benchmark H
  Standard Specification*, revision 3.0.1. Local copy
  `references/TPC-H_v3.0.1.pdf`. Reopen the schema, qualification and
  benchmark rules. [Local toolkit provenance](../../tpch_artifact_manifest.md)

Both local reference fingerprints are in the registry. Qualify all
comparisons by the adopted dependency model, two-scale scope, natural
cache state, successful-only latency summaries, 900-second SELECT
timeout, schema-specific indexes, and equal-work cycle counts.
The completed work is a TPC-H-derived course study. Keep SF 10,
concurrent throughput, and optimizer sensitivity as future work.
