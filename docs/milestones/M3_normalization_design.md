# M3 — Normalization design checkpoint

## Stage A feasibility

**2026-12-06 · Gate 3A completed and accepted · Outcome C**

The accepted TPC-H facts support a reversible NFNF representation and
an atomic partial-FD contrast. No defensible third transition from a
BCNF design with independent MVD violations to 4NF was found. The
closest defensible alternative is a three-stage comparison, subject
to approval. Experimental schemas have not been implemented.

## Baseline and scope

The working tree started clean on `workspace/akilis` at accepted
M2 commit `ec1c6714fcffc76324df7af108d02c1f75b98240`, matching
`origin/workspace/akilis` and the M2 feature branch. Created
`feat/m3-normalization-design` at that commit. Local `main` is at M1
`a314aaa`. Workspace integration remains a separate decision.
The approved work was source review, dependency analysis, estimates,
and read-only inspection. It used no new database objects, data
loads, SF 10 generation, full query rewrites, or benchmarks.

| Deliverable | Evidence and outcome |
| --- | --- |
| Methodology fidelity and controls | Source locations, reference availability, method differences, proposed storage/complexity controls. [Reference methodology](../design/m3/reference_methodology.md) |
| Original relation inventory, FDs and classification | 61 columns, eight PKs and eight adopted FKs. Minimal covers and closures under Model K. BCNF under the stated model, with conditional 4NF. [Original dependency analysis](../design/m3/original_dependency_analysis.md) |
| MVD feasibility | Actual line and offer facts are correlated. Constructed product examples can satisfy an MVD by definition but introduce artificial pairings, other FDs, or excessive cardinality. [MVD feasibility](../design/m3/mvd_feasibility.md) |
| NFNF, stage sequences and preservation | A nests orders, then copies order headers into atomic lines, then projects to R. B moves the partial dependency contrast to PARTSUPP. Both use complete parent anchors. [Candidate sequences](../design/m3/candidate_normalization_sequences.md) |
| Cardinality, resources and rejected products | Offline exact grouped statistics at SF 0.01 and SF 1. Hypothetical nation pairing reaches 60,000,414 rows at SF 1. Estimates do not establish SF 10 capacity. [Cardinality and resources](../design/m3/cardinality_and_resource_analysis.md) |
| Q1–Q22 | Original relation and attribute use, member expansion, potential join removal, duplicate and correlated-query risks. [Preliminary query impact](../design/m3/preliminary_query_impact.md) |

## Evidence and commands

- Inspected `git status --short --branch`, `git branch -avv` and
  `git rev-parse`. Reviewed the accepted DDL, `dss.ddl`, `dss.ri`,
  `build.c`, `dss.h`, TPC-H 3.0.1 Clause 1 and the accepted M2 reports.
- Reviewed Taipalus v1 §§2.1, 3.1–3.6 and 5.2–5.3, Table 1 and
  Figures 1–5. The supplement page did not expose inspectable files
  and no second approved study was available in the reference directory.
- Ran project-local Python with `scripts.tpch_pilot.artifacts` on both
  scales and streamed accepted input files. Accumulated payload widths,
  membership cardinalities and participation, and estimated products
  from separate groups. Scanned Q1–Q22 for relation and attribute use.
- Opened the configured local connections and called the existing
  `verify_structure` read-only metadata helper on both M2 schemas.
  Both matched. M2 remains the source for the previously verified full
  content and qualification results.
- Checked authored Markdown for whitespace and confirmed the final Git
  inventory. No integration tests of hypothetical schemas were run.

The chosen dependency model keeps generator identities and formulas as
separately labeled evidence. Empirical uniqueness, fixed counters, and
universal participation at a particular scale are not sufficient to
promote a business constraint. The original endpoint's validated data
and eight-constraint implementation remain intact.

## Gate 3A checklist

- [x] Accepted M2 commit, artifact and live metadata baseline verified.
- [x] Original paper's methodology and deviations documented.
- [x] Original relation inventory, candidate keys, FD covers, closures and qualified normal forms analyzed.
- [x] Natural and constructed MVD candidates evaluated with recombination reasoning.
- [x] NFNF representations and four-stage alternatives evaluated.
- [x] Exact forward and reverse mappings specified for viable reduced candidates.
- [x] Candidate widths and cardinalities estimated and SF 10 risks evaluated.
- [x] Q1–Q22 adaptation feasibility and physical controls reviewed.
- [x] Negative four-stage finding and open decisions recorded.

## Stage A decisions proposed for review

Approve a reduced stage sequence before Stage B. The recommended design
is A0 → A1 → R, with A0 treated as illustrative and R labeled by its
conditional classification. B is an alternative if the order-line
contrast is unsuitable. Reject the nation product, sale–offer product
and self-grid as experimental stages. Confirm the business-key model
boundary, exact JSON representation and any encoding sensitivity
check, enforcement and matched index policy, accounting boundaries and
SF 10 capacity trial. Throughput remains subject to approval.

The only changes are the six analysis documents and this milestone
report. They are untracked and trackable on the M3 feature branch.
Nothing was staged, committed, merged or pushed during Stage A. The
user subsequently approved the reduced three-stage scope.

## Stage B final design for acceptance

**2026-12-06 · Gate 3B ready for design review**

Stage B remained on `feat/m3-normalization-design` at the accepted
M2 baseline `ec1c6714fcffc76324df7af108d02c1f75b98240`.
The starting changes consisted of seven untracked Stage A documents.
The user approved the three-stage scope and the business-key model.
This partial methodological reproduction studies NFNF → 1NF → the 2NF
target. S2 satisfies BCNF within the model. The reviewed MVD candidates
did not establish a distinct BCNF-to-4NF experiment under the examined
TPC-H semantics. That negative finding has the documented model boundary.

| Deliverable | Design decision or evidence |
| --- | --- |
| [Final schema and codec](../design/m3/final_schema_specification.md) | S0 holds complete headers and JSON line collections. S1 uses wide atomic lines and preserves only zero-line headers in a residual relation. S2 is the accepted reference. |
| [Forward and reverse contracts](../design/m3/transformation_contracts.md) | Exact reconstruction for all eight relations, disjoint order anchors, and independently verified line multiplicity. |
| [Redundancy and capacity](../design/m3/capacity_and_redundancy.md) | Determinant-based copy accounting, exact accepted counts and SF 10 sensitivity scenarios. |
| [Q1–Q22 matrix](../design/m3/query_impact_matrix.md) | Per-schema access paths, order/line grain, joins and expansion risks, ordering and limits, and Q15 lifecycle. |
| [Physical and measurement proposal](../design/m3/experimental_measurement_protocol.md) | Constraint-supporting indexes as the primary regime, candidate matched workload indexes as a sensitivity regime, and explicit correctness, timing and storage boundaries. |

### Decision register

| Status | Decision |
| --- | --- |
| Accepted | Three stages, Model K, no distinct S4, unchanged M2 databases, no energy measurement, and approved SF 0.01/1/10 roles. |
| Recommended for acceptance | ORDERS–LINEITEM only, native compact JSON in S0, residual order headers in S1, original S2, primary schema-required index policy. |
| Explicit assumptions | The business-key model treats generator properties separately. The codec is reversible for represented documents. Its physical capacity is bounded by MySQL/client limits. The observed datasets have no zero-line orders, and the design still preserves those orders. |
| Unresolved | SF 1 trial outcomes and physical feasibility at SF 10, final JSON bounds and strict typing tests, benchmark repetition/cache/concurrency policy, and whether workload-index and encoding sensitivity comparisons are needed. |

The comparison retains the previously disclosed unavailable supplement
files and second approved reference, different data and DBMS, constructed
NFNF baseline, and enforcement/index-policy differences from Taipalus.
The earlier rejected MVD and Cartesian-product evidence remains in the
Gate 3A documents.

### Verification and Stage C plan

- Checked branch and accepted HEAD with `git status` and `git rev-parse`.
  Reviewed the Stage A inventory, dependencies and query analysis. Used
  the existing accepted data and M2 evidence.
- Ran a read-only local Python scan of ORDERS from both accepted source
  directories. Summed each field's bytes and reconciled the result with
  the Gate 3A line-weighted header bytes and exact row counts. Inspected
  ORDER BY and LIMIT in the accepted adapted SF 1 SQL text. No query was
  executed as part of this review.
- Checked authored Markdown whitespace, internal file links, the
  completeness of the 22-query table, and Git status. No executable
  code changed. Future implementation and workload correctness remain
  **NOT RUN**.

After approval, Stage C would first implement the transform and inverse
with explicit schema/manifest guards. Test zero-line orders,
nonparticipating entities, duplicate keys, bad exact data, oversized
documents, mixed header copies and rollback using offline fixtures.
Obtain separate provisioning approval for isolated new targets. Load
SF 0.01 and verify exact reconstructed facts with the M2 comparator,
then obtain approval for a bounded SF 1 capacity trial and record
observed storage, scratch, memory and timings. Carry the verified
reconstruction into M4 for full query adaptation. Preserve a separate
authorization gate for SF 10 and formal experiments.

### Gate 3B checklist

- [x] Approved three-stage scope, Model K boundary, partial reproduction and distinct S4 exclusion documented.
- [x] Complete S0 and S1 layouts, JSON recommendation, header preservation choice, FD proofs and unchanged S2 specified.
- [x] Forward/reverse contracts, nonparticipation and exact equivalence requirements specified.
- [x] Constraint/index policies and formal logical redundancy examples documented.
- [x] Exact observed cardinalities, SF 10 resource scenarios and a bounded SF 1 trial plan provided.
- [x] All 22 queries reviewed, preliminary protocol and methodological limitations documented.
- [x] Stage C implementation plan and approval decisions identified.

Five Stage B specifications were added, three earlier design files now
link to them, and this report was updated. All M3 documents remain
untracked on the feature branch. No schema was constructed, no data or
privilege was modified, and nothing was staged, committed or pushed.
Stage C and M4 await separate approval.

## Stage C implementation and pre-provisioning checkpoint

The user accepted Gate 3B and authorized implementation and SF 0.01
pilot loads after manual provisioning. Work continues on
`feat/m3-normalization-design` at M2 baseline
`ec1c6714fcffc76324df7af108d02c1f75b98240`. Gate 3C is **BLOCKED** at
target access. Both variant schema connections returned MySQL error 1044
with the existing loader credentials. This does not establish whether the
schemas exist. Follow the [Workbench provisioning guide](../design/m3/pilot_provisioning.md)
with the administrator account. No variant DDL or inserts were executed.

The [S0 DDL](../../sql/variants/s0/schema.sql) defines seven base tables.
NESTED_ORDERS preserves the header, customer FK, primary key, and native
non-null JSON with an array check. Line identity, complete positional
fields, exact typed values, and valid supplier-part pairings are checked
by reconstruction. The [S1 DDL](../../sql/variants/s1/schema.sql) defines
eight tables. WIDE_LINEITEM retains the original composite line key,
customer and supplier-part references, and eight copied header values.
RESIDUAL_ORDERS anchors zero-line orders and retains its customer FK.
The verifier enforces header consistency and disjointness. Both DDLs keep
the six common InnoDB tables byte-for-byte and use only primary and
FK-required indexes. Live target metadata remains **NOT RUN**.

[The variant utility](../../scripts/tpch_variants.py) streams accepted
source rows by order and uses bounded insert batches. It checks pinned
manifest and reference evidence, re-verifies S2 read-only, guards exact
pilot targets, acquires an advisory lock, and rejects existing objects.
Data changes roll back on precommit failure. DDL can persist after a
failed data transaction and requires separate recovery approval.
Verification reconstructs independently with SQL JSON_TABLE and Python
structural checks for S0, and with ordered header grouping and a disjoint
merge for S1. Comparison uses canonical row bytes in original key order.

### Direct evidence

| Check | Result |
| --- | --- |
| Live read-only S2 reconstruction | All eight hashes and 86,805 rows matched accepted M2 evidence. Confirmed 500 customers without orders and zero orders without lines. |
| Native MySQL JSON expression and JSON_TABLE probe | Exact maximum DECIMAL(15,2), negative decimal, zero, leap day, Unicode, escaped and trailing text. A 141-byte UTF-8 document used 163 native JSON bytes. Empty array expanded to zero rows. max_allowed_packet was 67,108,864 bytes. Target-table JSON behavior remains unverified. |
| Offline forward and reverse on accepted files | Both transformations matched all eight accepted hashes over 86,805 records each. |
| Offline S0 input metrics | 15,000 nested headers, 60,175 lines, zero empty arrays, 8,975,249 serialized JSON bytes, 1,139-byte maximum, seven-member maximum. |
| Offline S1 input metrics | 60,175 wide rows, zero residual rows, 45,175 excess header copies, 361,400 redundant nonkey values and 4,339,540 canonical scalar UTF-8 payload bytes. |
| Live resource snapshot | MySQL data and workspace both on C:, 190,782,078,976 bytes free, with 34,206,146,560 bytes of available physical memory at sampling time. |
| Regressions | 40 offline tests, dependency consistency, authenticated M0 smoke, M1 repeat comparison, and all 126 vendor source hashes passed. |

| Original relation | S0 offline match | S1 offline match | Live S0/S1 comparison |
| --- | ---: | ---: | --- |
| REGION | 5 | 5 | NOT RUN |
| NATION | 25 | 25 | NOT RUN |
| SUPPLIER | 100 | 100 | NOT RUN |
| CUSTOMER | 1,500 | 1,500 | NOT RUN |
| PART | 2,000 | 2,000 | NOT RUN |
| PARTSUPP | 8,000 | 8,000 | NOT RUN |
| ORDERS | 15,000 | 15,000 | NOT RUN |
| LINEITEM | 60,175 | 60,175 | NOT RUN |

The S2 verifier used a read-only snapshot and left the original pilot
reports in place. The accepted verifier report SHA-256 remains
`3d66f0b618fa89cca60dc36430e802c6fe992428137ad5b494cc8e2f804efb3a`.
Offline payload numbers characterize source-derived representations.
Variant insert/commit, engine JSON storage, InnoDB allocation, index
metadata, resource peaks, and postcommit reconstructions remain **NOT RUN**.

### Remaining pilot steps and SF 1 plan

After empty targets and grants are confirmed, run `scripts/tpch_variants.py`
once with `load` and then separately with `verify` for each matching
`--stage s0|s1 --scale-factor 0.01 --schema <target>` pair. Preserve the
timestamped reports under ignored `build/m3/`; on failure retain DDL,
record transaction outcome, and review before retry. Reconfirm S2 before
closing the gate.

A separately authorized SF 1 trial would reuse the M2-qualified source.
It would process 1.5 million S0 documents and 6,001,215 S1 wide rows.
Gate 3B projected about 1.24 GB and 1.41 GB of logical representation,
respectively. Those figures exclude engine and index allocation, redo,
undo, temporary SQL sort space and comparison scratch. Collect both
physical SF 0.01 measurements before setting an SF 1 disk budget.
Replace in-memory relation sorting and buffered residual reads with a
disk-backed canonical index or bounded ordered streams before SF 1.
Measure client round-trip overhead of single-document inserts on a
bounded sample; batch by both row and packet-byte limits if needed.
Measure JSON_TABLE sorting/spill, peak working set, temporary file
growth and redo/undo headroom. Review explicit restart/recovery for
transaction failure and confirm all eight hashes, exact keys and
nonparticipation before evaluating SF 10 readiness.

### Gate 3C checklist

- [x] Approved DDL, constraint and required-index policy implemented and reviewed offline.
- [x] Exact JSON values, empty-order behavior and malformed input verified with fixtures; native read-only JSON probe passed.
- [x] Forward and reverse transforms matched all eight actual source hashes offline, including consistent S1 copies and residual disjointness.
- [x] Offline suite, existing regressions and read-only accepted S2 content verification passed.
- [x] Bounded SF 1 capacity plan prepared, pending physical pilot inputs.
- [ ] Empty targets and grants confirmed by administrator and authenticated loader.
- [ ] Both variants populated and committed with separate diagnostics.
- [ ] Both live reconstructions preserve all keys, hashes, 86,805 records and 500 customers without orders.
- [ ] Physical allocation, live redundancy and resource samples recorded.

Stage C adds two DDL files, the variant utility, its tests and
the provisioning guide, and extends this report. Stage A and B design
files remain present in the unstaged M3 working tree.

## Stage C live resume checkpoint

Gate 3C remains **BLOCKED** after a partial S0 schema creation. The
user confirmed administrator provisioning and zero tables, views,
triggers, routines, and events in both targets before the attempt.
Direct preflight authenticated the loader on both exact schemas,
matched the required grants, confirmed empty table/view inventory,
strict mode and FK enforcement, and acquired and released the
advisory lock on each. Both schema defaults were utf8mb4 with
utf8mb4_0900_bin. The workspace and MySQL data volume were both C:
with 190,528,839,680 bytes free. Approximately 33.65 GB of physical
memory was available. The pinned manifest and all eight live S2
hashes matched, including 500 customers without orders.

The actual command was:

```powershell
& .venv/Scripts/python.exe scripts/tpch_variants.py load --stage s0 --scale-factor 0.01 --schema tpch_s0_sf001
```

The command exited 1 after 3.578 seconds of diagnostic wall time.
The preserved report is
`build/m3/s0-load-20261206T043636171718Z.json`. MySQL error
1064 (SQLSTATE 42000) occurred during NESTED_ORDERS creation.
The data transaction status is `not_started`. No inserts occurred.
MySQL retained REGION, PART, NATION, SUPPLIER, CUSTOMER, and PARTSUPP.
Direct inspection confirmed each retained table has zero rows and
matches the approved common column and key metadata. NESTED_ORDERS
is absent. S1 is empty and its population command was not executed.
Both locks were free after the failure.

MySQL's keyword metadata identifies LINES as reserved. The S0 DDL,
JSON check expression and verifier now quote the existing identifier.
A live read-only expression confirmed quoted access and JSON type
evaluation. The corrected table creation remains **NOT RUN**.
Initial load continues to reject targets with existing tables.
The proposed non-destructive recovery requires separate approval:
acquire the S0 lock, revalidate the six retained definitions,
zero rows and administrator object inventory, create only the
missing NESTED_ORDERS relation, and proceed through the same
precommit and independent postcommit verification. Preserve the
original failure report. Only after S0 passes, run the initial S1
load and independent verifier.

### Storage evidence at the failure checkpoint

Live S2 estimates were sampled with session statistics expiry set to
zero. Values are InnoDB metadata allocation estimates in bytes.

| S2 relation | Exact rows | Clustered | Secondary | Combined | Data free |
| --- | ---: | ---: | ---: | ---: | ---: |
| CUSTOMER | 1,500 | 327,680 | 49,152 | 376,832 | 0 |
| LINEITEM | 60,175 | 9,977,856 | 2,637,824 | 12,615,680 | 4,194,304 |
| NATION | 25 | 16,384 | 16,384 | 32,768 | 0 |
| ORDERS | 15,000 | 2,637,824 | 278,528 | 2,916,352 | 4,194,304 |
| PART | 2,000 | 360,448 | 0 | 360,448 | 0 |
| PARTSUPP | 8,000 | 2,637,824 | 147,456 | 2,785,280 | 4,194,304 |
| REGION | 5 | 16,384 | 0 | 16,384 | 0 |
| SUPPLIER | 100 | 49,152 | 16,384 | 65,536 | 0 |
| Total | 86,805 | 16,023,552 | 3,145,728 | 19,169,280 | — |

S2 retains eight primary and six FK-supporting secondary indexes.
The six empty S0 tables allocated 98,304 clustered and 65,536
secondary bytes in total. S1 had no base tables. These states
provide no physical comparison of populated variants. Native JSON
statistics, live S1 redundancy, all 16 postcommit comparisons and
variant allocation measurements remain **NOT RUN**.

### Gate 3C resume checklist

- [x] Provisioning and preflight passed before the initial attempt.
- [x] Failure report preserved and retained table state inspected.
- [x] Read-only S2 integrity and original pilot report hashes rechecked.
- [x] 40 offline tests, pip check, M0 smoke, M1 repeat, vendor hashes and Git hygiene passed.
- [ ] S0 recovery approved and completed with a committed population.
- [ ] S1 population committed after verified S0.
- [ ] Both live reconstructions, all 16 hashes and all representation invariants verified.
- [ ] Populated JSON, redundancy and three-schema physical allocation measurements completed.
- [ ] SF 1 capacity floors refined with observed pilot data and verification costs.

## Final Gate 3C recovery and live verification

Gate 3C is **PASS**, ready for acceptance review. The user explicitly
authorized partial S0 DDL recovery. The original administrator inventory
was user-confirmed before the failed DDL attempt. It remains the
administrator evidence for object categories with limited loader
visibility because the recorded attempt issued only known table DDL
and no data writes. The recovery checked visible trigger, routine and
event counts again, as well as the absence of a conflicting visible
writer. Advisory locks coordinate cooperating project processes only.

On one locked connection, recovery authenticated the approved loader,
verified its exact grant, strict mode and FK enforcement, checked the
pinned source, and verified the exact six approved retained base tables,
their columns, engine, keys, referential actions and indexes. Each had
zero rows. At start, C: had 190,518,067,200 free bytes and available
physical memory was 33,976,086,528 bytes. The pilot guard required disk
headroom of 16 times raw source bytes and 512 MiB available memory.

The original syntax failure is preserved. MySQL marks LINES reserved.
The approved name remains in the schema, quoted wherever used in DDL,
array checks, reads, JSON_TABLE and storage queries. Inserts use positional
values and therefore do not reference the identifier. Recovery executed
only the corrected NESTED_ORDERS DDL, with its implicit DDL commit.
After verifying the seven empty tables, data loading started a separate
transaction. The default load guard still rejects existing objects.

Commands below were executed in sequence. The second load followed
successful S0 postcommit verification.

~~~powershell
& .venv/Scripts/python.exe scripts/tpch_variants.py load --stage s0 --scale-factor 0.01 --schema tpch_s0_sf001 --recover-partial-s0-ddl
& .venv/Scripts/python.exe scripts/tpch_variants.py verify --stage s0 --scale-factor 0.01 --schema tpch_s0_sf001
& .venv/Scripts/python.exe scripts/tpch_variants.py load --stage s1 --scale-factor 0.01 --schema tpch_s1_sf001
& .venv/Scripts/python.exe scripts/tpch_variants.py verify --stage s1 --scale-factor 0.01 --schema tpch_s1_sf001
~~~

| Evidence | S0 recovery | S1 initial load |
| --- | ---: | ---: |
| Inserted stored records | 26,630 | 71,805 |
| Orders/lines representation | 15,000 documents; 60,175 lines | 60,175 wide rows; 0 residual headers |
| Insert warnings | 0 | 0 |
| Data outcome and lock | Committed; released | Committed; released |
| Load command wall seconds | 12.590 | 13.220 |
| Cumulative transform and insert seconds | 4.899 | 4.873 |
| Cumulative insert seconds | 3.503 | 3.747 |
| Separately measured encoding seconds | 0.588 | ? |
| Precommit verification seconds | 4.559 | 4.198 |
| Independent reconstruction seconds | 4.954 | 4.340 |

These are engineering observations. Global redo counters increased
17,591,296 and 28,299,776 bytes across the respective load windows and
can include other server activity. Free disk after measurements was
about 190.41 GB, with about 33.95 GB physical memory available. These
are sampled values, without peak working-set or temporary-spill attribution.

Reports under ignored build/m3/ preserve the exact S0 DDL, row and
warning counts per relation, resource samples and lock status:
s0-load-20261206T044641183261Z.json, s0-verify-20261206T044710281732Z.json,
s1-load-20261206T044722256885Z.json and s1-verify-20261206T044735635984Z.json.
The original failed report SHA-256 remains
22ee971d2c0465bb8e0a73742941b762c6360925a419c03aaa2852313f1ab37d.

### Independent postcommit results

Both read-only verifiers compared every reconstructed row in original
key order with the accepted source. This establishes the exact keys,
multiplicities and canonical values, including customer participation
and valid supplier-part pairings. Separate live queries confirmed 500
customers without orders in each of the three schemas. S0 decoded and
typed-extracted all stored JSON records. S1 checked identical header
copies and disjoint residual/header identities.

| Original relation | Rows per variant | Accepted ordered canonical SHA-256 | S0 | S1 |
| --- | ---: | --- | --- | --- |
| REGION | 5 | 6bdf964235aa1f647f64b9c8b957e45f38178bb08880560943501ec3e36b3b26 | Match | Match |
| PART | 2,000 | 417600c66f2c9455960627b985d65ecab2fc04f69f61c4de73e0bbec621181ce | Match | Match |
| NATION | 25 | 888533fb0e22d227d5f1beb45fb692e1a10b2788335d9760eaaae0c6931d1a41 | Match | Match |
| SUPPLIER | 100 | 575d785e5652b74568449272a37ef0a9292417d073a4b0cccc652ab4fca5c147 | Match | Match |
| CUSTOMER | 1,500 | 154067a721f9700fc976d7082f64c3da1cfd964ffc02d063c7915512bcfeeabd | Match | Match |
| PARTSUPP | 8,000 | 61ae52a4a6f722d70e7c12b5c9cf88392d1c337096e643c777479fb675bb632c | Match | Match |
| ORDERS | 15,000 | 463690586a8eef3cf6fb8708fdf43dec9d20efff362b35ac4cf25b025846d03f | Match | Match |
| LINEITEM | 60,175 | 7cfaa06ac2a727cb60fe710cada37a83b5d891b998948f1eeb014eef223aa0d9 | Match | Match |

### Representation and allocation

S0 held 15,000 JSON documents and expanded to 60,175 lines. Array
length minimum/mean/maximum was 1 / 4.0117 / 7, with no empty arrays.
Deterministic serialized size in bytes was 123 / 598.35 / 1,139,
totaling 8,975,249 bytes. Native JSON size in bytes was
147 / 682.58 / 1,283, totaling 10,238,749 bytes. Native documents
used 1,263,500 more bytes than the serialized payload (14.08%).
These native document sizes are distinct from full InnoDB allocation.

S1 stored 60,175 header occurrences. The committed relation had
45,175 excess copies, 361,400 redundant nonkey values and 4,339,540
canonical UTF-8 bytes of redundant payload. S0 held one header per
order. S2 retains ORDERS as the reference and also holds one header
per order.

All base tables are InnoDB with utf8mb4_0900_bin. Actual definitions,
column widths, nullability, key columns and foreign keys matched the
approved designs. The six common tables share the five original FKs
and four supporting secondary indexes (nation, supplier, customer,
and partsupp). S0 has seven primary indexes, six FKs, and five
secondary indexes. It adds the nested customer FK and supporting
index and an enforced JSON array check. S1 has eight primary indexes,
eight FKs, and seven secondary indexes. Wide lines use ordered PK
(l_orderkey, l_linenumber), customer and compound PARTSUPP FKs and
their indexes. Residual headers use the order PK and indexed customer
FK. S2 has eight primary indexes, eight FKs and six secondary indexes.
Its LINEITEM order FK is covered by the primary key and the PARTSUPP FK
uses a two-column secondary index. S0 member shape, identities and
supplier-part references and S1 header consistency and residual
disjointness are reconstruction obligations.

The later common snapshot used session-only statistics expiry zero,
exact COUNT(*) and no maintenance operation. Early figures after
commit underreported newly populated relation allocation, so the
figures below use the later common snapshot. Values are logical
metadata allocation estimates, not independently measured file sizes.

| Schema / relation | Exact stored rows | Clustered bytes | Secondary bytes | Combined bytes | Data free bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| S0 / customer | 1,500 | 327,680 | 49,152 | 376,832 | 0 |
| S0 / nation | 25 | 16,384 | 16,384 | 32,768 | 0 |
| S0 / nested_orders | 15,000 | 14,172,160 | 278,528 | 14,450,688 | 4,194,304 |
| S0 / part | 2,000 | 360,448 | 0 | 360,448 | 0 |
| S0 / partsupp | 8,000 | 2,637,824 | 147,456 | 2,785,280 | 4,194,304 |
| S0 / region | 5 | 16,384 | 0 | 16,384 | 0 |
| S0 / supplier | 100 | 49,152 | 16,384 | 65,536 | 0 |
| **S0 total** | **26,630** | **17,580,032** | **507,904** | **18,087,936** | 8,388,608 |
| S1 / customer | 1,500 | 327,680 | 49,152 | 376,832 | 0 |
| S1 / nation | 25 | 16,384 | 16,384 | 32,768 | 0 |
| S1 / part | 2,000 | 360,448 | 0 | 360,448 | 0 |
| S1 / partsupp | 8,000 | 2,637,824 | 147,456 | 2,785,280 | 4,194,304 |
| S1 / region | 5 | 16,384 | 0 | 16,384 | 0 |
| S1 / residual_orders | 0 | 16,384 | 16,384 | 32,768 | 0 |
| S1 / supplier | 100 | 49,152 | 16,384 | 65,536 | 0 |
| S1 / wide_lineitem | 60,175 | 16,302,080 | 5,275,648 | 21,577,728 | 4,194,304 |
| **S1 total** | **71,805** | **19,726,336** | **5,521,408** | **25,247,744** | 8,388,608 |
| S2 / customer | 1,500 | 327,680 | 49,152 | 376,832 | 0 |
| S2 / lineitem | 60,175 | 9,977,856 | 2,637,824 | 12,615,680 | 4,194,304 |
| S2 / nation | 25 | 16,384 | 16,384 | 32,768 | 0 |
| S2 / orders | 15,000 | 2,637,824 | 278,528 | 2,916,352 | 4,194,304 |
| S2 / part | 2,000 | 360,448 | 0 | 360,448 | 0 |
| S2 / partsupp | 8,000 | 2,637,824 | 147,456 | 2,785,280 | 4,194,304 |
| S2 / region | 5 | 16,384 | 0 | 16,384 | 0 |
| S2 / supplier | 100 | 49,152 | 16,384 | 65,536 | 0 |
| **S2 total** | **86,805** | **16,023,552** | **3,145,728** | **19,169,280** | 12,582,912 |

The ignored metadata report pilot-metadata-20261206T044809973462Z.json includes full live DDL,
index columns, resource samples and exact counts for all three schemas.

### Proposed bounded SF 1 capacity trial

Reuse the qualified M2 SF 1 source and pin its manifest. Expect 1.5
million S0 documents and 6,001,215 S1 wide rows. A rough 100-fold
screening estimate gives 1.81 GB S0 and 2.52 GB S1 allocated, and
1.02 GB of S0 native JSON documents. Allocation, indexes, undo and redo
can scale differently, so use these figures for budget screening only.
Gate 3B projects about 441 MB of S1 excess header payload.

Before approval, replace Python relation sorting and buffered residual
reads with an ordered cursor and a bounded cache or disk-backed
canonical key/value comparison. Start with a 64 MiB verification cache,
at least 8 GiB available scratch and a 4 GiB host available-memory
floor. Propose at least 30 GiB free on the shared workspace/server
volume before starting, including 8 GiB scratch, final allocation for
both variants, and headroom for server temporary files and transaction
logs. Recalculate after a bounded sample verifies observed scratch and
redo/undo growth. Pause before the next phase if free disk drops below
15 GiB or memory below 2 GiB, if growth projects crossing either floor
before commit or rollback, or if packet, lock, SQL warning or integrity
checks fail. These are proposed engineering limits for the trial.

Measure S0 encode and expansion separately, including SQL sort and spill.
Batch by encoded byte budget as well as row count and leave headroom
for SQL escaping and protocol limits. Measure client and server
resources, redo/undo growth, insert and commit separately. Run one
schema at a time and preserve the same data transaction policy while
it remains within the measured budget. Before enabling any new
checkpoint strategy, specify atomicity and an explicit restart plan.
On failure retain DDL and reports, reconcile uncertain transaction
outcomes read-only, and review before any retry. Independently compare
every original key and value after commit. The trial requires separate
authorization.

### Final Gate 3C acceptance checklist

- [x] Both targets provisioned and guarded. S0 recovered by adding only the missing table.
- [x] Both loads committed with zero insertion warnings and both locks released.
- [x] Both independent reconstructions matched all eight relations and all 16 hashes, with 86,805 records per variant.
- [x] Each schema preserved 500 customers without orders. JSON extraction and S1 residual/consistency checks passed.
- [x] Actual schema, constraints, index policy, redundancy and common storage snapshot recorded.
- [x] S2 read-only integrity verified. All four original M2 pilot report hashes remained unchanged.
- [x] 51 offline tests, pip check, M0 authenticated smoke, M1 repeat comparison, 126 vendor hashes and Git hygiene passed.
- [x] SF 1 capacity-trial proposal prepared.

The feature branch remains at the accepted M2 baseline. The M3 files
remain unstaged. No larger-scale variant trial or workload phase started.

## Final Git checkpoint

The user accepted Gate 3C and authorized a local milestone commit.
Checkpoint review reconciled both retained load and postcommit reports
with the accepted source, checked the later metadata snapshot, and
reverified all eight S2 hashes and 500 customers without orders in a
read-only snapshot. All four original M2 pilot reports and the original
S0 failure report retained their recorded hashes. The 51-test suite,
dependency check, M0 authenticated smoke test, M1 repeat comparison,
126 vendor hashes, local documentation links, and Git hygiene passed.
Generated evidence remains local. The integration target is
`workspace/akilis`, the established M2 integration branch.

The SF 0.01 allocation and timing results are preliminary engineering
observations. M4 still needs equivalence checks for the full Q1–Q22
workload, including JSON typed extraction, residual-header behavior,
ordering, ties, multiplicity, and numeric precision. The bounded SF 1
capacity trial requires separate authorization.
