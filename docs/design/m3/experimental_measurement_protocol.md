# Stage B physical policy and proposed measurement protocol

## Proposed physical policy

Use InnoDB with the accepted collation, exact numeric and date types and
original scalar widths where applicable. S2 retains its accepted eight
PKs, eight toolkit FKs and six FK-supporting secondary indexes.
S0 uses O as its clustered PK and keeps the customer reference. S1
clusters W on the original order/line pair and Z on the original order
key. Use ordinary customer FKs on W and Z and the compound PARTSUPP FK
on W. The six common relations retain their accepted keys and FKs.
Document the actual FK-created secondary indexes via metadata when
implemented. S0 nested member keys and PARTSUPP references, and S1
copy consistency and W/Z disjointness, are validation obligations
with the same logical semantics. Do not claim identical DBMS-level
enforcement. [Accepted M2 schema policy](../../milestones/M2_original_database.md#adopted-reference-schema-constraint-policy)

| Index regime | Design and interpretation |
| --- | --- |
| Schema-required only, recommended primary | PK and ordinary constraint-supporting indexes, including automatically created ones. Record equivalent validation obligations when native indexes or FK enforcement differ. Preserve the M2 endpoint without adding workload indexes. |
| Schema-required plus workload-specific, optional sensitivity comparison | Predeclare supported predicate, join or grouping access paths and comparable opportunities across schemas. Disclose key prefixes, row layout, index bytes, JSON path limitations and any generated columns. Apply a common justification rule and compare complete outcomes before approval. |

Taipalus used workload-specific secondary indexes. The recommended
primary regime prioritizes an interpretable contrast and continuity
with M2. It is an explicit methodological adaptation. Same index counts
can hide different key width, clustering and lookup paths. Record actual
index inventories and explain plans without injecting fairness by count.
[Taipalus 2025, §3.3](https://arxiv.org/html/2501.07449v1#S3.SS3)

## Protocol for later approval

| Measure | Proposed boundary or procedure |
| --- | --- |
| Number of tables and rows | Count persistent relations, including empty Z. Report exact physical rows, nested members and reconstructed fact counts separately. |
| Table, index and total storage | Use comparable InnoDB metadata under one agreed statistics policy. Record data/clustered and secondary allocated bytes and their sum. Record free extents and JSON per-value size separately if available. Label allocation estimates and timing of observation. |
| Logical redundancy | Use determinant-based copy and byte counts in the [capacity model](capacity_and_redundancy.md#counting-rules), with a fixed representation boundary and unambiguous units. |
| Logical complexity | Count base-table occurrences, explicit joins, selections, unnests and reconstructed header operations from a normalized logical representation. Report correlated blocks and per-query trees. Use the same counting rules even when a query is flattened. |
| Physical plan complexity | Capture plan operators, chosen indexes, temporary results, loop/row counts and filters separately. Use EXPLAIN/EXPLAIN ANALYZE outside primary timing runs. A change in optimizer plan is a result to explain rather than a change in logical complexity. |
| Per-query latency | One client for the primary latency run. Monotonic clock from execute through consuming all result rows, with connection setup, file writing and correctness comparisons measured separately. Report median and dispersion per query and per-suite elapsed time. |
| Read-only throughput | Optional, separately approved. Define one complete read-only query as the completed work unit and also report completed suites. Fixed client counts, schedule and durations across designs. Report failures, warm-up and timeouts. A possible sensitivity grid is 1, 4 and 8 clients after capacity evidence. |
| Database creation time | Time input transformation/encoding, schema creation, data load, index creation if separate, commit and verification as distinct phases. Save aggregate elapsed time under the same boundary. Construction and benchmark timing must remain independent. |

Use a single verified source manifest at every scale for every
schema. SF 0.01 trials check form and boundaries. SF 1 integrates all
schemas and distinguishes reference answer qualification from variant
correctness. SF 10 formal runs use the same predeclared Q1–Q22
substitution schedules for S0/S1/S2. Compare eligible order, ties,
LIMIT, arithmetic and NULL behavior before timings. Retain actual
results or reproducible checksums and a failure log.

Keep hardware, MySQL version and configuration, session isolation,
collation, client driver, index regime and concurrency fixed. Record
relevant settings. Propose a reproducible warm-cache regime with a
fixed untimed warm-up suite per schema, then at least five timed
repetitions per query using predeclared counterbalanced schema/query
order. Separate pairwise repetitions from concurrent throughput.
Cold-cache trials, if approved and reproducible, must use an equally
documented reset policy. Avoid claiming cold results when only the
client was restarted. Stop and report resource limits and timeouts.

Report S0 as a constructed, illustrative contrast. Native JSON versus
text encoding, unnesting, client conversion, enforced relational keys
and clustering can all influence measured results. A paired encoding
sensitivity study, if approved, would keep the same logical nested
facts and report its effect separately. No energy metric is included.
M2 timings remain engineering measurements. Final repetitions,
concurrency, cache policy, physical controls and SF 10 budget await
approval.
