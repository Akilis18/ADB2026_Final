# M5 formal experimental protocol

The [final two-scale matrix](two_scale_experiment_matrix.md)
supersedes the SF 10 experimental plan below. The original
protocol remains the Stage A engineering record.

## Design and scope

The experimental treatment is database representation, with S0 nested
NFNF, S1 wide 1NF plus residual headers, and S2 original TPC-H (2NF
target, BCNF under the adopted business-key model). Scale is held at
SF 10 for formal comparisons. SF 0.01 and SF 1 remain descriptive
pilot and qualification evidence. Query identity is a matched block.
Client concurrency is a controlled treatment for throughput. The
primary regime uses only approved schema-required indexes.

Taipalus used IMDb data, PostgreSQL, four designs, seven read-only
queries and three one-hour runs at 48 clients. This project retains
dependency-guided schema construction, equivalent workload comparisons,
structural and plan analysis, and repeated read-only throughput.
It adapts these to generated TPC-H data, three MySQL/InnoDB schemas,
22 queries, constraint-supporting indexes and a smaller concurrency
range. Logical header-copy accounting, JSON representation size and
per-query latency are supplementary measurements. The design excludes
energy, mixed writes and a distinct 4NF stage. This is a methodological
reproduction, without official TPC-H benchmark results.
[Taipalus §§3.1–3.6](https://arxiv.org/html/2501.07449v1#S3)

| Question | Outcome | Primary comparison |
| --- | --- | --- |
| RQ1 Storage efficiency | Exact stored rows and clustered, secondary and combined allocated bytes | Per relation and per schema with comparable metadata settings |
| RQ2 Logical redundancy | Key-dependent header occurrences, excess copies, repeated attribute values and canonical redundant payload | Same original facts across representations, with JSON sizes reported separately |
| RQ3 Complexity | Structural counts and optimizer plan operators | Same query and parameters across schemas, with default and sensitivity plans labeled |
| RQ4 Individual latency | Successful execute-through-fetch latency and separate operation duration | One client, three measured attempts per query and schema, and explicit timeout counts |
| RQ5 Workload throughput | Successful query completions per second, query mix and failures | Proposed closed-loop 1, 4 and 8 clients, three matched windows, subject to feasibility |

Use the same machine, MySQL build, storage engine, schema collation,
source facts, QGEN parameter set, session options, host power policy,
network locality, client driver, concurrency and timing boundaries.
Record exceptions and resource pressure, and keep unrelated machine
work quiescent. Freeze the measured configuration before collecting
paired observations. Preflight checks and EXPLAIN use separate intervals
from timed execution. Document span, seed, artifact hashes, plan identity,
client version, configuration fingerprint, and every trial outcome.

## Correctness before timing

Generate one seed 1729 workload at SF 10. Derive all three workloads
from the same validated manifest and source SQL. Preserve M4 schema-native
rewrites, Q11's seeded SF 10 multiplier 0.0000100000, ordered limits,
values, NULL, duplicates, and exact decimal comparisons. Validate all
44 direct variant-to-S2 pairs using live S2 at the same scale and
parameters. Preserve complete candidate groups for LIMIT ties. Bind
result artifacts to SQL, parameter, timings-policy, schema and source
fingerprints. M2's SF 1 supplied-answer comparator remains separate.
If a default plan times out, record the timeout. A separately approved
qualification-only optimizer retry may establish correctness, with
separate evidence. A query without established correctness stays
explicitly ineligible for timed execution.
[M4 result contract](../m4/result_equivalence_contract.md)

## Storage, redundancy and complexity

After all schemas pass full independent reconstruction, count exact
stored rows and original reconstructed rows. Record per-relation and
per-schema DATA_LENGTH, INDEX_LENGTH, their sum, and DATA_FREE. Use one
session with information_schema_stats_expiry=0, timestamp and capture
index names and columns, page size and allocation settings. Resample
after quiescence if post-load stats are unstable. InnoDB clustered
allocation includes its primary index. DATA_FREE has its own column.
These figures estimate allocated bytes and do not establish file sizes.

For each original order, the necessary header facts are one.
For S1 excess = wide rows + residual rows − original orders. Multiply
excess by eight for repeated nonkey occurrences and sum canonical
UTF-8 payload over excess copies. Verify header equality and residual
disjointness. Report S0 deterministic serialized bytes and native
JSON_STORAGE_SIZE with minima, means, maxima and totals. Do not add
those bytes or redundant payload to clustered allocation. Preserve
the SF 0.01/SF 1 S0 versus S2 ranking reversal as an observation, with
no universal trend inferred from two populations.

Use M4 counts for base occurrences and distinct bases, WHERE/HAVING,
relational joins, JSON expansions and typed paths, DISTINCT, set
operations, aggregates, correlations and derived relations. Keep
structural counts separate from physical plan evidence. Capture
EXPLAIN FORMAT=JSON with schema, settings and fingerprint; record
lookup method, join structure, materialization, JSON functions,
sort and temporary sites, estimates, and missing plan reasons.
Use distinct outputs for default and adjusted plans. Do not compute a
weighted complexity score.
[M4 complexity method](../m4/query_complexity_methodology.md)

## Interpretation

Physical effects include JSON encoding, clustering, auto-created
FK-supporting indexes, MySQL statistics, and residual reconstruction.
Data distribution and sampled parameters limit generalization.
Small repetition counts, warm-cache variation, thermal or background
activity, a single machine, and censoring limit performance inference.
Report per-attempt outcomes, medians, min/max and matched schema
differences where both complete. Preserve individual run observations
and query-mix differences. Leave tail percentiles descriptive or omit
them with three attempts. Avoid statistical claims treating distinct
queries as interchangeable replicates.

## Stage A2 implementation boundary

The conditional Stage A acceptance keeps the primary design and the
matched optimizer sensitivity separate. Stage A2 provides guarded
MySQL adapters, not a formal experiment run. Before collecting any
measurements, independently verify all three SF 10 populations, run
the same accepted seed 1729 workload with all 44 direct comparisons,
and review query cancellation, Q15 cleanup and rollback on isolated
live targets. The gate remains closed while those observations and
separate authorities are pending.
