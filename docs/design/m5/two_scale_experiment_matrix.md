# Final two-scale normalization experiment

M5-C completed storage, redundancy, logical complexity, and all
132 default execution plans. See the [formal results and
provenance](storage_redundancy_complexity_results.md). The
[formal latency evaluation](formal_latency_results.md) is complete.
The accepted D2a feasibility results motivated the
[equal-work throughput protocol](equal_work_throughput.md).
The [formal one-client results](equal_work_one_client_results.md)
complete M5. All execution gates are closed. The two fixed-duration
designs are retained as planning history. Four-client throughput and
optimizer sensitivity are deferred. See the
[consolidated results](final_experimental_results.md) for the approved
scope and reproducible handoff.

M5-B authorizes preparation for SF 0.01 and SF 1 using the six
existing MySQL databases.
The SF 10 construction gate was never passed, is outside this
experiment and remains closed. Capacity and recovery uncertainty
justify deferral. Stage A is preserved as engineering evidence.

## Research questions and design

| Question | Role | Response and planned output |
| --- | --- | --- |
| RQ1. How does database normalization affect physical storage efficiency? | Primary | Per-table and total InnoDB data and index allocation, ratios to S2, adjacent-stage deltas, and cross-scale growth. Grouped size plots and byte-count tables. |
| RQ2. How does database normalization affect logical data redundancy? | Primary | Excess order headers, non-key occurrences, canonical payload bytes, and targeted reduction after decomposition. Separate tables for native and serialized JSON. |
| RQ3. How does normalization affect query complexity? | Supporting | Unweighted vectors for all 22 queries and separate optimizer plan tables. |
| RQ4. How does normalization affect single-client query latency? | Supporting | Per-query success latency median, range and relative speedup, with completion and error counts displayed next to measured latencies. |
| RQ5. How does normalization affect single-client analytical workload throughput? | Supporting | Complete offered workload, successful operations per second, completion and timeout rates. |
| RQ6. How do the observed effects differ between SF 0.01 and SF 1? | Cross-scale | Paired descriptive comparisons of the metrics above. Inference is limited to the two observed scales and parameter sets. |

The independent variables are logical representation (S0 nested
repeating group, S1 atomic flattened, S2 decomposed relational),
scale (SF 0.01 and SF 1), and client count in throughput only.
One schema is active per throughput window. Use the existing
population, approved DDL, schema-required indexes and Q1–Q22
adaptations. Within each scale use identical source facts and
substitution parameters across all three designs. Keep the same
local MySQL version, hardware, disk, InnoDB, session SQL mode,
precision, isolation, optimizer defaults, timeouts, seed,
timing boundaries and warm-up conditions. Cross-scale comparisons
also reflect the accepted scale-specific parameter sets. Keep
energy, writes, refresh functions and new normalization algorithms
outside this study.

| Scale | S0 | S1 | S2 | Reconstructed original rows |
| --- | --- | --- | --- | ---: |
| 0.01 | `tpch_s0_sf001` (26,630) | `tpch_s1_sf001` (71,805) | `tpch_original_sf001` (86,805) | 86,805 |
| 1 | `tpch_s0_sf1` (2,660,030) | `tpch_s1_sf1` (7,161,245) | `tpch_original_sf1` (8,661,245) | 8,661,245 |

## Evidence binding and preparation commands

```powershell
& .venv/Scripts/python.exe scripts/tpch_formal_experiments.py prepare
& .venv/Scripts/python.exe scripts/tpch_formal_experiments.py inspect
```

`prepare` validates pinned generated source and query manifests,
SQL, parameter logs, canonical evidence, result files and LIMIT
candidate files. `inspect` additionally runs a read-only audit
of the six physical inventories, exact counts, keys, approved
indexes, session configuration, grants, object and lock state.
It writes a new ignored JSON report. This is an engineering
metadata snapshot, with no workload execution. Retained complete
canonical evidence plus the exact live checks suffices for B2.

SF 0.01 binds the accepted strict direct equivalence and Q15
resume. SF 1 binds strict direct equivalence and the approved
supplied-answer evidence. The runner uses retained exact typed
outputs as per-schema correctness oracles, including ordered
LIMIT companions, without replaying qualification. SF 1 S0 Q17
and Q20 remain default timeouts. Their result oracles are bound
to the separate qualification-only `derived_merge=off` retries
and exact SQL and parameter hashes. An actual default completion
must match the oracle, and a default timeout stays a timeout.
No broad requalification is required. Evidence or digest changes
block execution and require review. Formal commands remain gated.

## Storage, redundancy and query complexity

After M5-C approval, collect the final allocation and native JSON
metrics with:

```powershell
& .venv/Scripts/python.exe scripts/tpch_formal_experiments.py storage --approve storage
```

Use the same `information_schema.TABLES` method with session
statistics expiry set to zero for all six schemas. Record raw
`DATA_LENGTH`, `INDEX_LENGTH`, `DATA_FREE` and per-table sums.
Calculate relative size against same-scale S2, successive stage
deltas, and SF 1 divided by SF 0.01 for each design. Raw bytes
are authoritative. Divide by 10^6 or 10^9 for MB or GB and by
2^20 or 2^30 for MiB or GiB. Treat these as allocated database
pages. Filesystem size and canonical payload are separate metrics.
No maintenance commands are part of collection.

Calculate S1 excess headers as lines + residual orders − source
orders, and redundant non-key occurrences as eight times that
value. Report targeted S1 excess eliminated by S2. This metric
does not count all repeated values or every possible redundancy.
The S0 serializer byte totals use retained accepted evidence.
At final collection, sum `JSON_STORAGE_SIZE(lines)` in S0
and subtract the matching serialized byte total to express the
native representation difference. Keep that signed difference
separate from logical payload and InnoDB allocation.

| Retained evidence or derived count | SF 0.01 | SF 1 |
| --- | ---: | ---: |
| S1 excess headers | 45,175 | 4,501,215 |
| S1 redundant non-key occurrences | 361,400 | 36,009,720 |
| S1 redundant canonical payload bytes | 4,339,540 | 441,468,668 |
| Average line items per order | 4.011667 | 4.000810 |
| S0 accepted serialized JSON bytes | 8,975,249 | 918,506,406 |
| S0 native JSON and signed difference | Pending final collection | Pending final collection |

Use the existing structural counters for distinct base relations,
total relation references, selection, logical joins, aggregates,
nested SELECT blocks, correlated subqueries, DISTINCT, set
operations, JSON extraction, expansion, typed paths, views and
derived relations. Count structural features separately from
physical plans. Compare estimated rows, access method, chosen
index, nested loops, sort, grouping, JSON and materialization.
Maintain 22 × 3 logical entries per scale and separate default
physical matrices. The accepted default SF 1 plan summaries
include S0 Q17 and Q20 even though those queries timed out.
The three missing SF 0.01 Q15 entries were captured in M5-C.

The operator approved these exact-object grants and M5-C
verified their provisioning before capturing the plans. The
existing exact Q15 CREATE VIEW and DROP grants already suffice
for the timing lifecycle. Do not apply schema-wide grants.

```sql
GRANT SHOW VIEW ON tpch_s0_sf001.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
GRANT SHOW VIEW ON tpch_s1_sf001.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
GRANT SHOW VIEW ON tpch_original_sf001.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

For each missing plan, use the bound Q15 SQL and default session
under the same-session advisory lock. Create the exact INVOKER
view, capture `EXPLAIN FORMAT=JSON` of the bound SELECT, then
drop only the owned view and verify its absence and lock release.
Keep this targeted capture outside the timed workload.

## Timing, feasibility and acceptance

The [D0 feasibility protocol](performance_feasibility.md)
records the bounded latency block and the matched throughput
proposal for separate review.

Formal latency uses the [dedicated D1 coordinator and recovery protocol](formal_latency_recovery.md).
The one-scale shared workload entry point does not admit primary latency.

| Arm | Protocol | Budget |
| --- | --- | --- |
| Primary latency | One active client, one warm-up per query × schema × scale, three measured attempts. Seeded query order and rotated schema order, naturally warmed buffer pool. | 132 warm-ups and 396 measured attempts, 528 total. |
| Primary throughput | 1 and 4 workers, three repetitions across six groups, separate worker connections, seeded closed-loop order. | 36 windows. Five-minute warm-up and 30-minute measurement gives 21 hours before setup, feasibility and drain. |
| Supplementary sensitivity | SF 1 Q17 and Q20, three designs, `derived_merge=off`, restored afterward. | Six warm-ups and 18 measured attempts, 24 total. |
| Supplementary concurrency | Eight workers only after 4-worker success and separate escalation approval. | Outside the required 36 windows. |

Propose a matched two-minute warm-up plus 15-minute window
(10.2 hours for 36 windows), subject to feasibility and separate
approval. The prepared runner retains the original durations.
Assess query mix, active workers, and long-running operations
before adopting the shorter design. Since 900 seconds equals
the proposed shorter measurement window, assess how often
requests approach that limit and whether each arm obtains a
meaningful completion mix. If the shorter design cannot capture
a comparable mix, retain the original matched windows or revise
the workload budget by approval. Keep all 22 identities.

Before any complete run, separately authorize a matched feasibility
block at both scales and all three schemas. Check the common
900-second timeout and tail behavior using Q15, Q17, Q20 and
a fast control such as Q6 in every group under defaults. Verify
one-client correctness and cleanup before 4-worker escalation.
Require the same guardrails for every group. Preserve timeout and
drain behavior. The planned primary latency records individual
SELECT/fetch and lifecycle time, successful median/min/max and
S2-relative speedup. Report timeout, SQL error, incorrect result,
cleanup failure and completion counts. A timeout has no completed
latency. Q15 records lock wait, create, fetch, cleanup and
overall operation time separately.

Throughput counts successes admitted and completed in the
half-open measurement window. Track admitted and completed
query mix, timeouts, workload failures, outstanding work, late
drain and participating workers separately. Use median completed
window throughput within each matched group and level, divide
by the one-client rate for speedup, then divide by concurrency
for efficiency. Throughput comparison expects matched
configurations and window lengths. Keep warm-up and late drain
outside the numerator. No official TPC-H throughput or QphH.

## Resource and result contracts

Use 34 GiB disk at start for metadata and representation
collection, 45 for latency, 50 for sensitivity and 60 for
throughput. Reserve 30 GiB runtime free disk, 8 GiB available
RAM to start and 4 GiB runtime. These start margins are planning
allowances for SQL temporary growth, reports and recovery.
Reserve up to 4 GiB for any separately approved targeted
offline verification scratch. The current binding and
measurement runners reuse retained results and need no full
SQLite reconstruction. Monitor at five-second cadence during
measurement, stop new admissions under the resource floors,
cancel only verified active owned SELECTs, and reconcile before
retry. Use the A4-tested Q15 ownership, contention, session
restoration and cleanup paths. The scale layer does not alter
those mechanisms. A4 safety evidence stays applicable and a
matched feasibility block remains required.

Formal raw JSONL retains timing, outcomes and per-attempt identity.
The run JSON binds commit, scale, scope, SQL and parameter hashes,
source manifest, server and session configuration and schedule.
Per-attempt records bind worker, repetition and phase. Times
use monotonic nanoseconds and resource counters use bytes.
Window and latency summary JSON remain separate from raw attempts,
and cleanup has its own outcome record. Never generate synthetic
formal observations. Use the JSON summaries for the planned
tables and figures and retain raw evidence for audit.

Acceptance requires six verified inventories, exact workload
binding, approved M5-C resource and timing preflight, complete
attempt accounting, correct successful results, explicit
failures and timeouts, Q15 cleanup and restorable settings.
Storage, latency and single-client throughput were accepted. These
procedures remain for historical reproducibility. Further measurement,
including concurrent throughput and sensitivity, requires separate approval.
