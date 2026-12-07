# M5-C storage, redundancy, and complexity results

The formal collection ran on 2026-12-07 from 08:22:01.427 to
08:22:17.699 Taipei time, based on accepted M5-B commit
`aff7c5d02fcc71852b69efc18b804c590104d4a6`.
Physical storage, logical redundancy, and query complexity are
complete for SF 0.01 and SF 1. RQ4 latency and RQ5 throughput
remain for separately approved performance work.

## Collection and provenance

```powershell
& .venv/Scripts/python.exe scripts/tpch_storage_complexity.py --approved-m5c
```

This command used the separate M5-C gate during the authorized
collection. That gate is closed after execution. The first
attempt failed on the unquoted JSON column name before Q15
creation. Its error report was retained and the corrected
collector quoted the identifier. The final collector also
provides a pure plot-ready export, applied offline to the
successful raw report.

All six schemas matched the pinned SF 0.01/SF 1 source manifests
and typed M4 workload oracles. Read-only checks verified approved
DDL, keys, indexes, exact stored counts, visible object
inventory, relevant exact Q15 privileges and free locks.
The pinned canonical verification evidence accounts for 86,805
original records at SF 0.01 and 8,661,245 at SF 1. No populations
were rebuilt. C: preflight had 178,367,213,568 bytes free
and 28,576,714,752 bytes available RAM, exceeding the 34 GiB
and 8 GiB start floors. MySQL 9.3.0, the 128 MiB InnoDB buffer
pool, the 434,110,464-byte session temporary table limit,
the 1 GiB TempTable RAM setting and common optimizer/session
configuration are recorded in the raw report.

| Artifact under `build/m5/m5c-20261207T002201425936Z/` | SHA-256 |
| --- | --- |
| `results.json` | `3d6e39b124a788d203db6488ac51a3f1b1489cb4984e6423a16b102537d464ca` |
| `plot-ready.json` | `2998160be8876c0be075b7d93a31e107ce55d0b3fa46fe766fba5422972d2105` |
| `sf001-s0-q15-explain.json` | `7f22e700b4bdfb20f186d34c559dafb09f04716a2692ded5dfc85dfb617d6ab6` |
| `sf001-s1-q15-explain.json` | `9b40febdeaabe68b94821bc2965ecf48e88c3df3796626d19a44b0ee13bf2923` |
| `sf001-s2-q15-explain.json` | `4f97c1178b23fbea310f77cbef70dde781279f6d31ce4195a62263516602598a` |

Execution-time collector SHA-256 was
`0593b5ce7d18a25681e651bcc7e77c174f0a1da44c3606e67ccf65903df5ad72`.
The retained initial error at
`build/m5/m5c-20261207T002153673332Z/failure.json` has SHA-256
`d264fadcf6e9055a4327a816dcd58397085d43f00d8e81e459766fe24a93f42c`.
The report binds every plan to its scale, exact schema, query SQL
and parameter digests, default optimizer condition, raw path
and SHA-256. It retains the observed optimizer switch for the
three new captures. Older captures use the accepted M4 default
condition and pinned report, since a complete per-plan session
switch string was unavailable. Qualification-only plans are
exported separately with their own provenance.

## RQ1 and RQ6 physical storage

The six formal snapshots used `information_schema.TABLES`
with session `information_schema_stats_expiry=0`. The per-table
inventories in the raw report preserve the exact observed metadata.
Totals sum `DATA_LENGTH` and `INDEX_LENGTH`. `DATA_FREE` is
reported separately and excluded from combined allocation.
These are allocated-page estimates. Decimal MB and GB divide
bytes by 10^6 and 10^9. Binary MiB and GiB divide by 2^20 and 2^30.

| Scale | Schema | Tables | Stored rows | Clustered/data B | Secondary B | Combined B | Internal free B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.01 | S0 | 7 | 26,630 | 17,580,032 | 507,904 | 18,087,936 | 8,388,608 |
| 0.01 | S1 | 8 | 71,805 | 19,726,336 | 5,521,408 | 25,247,744 | 8,388,608 |
| 0.01 | S2 | 8 | 86,805 | 16,023,552 | 3,145,728 | 19,169,280 | 12,582,912 |
| 1 | S0 | 7 | 2,660,030 | 1,597,407,232 | 62,832,640 | 1,660,239,872 | 23,068,672 |
| 1 | S1 | 8 | 7,161,245 | 1,788,264,448 | 446,873,600 | 2,235,138,048 | 23,068,672 |
| 1 | S2 | 8 | 8,661,245 | 1,344,372,736 | 264,159,232 | 1,608,531,968 | 28,311,552 |

| Scale | Schema | Data share | Secondary share | Combined / same-scale S2 | Bytes / reconstructed record | Combined growth from SF 0.01 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 0.01 | S0 | 97.19% | 2.81% | 94.36% | 208.37 | Reference |
| 0.01 | S1 | 78.13% | 21.87% | 131.71% | 290.86 | Reference |
| 0.01 | S2 | 83.59% | 16.41% | 100.00% | 220.83 | Reference |
| 1 | S0 | 96.22% | 3.78% | 103.21% | 191.69 | 91.79× |
| 1 | S1 | 80.01% | 19.99% | 138.96% | 258.06 | 88.53× |
| 1 | S2 | 83.58% | 16.42% | 100.00% | 185.72 | 83.91× |

For each transition the denominator is the first schema's
combined allocation. S0→S1 was **+39.58%** and **+34.63%**.
S1→S2 was **−24.08%** and **−28.03%**. S0→S2 was **+5.98%**
and **−3.11%**, respectively at SF 0.01 and SF 1.

All six totals match the historical M4 snapshots. S1 was largest
at both scales. S0 was 5.64% smaller than S2 at SF 0.01 and
3.21% larger at SF 1, each relative to S2. S0's secondary
savings outweighed its data-allocation premium only at the
pilot scale. That arithmetic accounts for this ranking under
the approved layouts. Allocated pages depend on fill, indexes,
and InnoDB statistics, and cannot isolate the causal contribution
of any one of those factors or quantify filesystem usage.

## RQ2 and RQ6 logical redundancy and native JSON

| Metric | SF 0.01 | SF 1 |
| --- | ---: | ---: |
| Original orders O | 15,000 | 1,500,000 |
| Original line items L | 60,175 | 6,001,215 |
| Residual orders E | 0 | 0 |
| Mean lines per order L/O | 4.011667 | 4.000810 |
| S1 excess header copies L + E − O | 45,175 | 4,501,215 |
| Redundant non-key occurrences 8 × copies | 361,400 | 36,009,720 |
| Exact redundant canonical payload bytes | 4,339,540 | 441,468,668 |

S2 removed all of the measured excess header copies and their
eight non-key occurrences per copy. The metric targets the
approved order-header dependency and says nothing about every
other repeated value. Counts grew about 99.64× and canonical
payload bytes grew 101.73× between the two scales.

| S0 representation metric | SF 0.01 | SF 1 |
| --- | ---: | ---: |
| Documents | 15,000 | 1,500,000 |
| Represented lines | 60,175 | 6,001,215 |
| Canonically serialized bytes | 8,975,249 | 918,506,406 |
| Native JSON bytes | 10,238,749 | 1,044,530,706 |
| Native minus serialized bytes | 1,263,500 | 126,024,300 |
| Overhead / serialized bytes | 14.08% | 13.72% |
| Native min / mean / max per document B | 147 / 682.58 / 1,283 | 148 / 696.35 / 1,327 |

The accepted canonical serializer preserves the specified text and
decimal-string encodings at both scales. Its pinned byte totals
were paired with fresh `JSON_STORAGE_SIZE` and `JSON_LENGTH`
aggregates. The count range was 1–7 line items per document at
both scales. The JSON bytes are already represented in
clustered/data allocation and are not added to it.

## RQ3 and RQ6 logical and physical query complexity

All **66 logical schema-query combinations** have the same
structural vectors at both scales. The per-query vectors and
descriptive totals are in the two JSON results. Selected totals
are below. Each entry sums the same feature over 22 queries.

| Structural count | S0 | S1 | S2 |
| --- | ---: | ---: | ---: |
| Distinct base relations, summed per query | 62 | 65 | 72 |
| Total base relation references | 73 | 80 | 86 |
| Selection clauses | 36 | 36 | 36 |
| Logical relational joins | 42 | 42 | 51 |
| Aggregate calls | 41 | 40 | 40 |
| Nested SELECT blocks | 27 | 22 | 19 |
| Correlated subqueries | 7 | 7 | 7 |
| DISTINCT modifiers | 1 | 4 | 1 |
| Set operations | 0 | 3 | 0 |
| JSON expansions | 20 | 0 | 0 |
| Typed JSON path projections | 71 | 0 | 0 |
| Derived relations | 25 | 12 | 6 |

Q3, Q5 and Q21 lose an order-to-line relational join in
S0 and S1 relative to S2. S0 needs JSON expansion in those
queries, including three expansions in Q21. The S1 header
queries Q4, Q13 and Q22 introduce DISTINCT and set operations
to reconstruct header semantics. The feature vectors retain
these substitutions without assigning a weighted score.

All **132 default plans** are bound. M4 supplied 129 plans and
M5-C captured the remaining three pilot Q15 plans using
nonexecuting `EXPLAIN FORMAT=JSON`. All three exact SHOW VIEW
grants were present. Same-session lock ownership was verified,
all view definitions used SQL SECURITY INVOKER, each EXPLAIN
recorded informational Note 1003, and each view was dropped
and the lock released. Separate connections confirmed final
object inventories and free advisory locks. The SF 1 S0 Q17 and
Q20 standalone default plans and historical default timeouts
remain distinct from their qualification-adjusted plans.

| Physical indicator across 22 queries | S0 | S1 | S2 |
| --- | ---: | ---: | ---: |
| Nested-loop edges, each scale | 67 | 49 | 58 |
| Filesort flags, each scale | 19 | 19 | 19 |
| Temporary-table flags, each scale | 48 | 33 | 26 |
| Materialized-from-subquery nodes, each scale | 6 | 10 | 6 |
| Table-function nodes, each scale | 22 | 0 | 0 |
| Duplicate-removal nodes, each scale | 0 | 3 | 0 |

The stage/query comparison marks nine cross-scale changes in the
ordered list of access nodes, access types or selected keys.
All 66 comparisons differ in that list or its estimated rows
examined per scan. For Q5 S0, SF 0.01 uses `fk_nested_customer`
to access nested orders, while SF 1 scans that relation before
the supplier lookup. Q1 S0 estimates 14,056 versus 1,380,790
rows examined for the order scan, while the JSON table estimates
two rows per scan at both scales. Q1 S0 root cost estimates
were 17,164.33 and 1,742,434.07 optimizer cost units.
The raw per-node export keeps estimated rows produced, rows
examined, sort, temporary, materialization, JSON, and cost
fields where MySQL supplies them. Missing fields remain absent.
No timing inference follows from the estimated costs or join
counts. Scale-specific parameters and optimizer statistics can
also influence the plan differences.

## Performance feasibility proposal for later review

Keep the original **five-minute warm-up + 30-minute measured
window** and proposed **two-minute warm-up + 15-minute measured
window**. Both use three repetitions, Q1–Q22, six schema/scale
groups, and 1- and 4-worker arms. The 36 windows take 21 hours
or 10.2 hours before setup, drain, and verification. The shorter
alternative remains proposed.

For a separately authorized matched latency feasibility block,
attempt Q6, Q15, Q17, and Q20 once in each of the six groups
with a single active client and the common default optimizer.
That yields 24 attempts with a nominal six-hour SELECT timeout
budget at 900 seconds each. Track result correctness, Q15
cleanup and the timed-out queries at each scale. For throughput
feasibility, propose one two-minute warm-up and 15-minute
measurement window per group at one worker, then at four after
escalation review. Twelve windows give 204 nominal minutes
before setup or drain. Keep all 22 query identities and retain
late-drain observations. Compare completion mix and worker
participation before choosing window duration. Neither feasibility
block was executed under M5-C.
