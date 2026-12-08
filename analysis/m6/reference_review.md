# Reference review and study adaptation

## Directly inspected sources

1. Toni Taipalus, *On the effects of logical database design on database
   size, query complexity, query performance, and energy consumption*,
   arXiv:2501.07449v1, submitted 13 January 2025 UTC. The manuscript
   itself displays 14 January 2025. The retained 21-page PDF is
   `references/2501.07449v1.pdf` and its SHA-256 is
   `e5012b2543c4d8563a3b6fd56f61b8106a6302ea3ce06e22be1da81e59cfc41e`.
   Use the v1 identifier when citing the reviewed results.
   [Versioned arXiv record](https://arxiv.org/abs/2501.07449v1)
2. Transaction Processing Performance Council, *TPC Benchmark H
   (Decision Support), Standard Specification*, revision 3.0.1,
   dated 28 April 2022 in the document history on p. 5. The retained
   138-page PDF is `references/TPC-H_v3.0.1.pdf`, SHA-256
   `9274d6ee5cbb2071bbb8a2cf71716e212db01c237e3d6fd2b2e9e9014a1fa3b3`.
   Use the corporate author shown on the cover.
   [TPC specification](https://www.tpc.org/tpc_documents_current_versions/pdf/tpc-h_v3.0.1.pdf)

The retained project reference inventory identifies these two sources.
No additional proposal paper with an identifiable retained source was
found. The IMDb appendix and linked supplement are referenced only
where described by the inspected paper.

## What the sources establish

Taipalus examines storage, query complexity, throughput, and energy.
Sections 3.1–3.3 (pp. 5–9) describe a 2 December 2023 public IMDb
snapshot with 9,815,519 titles, four representations, and seven
speculative read-only user tasks. Section 3.2 distinguishes the
text-list baseline, 1NF, the targeted 2NF design that already satisfies
BCNF, and the 4NF design that decomposes identified multivalued
dependencies. The source treats its baseline as illustrative in
§5.2 (pp. 14–16). Sections 3.4–3.6 (pp. 9–10) give PostgreSQL
catalog storage with and without indexes, query trees from
`EXPLAIN ANALYZE`, and `pgbench` with 48 clients for three one-hour
runs per design. The system was hard rebooted and caches flushed
between runs. The study used an i9-13900K, 64 GB DDR5, NVMe storage,
Ubuntu Server 22.04.3 and PostgreSQL 16.1 (Table 2, p. 9).
[Versioned preprint](https://arxiv.org/abs/2501.07449v1)

Figure 2 (p. 10) shows indexed allocations of 39.6, 27.1, 24.3
and 26.0 GB across its four designs. This is about a 10% reduction
from 1NF to 2NF and about a 7% increase from 2NF to 4NF when calculated
from the displayed indexed values. The §4.1 text describes the latter
increase as 9%, so cite the figure and its denominator when using
the numeric contrast. Section 4.3 (p. 13) reports 96.557–96.590
transactions/s for 1NF, 392.545–399.452 for 2NF, and
393.790–395.726 for 4NF. Complexity rose under its counting
approach, and §5.2 reports lower energy per transaction for 2NF
relative to 1NF. Section 5.3 (pp. 15–17) limits inference to an
incomplete IMDb extract, speculated read tasks, approximately balanced
random query selection, tuned indexes, one configuration, and the
absence of write behavior. [Versioned preprint](https://arxiv.org/abs/2501.07449v1)

The TPC document specifies a decision-support benchmark rather than
a normalization experiment. Clauses 1.2–1.4 (pp. 12–18) define the
reference relations and implementation rules. Clause 2.4 catalogues
the 22 query purposes, substitutions and validation requirements.
Clauses 4.1.2 and 4.2.1 (pp. 79–80) specify the SF 1 qualification
database and DBGEN. Clauses 5.3.4 and 5.4 (pp. 95 and 98–101) define
the stream-and-refresh benchmark and official metrics. These provide
source and qualification semantics for this project. The project's
single-client complete-cycle rate is a separate experimental metric.
[TPC specification](https://www.tpc.org/tpc_documents_current_versions/pdf/tpc-h_v3.0.1.pdf)

## Reproduction and adaptation matrix

| Item | Taipalus v1 evidence | ADB2026 implementation | Classification |
| --- | --- | --- | --- |
| Motivation | §1 and §5, empirical storage, complexity and performance trade-offs | Same comparative motivation, with storage and fact duplication primary | Methodologically retained |
| Dataset | §3.1, real IMDb extract | DBGEN TPC-H-derived order/line facts, reproducible at two scales | Adapted |
| DBMS | Table 2, PostgreSQL 16.1 | MySQL 9.3.0 and InnoDB | Not directly comparable |
| Hardware and OS | Table 2, i9-13900K, 64 GB, NVMe, Ubuntu Server | One native Windows host, 20 logical CPU contexts and 128 MiB InnoDB pool in evidence | Not directly comparable |
| Original representation | §3.2, non-uniform text lists in the source baseline | S2 eight-table source, S0 derived with explicit typed JSON line arrays | Adapted |
| Normalization stages | §3.2, baseline → 1NF → 2NF/BCNF → 4NF | Nested → atomic flattening → decomposed, under adopted dependencies | Adapted |
| Dependency model | §3.2, IMDb partial FDs and independent MVDs | Order key determines header fields. Separate 4NF contrast lacks support | Adapted |
| Index and constraints | §§3.1–3.3, candidate-key indexes and query-specific secondary indexes, no PK/FK constraints | Physical PK/FK enforcement and schema-required indexes | Adapted |
| Correctness | §3.3, task-equivalent rewrites over common contents | Canonical hashes, SF 1 reference answers and exact typed results across designs | Extended |
| Storage | §3.4, catalog sizes with and without indexes | InnoDB data/clustered and secondary allocation, with internal free reported separately | Adapted |
| Logical redundancy | §4.1 uses schema and storage observations | Count repeated header facts, attributes and canonical bytes. Measure native JSON separately | Extended |
| Complexity | §3.5, selections, tables and joins from query trees | Unweighted structural vectors plus separate default plan inventory | Extended |
| Workload composition | §§3.3, 5.3, seven speculative read tasks sampled approximately uniformly | 22 analytical identities, scale-specific parameters and complete offered cycles | Adapted |
| Execution protocol | §§3.3, 3.6, default isolation, fixed one-hour runs and cache resets | Naturally warmed, matched D1 latency and equal-work workload timing | Adapted |
| Performance metrics | §4.3, average transactions/s | Correct SELECT/fetch latency and correct operations per complete makespan | Not directly comparable |
| Concurrency | §3.3, 48 clients | One client | Not reproduced |
| Energy | §§3.6, 4.4, host power from powerstat | Outside scope | Not reproduced |
| Experimental scale | §3.1, one IMDb extract | SF 0.01 and SF 1, with different parameters | Extended |
| Repetition | §3.6, three runs per design | Three formal repetitions, matched within scale | Methodologically retained |

Both studies show that changing a representation can shift storage
and performance in different directions. Their absolute performance
values have different workloads, timing boundaries, indexes, storage
engines, and concurrency. The paper should frame ADB2026 as a
methodological adaptation with an independently qualified setting.
