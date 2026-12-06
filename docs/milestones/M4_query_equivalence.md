# M4 Stage A query-equivalence checkpoint

**PASS.** All 22 adaptations on each variant matched the accepted
S2 result. The 42 original passing comparisons were retained after
checking the input, SQL and live population hashes. Two live Q15
comparisons completed the matrix after administrator provisioning.

## Baseline and inputs

Branch: feat/m4-query-equivalence, based on accepted M3 commit
a1e68447d13593b56c316f3baedf9499d4f81d2b via workspace/akilis.
The working tree was clean at branch creation.

Reviewed the M2 adapter, qualification comparator, all 22 original
toolkit templates and generated SF 0.01 SQL files, parameter logs, both
M3 DDLs, the JSON and reconstruction contracts, impact matrix and
measurement protocol. Accepted M2 and M3 pilot reports were available.
The source manifest hash is bd5e455aae52e0443f15725896309835e58db6e20956dc78582aca484443bf49.
Seed 1729, all source SQL and parameter artifact hashes, variant SQL
hashes and schema identities were verified or recorded in the run.

The [adaptation specification](../design/m4/query_adaptation_specification.md)
describes all 44 variant paths, query purposes, relation use, joins,
predicates, attributes, ordering and output signatures.
The [comparison contract](../design/m4/result_equivalence_contract.md)
defines exact cross-schema checks independently of M2 qualification
tolerances. The [complexity matrix](../design/m4/query_complexity_methodology.md)
records the preliminary 22-by-3 textual structure inventory and plan policy.
The runner captured 63 successful read-only JSON EXPLAIN plans.
S2 Q15 EXPLAIN returned MySQL 1345 under the existing least-privilege
grant. Its SELECT, create/drop lifecycle and cleanup all passed.

## Actual execution

~~~powershell
& .venv/Scripts/python.exe -m unittest discover -s tests
& .venv/Scripts/python.exe scripts/tpch_query_equivalence.py --scale-factor 0.01 --adapt-only
& .venv/Scripts/python.exe scripts/tpch_query_equivalence.py --scale-factor 0.01
~~~

The corrected report is `build/m4/20261206T052047096860Z/report.json`.
The prior run `build/m4/20261206T051929803083Z/report.json`
contains the original S0 Q4 failure. The adaptation specification
records the raw counts and the correction. Complete result rows,
SQL, admitted LIMIT candidates, plan metadata and diagnostic durations
remain under ignored build/m4. Execution durations were single
diagnostic measurements, separate from EXPLAIN and LIMIT checks.

## Direct comparisons

| Query | S2 rows | S0 rows / comparison | S1 rows / comparison |
| --- | ---: | --- | --- |
| Q01 | 4 | 4 / PASS | 4 / PASS |
| Q02 | 6 | 6 / PASS | 6 / PASS |
| Q03 | 10 | 10 / PASS | 10 / PASS |
| Q04 | 5 | 5 / PASS | 5 / PASS |
| Q05 | 5 | 5 / PASS | 5 / PASS |
| Q06 | 1 | 1 / PASS | 1 / PASS |
| Q07 | 4 | 4 / PASS | 4 / PASS |
| Q08 | 2 | 2 / PASS | 2 / PASS |
| Q09 | 175 | 175 / PASS | 175 / PASS |
| Q10 | 20 | 20 / PASS | 20 / PASS |
| Q11 | 21 | 21 / PASS | 21 / PASS |
| Q12 | 2 | 2 / PASS | 2 / PASS |
| Q13 | 32 | 32 / PASS | 32 / PASS |
| Q14 | 1 | 1 / PASS | 1 / PASS |
| Q15 | 1 | 1 / PASS | 1 / PASS |
| Q16 | 312 | 312 / PASS | 312 / PASS |
| Q17 | 1 | 1 / PASS | 1 / PASS |
| Q18 | 0 | 0 / PASS | 0 / PASS |
| Q19 | 1 | 1 / PASS | 1 / PASS |
| Q20 | 3 | 3 / PASS | 3 / PASS |
| Q21 | 2 | 2 / PASS | 2 / PASS |
| Q22 | 7 | 7 / PASS | 7 / PASS |

All 42 passing comparisons also matched the retained raw result sequence
hash. Ordered LIMIT companion queries matched their complete ordered
candidate groups and verified each limited result. Q18 returned no
generated pilot rows, so the controlled fixture also exercised a
nonempty qualifying order.

## Preflight and controlled evidence

All three sessions authenticated the expected loader, verified strict
SQL mode, FK enforcement, target metadata, read-only content against
all eight accepted hashes per schema and sufficient resources. The
pilot had roughly 190.4 GB free disk and 33.6 GB available physical
memory during preflight. Cooperating M2/M3 locks were acquired and
released. The final inventory check found no Q15 objects on any
schema. No source or variant table was modified.

In the initial run, the original Q15 view was created, used and
removed successfully. The S0 and S1 grants were absent. The
[exact-object administrator procedure](../design/m4/q15_provisioning.md)
was completed subsequently, as recorded below.

Read-only CTE fixtures ran actual Q4, Q13, Q18, Q21 and Q22 SQL across
all three representations, without creating or writing database objects.
They covered empty arrays, nonempty residuals, an orderless customer,
duplicate line payloads with distinct line identities, a left join
and comment exclusion, a nonempty above-threshold Q18 aggregate,
and same-order supplier correlations for Q21. Results agreed, including
Q18 quantity 600 after exact decimal-scale normalization. The
diagnostic reconstruction controls also matched all 44 pairs.
The additional direct Q15 SELECT-only diagnostic matched one row,
supplier key 60 and exact revenue 1290980.2899, across all schemas.
Neither diagnostic exercises creation or cleanup of the variant views.

## Regression and source preservation

- PASS: 63 offline tests (51 baseline and 12 M4), pip check, M0
  authenticated smoke test, M1 repeat-artifact comparison, all 126
  vendor SHA-256 hashes, and Git whitespace and exclusions.
- PASS: all three read-only pilot reconstructions, original four M2
  pilot report hashes, original M3 failed-load report hash, and retained
  M3 verification report content reconciliation.
- PASS: no residual approved Q15 view in the final schema inventories.
- PASS: resumed Q15 live view execution, comparison and cleanup on
  both variants.

## Q15 live resume and final preservation evidence

The user confirmed that the administrator granted exact-object
CREATE VIEW and DROP on both variant Q15 names, removed both
placeholder views, and observed an empty administrator inventory.
The loader then authenticated to each exact target, verified the
selected database, and independently confirmed the full grant
inventory. The two approved object grants were the only additions
relative to the earlier listing. The original schema and object
grants remained unchanged. All three Q15 names were absent.

Before the live lifecycle, the resumed run matched the accepted
manifest, every statement SHA-256 and parameter fingerprint from
the earlier report, and all eight canonical content hashes on each
pilot. It then ran the accepted INVOKER view lifecycle for Q15 only
on S2, S0 and S1, reusing the same runner functions. The fresh S2
output matched the previously accepted S2 hash. The two variants
returned the same one ordered row, supplier key 60
(Supplier#000000060), with exact revenue 1290980.2899. Column names
and datatype families matched. All three executions completed with
zero execution warnings and confirmed removal of the created view.

| Q15 schema | SQL SHA-256 | Result SHA-256 | Lifecycle and comparison |
| --- | --- | --- | --- |
| S0 | 824a400ec6679eb8ec0580e1debceb1c405fe4a4823ab6cd9786fc9158e3acd3 | 93cc7da7e24196a9bfe1a8e534a7f30e45e6afc7f532cbf53483f72106a0a552 | Created, executed, matched S2, removed |
| S1 | eba7d84dbb2c2554bc5ef54b58c1d03ac56478bcec94a45d496110e4c878c32e | 93cc7da7e24196a9bfe1a8e534a7f30e45e6afc7f532cbf53483f72106a0a552 | Created, executed, matched S2, removed |
| S2 | 7cbc8205c7d7776cd13add39ce3664ffd54ef843b705bce8024a1c0a18b57b63 | 93cc7da7e24196a9bfe1a8e534a7f30e45e6afc7f532cbf53483f72106a0a552 | Created, executed, matched prior S2, removed |

The final combined comparison ledger is
`build/m4/20261206T053108384170Z-q15-resume/report.json`.
It references the prior report by SHA-256 and records the new
lifecycles and final inventories. The previous 42 comparison
reports, original Q4 failure and corrected evidence remain
available. The 22-by-3 structural complexity matrix remains valid
because the resumed Q15 SQL hashes were unchanged. Q15 EXPLAIN was
unavailable under current view privileges. No new EXPLAIN grant
was sought.

After cleanup, independent read-only checks again matched all eight
hashes in each pilot and confirmed the same exact grant inventory and
zero residual views. The resume preserved the original M2 reports,
left the schema object and constraint inventories unchanged, and
released the cooperating advisory locks. All 63 tests, pip check,
M0 authenticated smoke, M1 repeat verification, 126 vendor file hashes
and Git hygiene checks passed again.

## Gate 4A checklist

- [x] Accepted M3 baseline, all 22 original queries and both sets of adaptations verified.
- [x] Shared QGEN and parameter provenance verified.
- [x] Exact typed comparator, duplicate and ordering contracts implemented; M2 qualification rules preserved.
- [x] Offline and controlled edge cases passed.
- [x] All 22 S2 queries executed, including successful Q15 lifecycle.
- [x] Preliminary query complexity methodology and matrix recorded.
- [x] Pilot content and final schema inventories verified; artifacts and credentials excluded.
- [x] Both variant Q15 grants and live lifecycles verified.
- [x] All 44 primary workload comparisons passed.

SF 1 requires separate approval, capacity qualification and source-based
default-parameter validation using M2 comparison rules. Preserve the
exact cross-schema contract as an additional check against the SF 1 S2
reference. Assess verification scratch, batching, JSON extraction spills
and plan behavior under the accepted capacity-trial conditions. No SF 1
variant activity is part of this checkpoint.

## Stage B preparation checkpoint

The user accepted Gate 4A and authorized engineering preparation and
bounded read-only inspection. Work remains on
`feat/m4-query-equivalence` at accepted M3 baseline
`a1e68447d13593b56c316f3baedf9499d4f81d2b`. Stage A work and all 44
accepted comparison reports remain preserved. Q15 EXPLAIN visibility
remains limited under the accepted grants.

The [capacity trial specification](../design/m4/sf1_capacity_trial.md)
contains exact future Workbench provisioning, load and verify commands,
the S0-to-S1 review gate, resource budgets, and recovery procedures.
[The SF 1 runner](../../scripts/tpch_capacity_trial.py) separately
guards exact S0 and S1 targets, retains packet-bounded inserts and
one data transaction, and compares every original canonical row
using a bounded SQLite cache and per-relation temporary storage.
S0 orders stream in bounded typed-extraction windows. S1 headers
stream in two passes with a single-use source-row match. The SF 0.01
commands and original partial-S0 recovery restriction remain in place.

### Reference and resource observations

The retained successful SF 1 recovery, independent verification and
qualification reports show 8,661,245 records, eight hashes, 50,004
customers without orders and 22 passing qualification answers.
The successful load took 1,334.90 s including 441.34 s of precommit
verification. Independent verification took 304.43 s. Sampled peak
scratch was 1,360,099,632 bytes during loading and 1,335,068,976 bytes
during independent verification. These are engineering diagnostics from
S2. The earlier failed unprovisioned or nonempty-target reports remain
available separately.

The reference allocation snapshot returned 1,344,372,736 clustered
and 264,159,232 secondary bytes, 1,608,531,968 combined. The MySQL
data directory, workspace and MySQL temporary location reside on
C:. The observed free volume space was 190,434,336,768 bytes
and available physical memory was 33,092,108,288 bytes. The read-only
configuration check found a 134,217,728-byte buffer pool, a
104,857,600-byte redo capacity, a 67,108,864-byte maximum packet,
REPEATABLE-READ, strict SQL mode and enabled foreign keys. The
server temporary directory was under the Windows NetworkService
profile. InnoDB temporary data is configured as ibtmp1:12M:autoextend.
tmp_table_size was 434,110,464 bytes and temptable_max_ram was
1,073,741,824 bytes. Recheck all values immediately before proceeding.

Live read-only inspection found zero source orders without lines.
The SF 1 runner's S0 `plan` command independently confirmed that
count and the pinned reference inputs. Its ignored report is
`build/m4/sf1/20261206T055802039505Z-s0-plan/report.json`.
The full offline accepted SF 1 order/line scan independently found
1,500,000 orders, 6,001,215 lines, and zero empty orders. It produced
918,506,406 deterministic serialized JSON bytes, a maximum document
size of 1,183 bytes and a maximum of seven lines per order. It also
recomputed 4,501,215 excess S1 header copies, 36,009,720 repeated
nonkey values, and 441,468,668 canonical redundant payload bytes.
Using the six common relations' 1,160,030 rows, expected physical
totals are 2,660,030 for S0 and 7,161,245 for S1. Both must reconstruct
8,661,245 original records. These are source-derived expectations.

### Preparation acceptance checklist

- [x] Gate 4A evidence and accepted baseline preserved.
- [x] Actual S2 SF 1 reports and manifest reviewed and order participation checked read-only.
- [x] Bounded transformation, bounded full reconstruction and exact SF 1 guard implemented.
- [x] Transaction and disconnect/commit-uncertainty policy documented.
- [x] Evidence-based disk and memory budgets, runtime floors and stop conditions documented.
- [x] Physical counts, JSON payload and logical redundancy recalculated from the accepted source.
- [x] Exact manual provisioning and gated execution sequence prepared.
- [x] 69 offline tests passed, preserving the accepted 63. Dependency, M0, M1 repeat, vendor hash, accepted report and Git hygiene checks passed.
- [x] New bounded verifier matched all eight accepted hashes on both SF 0.01 variant populations read-only.
- [x] Measurement plan complete, with unsupported MySQL transient measurements explicitly identified.

**Preparation is ready for live-trial approval. Gate 4B remains
pending live evidence.** Confirm the manual provisioning and the
approved atomic load policy before S0. Decide whether S1 can fit
after reviewing the actual S0 peaks and independent verification.
SF 10 capacity conclusions require observed SF 1 evidence.

## Stage B live S0 trial checkpoint

The user accepted preparation and authorized S0 only. The user confirmed
that the administrator provisioned both SF 1 targets with utf8mb4 and
utf8mb4_0900_bin, exact-schema loader grants, and zero tables, views,
triggers, routines and events. The user confirmed that no Q15 grant or
additional permission was added. Direct loader preflight confirmed the
selected targets, exact grants and schema defaults; it found an empty
visible inventory in both targets and no Q15 object grant. The preflight
sample reported 190,397,132,800 free bytes on C: and about 32.95 GB of
available physical memory.

The documented S0 plan passed using the pinned accepted SF 1 manifest and
reference reports and directly confirmed zero original orders without
lines. The monitored load invoked the documented S0 load command with
both approved-live-trial and admin-confirmed-empty switches. Only the
seven approved S0 tables were created. Exact precommit comparison
passed for all eight original relations, and the single data
transaction committed successfully.

The load stored 5 REGION, 25 NATION, 10,000 SUPPLIER, 150,000 CUSTOMER,
200,000 PART, 800,000 PARTSUPP, and 1,500,000 NESTED_ORDERS rows
(2,660,030 total). It reconstructed 8,661,245 original records,
including 6,001,215 line items, and found 50,004 customers without orders.
No insertion or verification warnings were reported and the load's
advisory lock was released.

| S0 load diagnostic | Measured |
| --- | ---: |
| Entire load invocation, including source preflight and metrics | 875.15 s |
| Sum of transformation and insert phases | 226.37 s |
| Sum of insert time | 100.56 s |
| JSON encoding, included in transformation | 49.54 s |
| Precommit verification | 485.04 s |
| Commit acknowledgment | 2.48 s |
| Sampled peak verifier scratch | 1,130,250,240 bytes |
| Sampled peak actual runner working set | 120,897,536 bytes |
| Independent minimum host free disk | 185,665,953,792 bytes |
| Independent minimum available physical memory | 31,575,121,920 bytes |
| Global redo written counter delta during target session | 1,763,428,352 bytes |
| Target session temporary tables / on-disk temporary tables | 749 / 0 |
| Target session sort merge passes | 733 |

The load and independent samples are under ignored
`build/m4/sf1/20261206T062206355035Z-s0-load/report.json` and
`build/m4/sf1/20261206T062206212578Z-s0-load-independent.jsonl`.
The independent monitor sampled host resources and files approximately
every five seconds. Its directly launched PID was the Windows Python
launcher; use the runner's self-sampled working set for the actual
Python process. The redo delta is a global counter and can include
unrelated server work. Session counters and sampled scratch are not
exact server temp-file or per-transaction undo measurements.

### Independent S0 verification and final S0 measurements

**S0 SF 1 trial PASS.** A new locked session ran the documented
read-only verify command. It matched every precommit and accepted
S2 hash, all 8,661,245 original records and the same 50,004 customers
without orders. Exact primary-key and row-byte comparison preserved
line multiplicity and supplier-part pairings. Structural JSON decoding
and typed MySQL extraction agreed for all 6,001,215 lines. Metadata
and indexes matched the approved S0 schema, including the enforced
array check, seven primary indexes, six foreign keys and five
FK-supporting secondary indexes. Verification released its advisory
lock and the monitored process exited 0.

| Reconstructed relation | Rows | Accepted, precommit and postcommit SHA-256 |
| --- | ---: | --- |
| REGION | 5 | 6bdf964235aa1f647f64b9c8b957e45f38178bb08880560943501ec3e36b3b26 |
| NATION | 25 | 888533fb0e22d227d5f1beb45fb692e1a10b2788335d9760eaaae0c6931d1a41 |
| SUPPLIER | 10,000 | a8537e7b5b08b1095c59854e94d63c8010a0ae849673d5da184b7cdd6a89c1e4 |
| CUSTOMER | 150,000 | cf8544dd4bdcd3787faf51cd728441f8dc7652beae0b7acca6a6c9c62eecc9e0 |
| PART | 200,000 | 346c406634e9272a666345679148c75df8dbde119b3354234836f4e34093485d |
| PARTSUPP | 800,000 | 0747cfa840e2b87bb2ddc72d4d90e8a6918b994003a2adb3a0aa02aade7cb090 |
| ORDERS | 1,500,000 | ffe2006c0bf0935001ea02a665c4aec227e03c13e6162a4aca4047be16eaf2f1 |
| LINEITEM | 6,001,215 | f7adaabceedbddef2c178fc494d878ffb1031682bba10b66eb445b3a35c4b18f |

The independent verification took 467.53 s, with an invocation wall
time of 646.76 s including source preflight and metrics. It sampled
1,130,250,240 bytes of verifier scratch and 118,697,984 bytes of
runner working set. The independent monitor observed minima of
188,026,269,696 bytes free disk and 32,600,506,368 bytes available
physical memory. The global redo written counter did not increase
during this read-only target session. The session recorded the same
749 temporary tables, zero counted on-disk temporary tables, and
733 sort merge passes. Both run phases stayed within approved
resource floors. Samples are observations and do not bound peaks
between samples.

| JSON measurement | Minimum | Mean | Maximum | Total |
| --- | ---: | ---: | ---: | ---: |
| Members per document | 1 | 4.00081 | 7 | 6,001,215 |
| Deterministic UTF-8 serialized bytes | 124 | 612.337604 | 1,183 | 918,506,406 |
| Native JSON storage bytes | 148 | 696.3538 | 1,327 | 1,044,530,706 |

There were 1,500,000 documents and zero empty arrays. Each order header
appears once, with zero excess header facts. Native JSON accounted
for 126,024,300 more bytes than serialization, approximately 13.72%.
Native JSON is included in the clustered relation allocation.

| Physical S0 relation | Exact stored rows | Clustered bytes | Secondary bytes |
| --- | ---: | ---: | ---: |
| REGION | 5 | 16,384 | 0 |
| NATION | 25 | 16,384 | 16,384 |
| SUPPLIER | 10,000 | 2,637,824 | 278,528 |
| CUSTOMER | 150,000 | 29,933,568 | 3,686,400 |
| PART | 200,000 | 33,095,680 | 0 |
| PARTSUPP | 800,000 | 208,404,480 | 20,496,384 |
| NESTED_ORDERS | 1,500,000 | 1,323,302,912 | 38,354,944 |
| **S0 total** | **2,660,030** | **1,597,407,232** | **62,832,640** |

A final common read-only snapshot with session metadata expiry zero
confirmed S0 combined allocation of 1,660,239,872 bytes and original
S2 combined allocation of 1,608,531,968 bytes. These are InnoDB metadata
allocations. The final read-only S1 inventory remained empty. The
independent verification report and separate monitoring stream are
`build/m4/sf1/20261206T063647071971Z-s0-verify/report.json` and
`build/m4/sf1/20261206T063646931542Z-s0-verify-independent.jsonl`.

### S1 feasibility and intermediate acceptance

After S0 the common volume had 189,164,593,152 bytes free and about
32.83 GB of physical memory available. The load's independent disk
low-water mark was 4.73 GB below its first snapshot, with 1.13 GB
sampled verifier scratch. This evidence supports a separately
approved S1 trial under the same floors. S1 writes 7,161,245 expected
rows with wider keys and supporting indexes. Its load, index work
and undo demand can exceed S0 even though reconstruction compares
the same original facts. Applying the SF 0.01 S1/S0 allocation
ratio to the measured S0 footprint gives a screening estimate
around 2.32 GB, broadly consistent with the earlier 2.52 GB
planning estimate. Keep the 3 GB persistent allowance, 8 GiB
scratch allowance and all existing start and stop floors. Recheck
resource availability before S1 and stop on a mismatch or a
projected floor breach. S1 undo, allocation and runtime remain
unmeasured, and the engineering timings are not formal performance
results or SF 10 estimates.

- [x] Administrator evidence recorded; plan and authenticated target preflight passed.
- [x] S0 committed atomically after exact precommit reconstruction.
- [x] Independent S0 verification matched all eight canonical hashes.
- [x] Correctness, JSON, allocation, resource and timing evidence retained.
- [x] Both advisory locks released and S1 confirmed empty.
- [x] 69 offline tests, pip check, M0 authenticated smoke, M1 repeat, and retained vendor and report hashes passed.
- [ ] S0 intermediate acceptance and separate authorization before S1.

Gate 4B remains pending. No SF 1 S1 load, SF 10 generation, Stage C
work or Git history change occurred.

## Stage B live S1 trial

The user accepted the S0 intermediate checkpoint and authorized the S1
trial. The earlier administrator inventory remains applicable: S1 was
observed empty after S0 and again at fresh preflight, with no
intervening project writes against it. The user-reported administrator
inventory covered triggers, routines and events beyond restricted
loader visibility. Direct checks verified the existing authenticated
loader, the complete expected grant inventory, strict SQL mode,
foreign-key enforcement, utf8mb4 and utf8mb4_0900_bin, no visible
objects, no visible active competing trial operation, and advisory lock
availability. S0 and the original reference were inspected read-only.

At fresh preflight C: had 189,161,349,120 bytes free and
32,366,313,472 bytes of available physical memory. Both exceeded start
floors and left substantial rollback headroom. The pinned SF 1 reference
and qualification reports and all accepted counts matched. The read-only
plan directly confirmed zero original orders without lines and wrote
`build/m4/sf1/20261206T070038169449Z-s1-plan/report.json`.

The approved execution sequence uses the exact runner and arguments
below. Added counters record maximum
batch rows and conservative statement-size estimates without changing
batching or transaction behavior.

```powershell
& .venv/Scripts/python.exe scripts/tpch_capacity_trial.py plan --scale-factor 1 --stage s1 --schema tpch_s1_sf1
& .venv/Scripts/python.exe scripts/tpch_capacity_trial.py load --scale-factor 1 --stage s1 --schema tpch_s1_sf1 --approved-live-trial --admin-confirmed-empty
& .venv/Scripts/python.exe scripts/tpch_capacity_trial.py verify --scale-factor 1 --stage s1 --schema tpch_s1_sf1 --approved-live-trial
```

### S1 load and commit

The monitored load exited 0 after inserting 7,161,245 rows into the
eight approved relations. The six common relations retained 1,160,030
rows. WIDE_LINEITEM contained 6,001,215 rows and RESIDUAL_ORDERS was
empty. Precommit reconstruction matched all eight expected canonical
hashes over 8,661,245 original rows. It verified copied-header
consistency, disjoint residual keys, original line identities and
multiplicities, supplier-part pairings, and preserved 50,004 customers
without orders. The manifest-bound commit intent was written. MySQL
acknowledged the atomic data commit and the advisory lock released.
The committed redundancy scan found 4,501,215 excess header copies,
36,009,720 repeated nonkey values and 441,468,668 canonical payload
bytes. Load and monitoring reports are
`build/m4/sf1/20261206T070336006542Z-s1-load/report.json` and
`build/m4/sf1/20261206T070335873922Z-s1-load-independent.jsonl`.

| S1 load diagnostic | Measured |
| --- | ---: |
| Command wall time, including source preflight and postcommit metrics | 2,333.64 s |
| Sum of transformation and insert phases | 1,623.99 s |
| Insertion within those phases | 1,467.46 s |
| Other time within those phases, including extraction and batching | 156.52 s |
| Full precommit verification | 434.12 s |
| Commit acknowledgment | 2.00 s |
| Maximum batch rows | 500 |
| Maximum estimated statement size / conservative cap | 267,358 / 4,194,304 bytes |
| Insertion warnings | 0 |
| Runner sampled peak working set | 119,455,744 bytes |
| Sampled verification scratch peak | 1,130,250,240 bytes |
| Independent initial / final free disk | 189,160,792,064 / 184,646,746,112 bytes |
| Independent minimum free disk | 183,485,140,992 bytes |
| Independent initial / final available physical memory | 32,605,761,536 / 33,163,935,744 bytes |
| Independent minimum available physical memory | 31,837,978,624 bytes |
| Global redo written delta during target session | 2,810,093,568 bytes |
| Session temporary tables / disk temp tables / sort merge passes | 18 / 0 / 0 |

The maximum statement size is a conservative computed budget, not a
wire capture. Extraction and transformation were not separately timed
outside the combined phase. Independent host and scratch samples were
taken about every five seconds. The independent helper watched the
launcher PID, so actual Python working set comes from runner samples.
Global redo may include other activity. Exact transaction undo and
server temporary-file peaks were not directly measured.

### Independent S1 verification

The independent read-only invocation exited 0 in 720.67 s, including
437.03 s for full reconstruction. Its counts, all eight canonical
hashes, 50,004 customers without orders, and redundancy metrics matched
the precommit and accepted reference evidence. The advisory lock was
released. The eight hashes listed in the S0 table above are the common
accepted values for both variants. The comparison matrix below records
both live SF 1 variant outcomes per relation.

| Reconstructed relation | Rows per variant | S0 vs. S2 | S1 vs. S2 |
| --- | ---: | --- | --- |
| REGION | 5 | Match | Match |
| NATION | 25 | Match | Match |
| SUPPLIER | 10,000 | Match | Match |
| CUSTOMER | 150,000 | Match | Match |
| PART | 200,000 | Match | Match |
| PARTSUPP | 800,000 | Match | Match |
| ORDERS | 1,500,000 | Match | Match |
| LINEITEM | 6,001,215 | Match | Match |
| **Total** | **8,661,245** | **8/8** | **8/8** |

Committed S1 preserved 1,500,000 unique headers across its wide and
residual representations, with 6,001,215 wide rows and no residual
rows. The redundancy calculation used actual verified rows and the
original header key. The logical payload is distinct from InnoDB
allocation. The runner found eight primary indexes, eight foreign
keys, and seven FK-supporting secondary indexes, consistent with the
approved index policy.

The independent monitor recorded initial/final free disk of
184,980,983,808 / 184,822,521,856 bytes, minimum disk of 183,638,978,560
bytes, and initial/final physical memory available of 32,056,963,072 /
32,423,579,648 bytes. The minimum memory was 32,056,963,072 bytes.
Verifier scratch peaked at 1,130,250,240 sampled bytes and the runner
working set at 117,555,200 sampled bytes. The target session added
18 temporary tables, zero counted on disk, and no sort merge passes.
Its global redo counter was unchanged. The independent report and
monitor trace remain under ignored build/m4/sf1:
`20261206T095642370521Z-s1-verify/report.json` and
`20261206T095642232368Z-s1-verify-independent.jsonl`.

### Comparable allocation across scales

After independent S1 verification, one read-only query with session
statistics expiry zero captured the same metadata boundary for all
three schemas. The snapshot agreed with the postcommit reports and
had no observed allocation instability in this comparison.
Per-relation samples are in
`build/m4/sf1/20261206T095642370521Z-s1-verify/three_schema_storage.json`.
The following table groups the six common relations, whose metadata
matched in all three schemas. All numbers are bytes.

| Relation and schema | Clustered | Secondary | Combined | DATA_FREE |
| --- | ---: | ---: | ---: | ---: |
| CUSTOMER, all | 29,933,568 | 3,686,400 | 33,619,968 | 4,194,304 |
| NATION, all | 16,384 | 16,384 | 32,768 | 0 |
| PART, all | 33,095,680 | 0 | 33,095,680 | 5,242,880 |
| PARTSUPP, all | 208,404,480 | 20,496,384 | 228,900,864 | 4,194,304 |
| REGION, all | 16,384 | 0 | 16,384 | 0 |
| SUPPLIER, all | 2,637,824 | 278,528 | 2,916,352 | 4,194,304 |
| S0 NESTED_ORDERS | 1,323,302,912 | 38,354,944 | 1,361,657,856 | 5,242,880 |
| S1 WIDE_LINEITEM | 1,514,143,744 | 422,379,520 | 1,936,523,264 | 5,242,880 |
| S1 RESIDUAL_ORDERS | 16,384 | 16,384 | 32,768 | 0 |
| S2 ORDERS | 202,047,488 | 39,403,520 | 241,451,008 | 4,194,304 |
| S2 LINEITEM | 868,220,928 | 200,278,016 | 1,068,498,944 | 6,291,456 |
| **S0 total** | **1,597,407,232** | **62,832,640** | **1,660,239,872** | 23,068,672 |
| **S1 total** | **1,788,264,448** | **446,873,600** | **2,235,138,048** | 23,068,672 |
| **S2 total** | **1,344,372,736** | **264,159,232** | **1,608,531,968** | 28,311,552 |

The figures are metadata estimates, separate from exact physical file
sizes. DATA_FREE is reported independently and excluded from the
clustered-plus-secondary sum.

| Scale / schema | Stored rows | Original rows | Clustered bytes | Secondary bytes | Combined bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| SF 0.01 S0 | 26,630 | 86,805 | 17,580,032 | 507,904 | 18,087,936 |
| SF 0.01 S1 | 71,805 | 86,805 | 19,726,336 | 5,521,408 | 25,247,744 |
| SF 0.01 S2 | 86,805 | 86,805 | 16,023,552 | 3,145,728 | 19,169,280 |
| SF 1 S0 | 2,660,030 | 8,661,245 | 1,597,407,232 | 62,832,640 | 1,660,239,872 |
| SF 1 S1 | 7,161,245 | 8,661,245 | 1,788,264,448 | 446,873,600 | 2,235,138,048 |
| SF 1 S2 | 8,661,245 | 8,661,245 | 1,344,372,736 | 264,159,232 | 1,608,531,968 |

Clustered, secondary and combined growth factors were 90.86×,
123.71× and 91.79× for S0; 90.65×, 80.93× and 88.53× for S1;
and 83.90×, 83.97× and 83.91× for S2. S0 used 5.64% less combined
allocation than S2 at SF 0.01 and 3.21% more at SF 1. Its clustered
premium over S2 grew from 1,556,480 to 253,034,496 bytes. Its
secondary-index savings grew from 2,637,824 to 201,326,592 bytes.
The savings outweighed the clustered premium only at the pilot scale.
This arithmetic explains the ranking reversal under these layouts
and allocations. It does not identify a universal normalization
effect. S1 combined allocation exceeded S2 by 31.71% at SF 0.01
and 38.96% at SF 1.

S0 native JSON exceeded serialized JSON by 14.08% at SF 0.01 and
13.72% at SF 1. S1 logical redundancy grew from 45,175 to 4,501,215
excess headers, from 361,400 to 36,009,720 repeated values, and from
4,339,540 to 441,468,668 canonical bytes (101.73× by bytes).
The initial 100-fold SF 0.01 allocation screens overestimated
observed S0 by 148,553,728 bytes and S1 by 289,636,352 bytes.
The revised S1 screen of about 2.32 GB was closer to the observed
2.235 GB. Allocation, redundancy and timings remain distinct measures.

### Gate 4B readiness

**PASS, ready for acceptance review.** Final read-only inventory found
only approved base tables in all three SF 1 schemas and released locks.
The latest volume sample was 184,820,908,032 bytes free with
32,416,542,720 bytes of available physical memory. The
[SF 10 assessment](../design/m4/sf1_capacity_trial.md#sf-10-screening-after-the-sf-1-trials)
uses that observation and actual SF 1 footprints. Its 150 GiB
additional-free-space screen is conditional on sequential work,
retention of all three schemas, and the stated scratch, transient and
rollback allowances. SF 10 full-scale runtime and atomic rollback
remain unqualified.

- [x] Both variants committed and passed full independent verification.
- [x] All 16 canonical comparisons and both 8,661,245-record reconstructions passed.
- [x] Both variants preserved 50,004 customers without orders.
- [x] S0 typed JSON and S1 header consistency, disjointness and redundancy passed.
- [x] Three-schema allocation, cross-scale analysis, resource and diagnostic timing measured.
- [x] Approved floors respected and advisory locks released.
- [x] Accepted reports and databases preserved. The three SF 0.01 contents were checked read-only; SF 1 reference and S0 inventories and retained content evidence were reviewed.
- [x] All 69 offline tests, dependency consistency, M0 smoke, M1 repeat verification, 126 vendor hashes, M2 report hashes, Gate 4A evidence and Git hygiene passed.
- [x] SF 10 capacity screen and dependencies documented.

Stage C requires separate approval for SF 1 query qualification,
cross-schema comparison and exact Q15 grants. Gate 4B included no
SF 1 analytical query-suite execution or formal benchmark.

## Stage C SF 1 qualification

The user accepted Gate 4B and authorized SF 1 qualification and
complexity analysis. The feature branch remains based on accepted M3
`a1e68447d13593b56c316f3baedf9499d4f81d2b`.
Stage A and B evidence is preserved.

The runner uses the existing M2 default-parameter QGEN artifacts
(`-d -s 1`), the pinned SF 1 manifest, the 22 original
qualification-answer fingerprints in the accepted M2 report, and
the Stage A schema-native adaptations. It preserves all substitutions
and plan-independent result contracts. Q11 retains the SF 1 threshold
multiplier `0.0001000000`. The adapt-only report is
`build/m4/20261206T102115219257Z/report.json`, with all source SQL,
parameter logs, emitted SQL and answer fingerprints. The
[SF 1 complexity matrix](../design/m4/sf1_query_complexity.md)
reports the complete structural layer.

```powershell
& .venv/Scripts/python.exe scripts/tpch_query_equivalence.py --scale-factor 1 --adapt-only
& .venv/Scripts/python.exe scripts/tpch_query_equivalence.py --scale-factor 1 --approved-sf1-qualification
```

Live preflight acquires the accepted locks, inspects exact table
metadata and row counts against the pinned complete Stage B
verification reports and verifies the session and resource settings.
The runner sets a session read-only SELECT bound of 900 seconds per
statement and a metadata-lock wait of 30 seconds. The SELECT bound
also applies to the ordered LIMIT candidate check. A timed-out
statement is reported explicitly. Resource floors are sampled before
queries, with existing reserve requirements from the capacity trial;
client checks cannot interrupt a server-blocked statement in flight.
Ordinary queries run in consistent read-only transactions. Q15 uses
the existing INVOKER lifecycle in its own DDL interval. The
[Q15 guide](../design/m4/q15_provisioning.md) documents the SF 1
exact-object lifecycle grants and separately proposed SHOW VIEW
privileges for plan visibility.

Contract A compares each variant to the live S2 typed result and
complete ordered-LIMIT candidates. Contract B applies the unchanged
M2 comparator to each result and records matched numeric deviations.
Execution timing excludes the ordered-candidate query and EXPLAIN.
These measurements are engineering diagnostics. Existing storage
and redundancy findings, including the S0–S2 allocation ranking
reversal, are recorded in Stage B.

### Stage C initial verification checkpoint

**BLOCKED** on the two SF 1 variant Q15 lifecycle grants and acceptance
or resolution of missing Q15 execution plans. The default run
`build/m4/20261206T102120958087Z/report.json` contains 62 successful
executions and supplied-answer checks, 40 direct matches, two default
timeouts, and two blocked lifecycle executions. The S2 Q15 lifecycle
passed with view removal and zero execution warnings. Its EXPLAIN
returned MySQL 1345 under the existing grants. The final authenticated
inspection confirmed the original S2 grant remains present, the S0
and S1 view grants are absent, and SHOW VIEW is absent at this scale.
All three final inventories contained only approved base tables and
all workload advisory locks were free.

S0 Q17 and Q20 both returned MySQL 3024 after the original
900-second bound. The user approved a qualification-only retry under
session-local derived_merge=off for those timed-out statements.
The retry preserved exactly the SQL bytes and qualification
parameters, checked the pinned S0 population and retained S2
result fingerprints, and changed no global setting or persistent
structure. Both queries passed both contracts. Q17 returned one row
in 58.53 s and Q20 returned 186 rows in 14.43 s. These one-off
diagnostics apply only to the authorized qualification retry.
Default plans and failure evidence remain available. Retry evidence is
`build/m4/20261206T111453584740Z-s0-materialization-retry/report.json`.

The combined ledger
`build/m4/20261206T102120958087Z/qualification-checkpoint.json`
binds both input reports by SHA-256 and records 64 of 66 executions,
42 of 44 strict direct comparisons, and 64 of 66 supplied-answer
comparisons passing. No completed comparison failed. The two
remaining results are S0 Q15 and S1 Q15. The provisional
[physical matrix](../design/m4/sf1_query_complexity.md#default-mysql-plan-evidence)
records 63 default plans including standalone non-executing plans
from both timed-out statements. All three Q15 physical records are
unavailable. Exact SHOW VIEW is proposed separately. It remains
untested on the local SF 1 objects.

### Stage C regression and SF 10 decisions

All 74 offline tests passed, including the prior 69. Dependency
consistency, M0 authenticated smoke, M1 repeat verification, all 126
vendor file hashes, and original M2, M3, Gate 4A and Gate 4B evidence
checks passed. Read-only SF 1 preflight confirmed exact live counts,
approved metadata and pinned full canonical verification for all
three populations. The work used read-only queries plus the approved
transient S2 Q15 view and did not alter accepted data.

The final sample showed 184,270,737,408 free bytes on C: and
29,144,477,696 bytes available physical memory. The 150 GiB
additional-free-space screen leaves about 21.6 GiB above the nominal
disk requirement in that snapshot. This is a screening margin.
Default SF 1 timeouts show the need to approve a consistent policy
for optimizer treatment, interruption, transient space, and how to
report failures before M5. Preserve results under distinct session
policies. SF 10 load, atomic rollback, plan behavior and query
temporary-space capacity are unverified. The
[capacity assessment](../design/m4/sf1_capacity_trial.md#workload-conditions-before-m5)
lists the remaining decisions.

### Initial Gate 4C checklist

- [x] SF 1 source and variants verified, with accepted databases and reports preserved.
- [x] Identical default-parameter provenance verified and both comparator contracts preserved.
- [x] Complete logical complexity matrix and all available default plans recorded.
- [x] Q15 plan gaps explicitly documented. Final inventories and advisory locks checked.
- [x] Storage and redundancy findings and SF 10 readiness assessment recorded.
- [x] Regressions and Git hygiene passed.
- [ ] All 66 executions and three Q15 lifecycles, pending the two variant grants.
- [ ] All 44 direct and 66 supplied-answer comparisons, pending the same two executions.
- [ ] Explicit acceptance or resolution of the three Q15 physical-plan gaps.

### Combined per-query outcomes

Each variant cell reports execution / direct / supplied answer. The S2
cell reports execution / supplied answer. Row counts, exact hashes,
result columns and tolerance observations are in the linked evidence.

| Query | S0 | S1 | S2 |
| --- | --- | --- | --- |
| Q01 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q02 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q03 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q04 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q05 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q06 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q07 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q08 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q09 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q10 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q11 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q12 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q13 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q14 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q15 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q16 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q17 | PASS / PASS / PASS (approved retry) | PASS / PASS / PASS | PASS / PASS |
| Q18 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q19 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q20 | PASS / PASS / PASS (approved retry) | PASS / PASS / PASS | PASS / PASS |
| Q21 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |
| Q22 | PASS / PASS / PASS | PASS / PASS / PASS | PASS / PASS |

### Gate 4C final closure

**PASS, ready for acceptance review.** The user confirmed completion
of manual SF 1 grants and removal of administrator placeholders.
An authenticated inventory independently matched the complete expected
grant set at both scales. CREATE VIEW, DROP and SHOW VIEW were
present only on the approved exact SF 1 objects for this resume.
All three view names were absent before execution.

The command
`scripts/tpch_query_equivalence.py --scale-factor 1 --approved-sf1-qualification --query 15`
reused the accepted manifest, substitutions, SQL and answer hashes.
The complete prior SF 1 content fingerprints and fresh exact live
counts matched before execution. Each default-optimizer Q15
created the INVOKER view, executed with zero warnings, and removed
its view. Each returned one row for supplier key 8449
(Supplier#000008449), with exact revenue 1772627.2087. All results
matched the original S2 output hash and the supplied answer under
M2's accepted rules, with absolute revenue deviation 0.0013.

| SF 1 Q15 schema | SQL SHA-256 | Canonical result SHA-256 |
| --- | --- | --- |
| S0 | 66c392f6ebcef853f01394e010458ffc875f390e8e62eb29bb690c0cf6e37d5b | 0c7cab86eb6a34ac427424bf90b282624447af6d96fcb9674abbb0f4794a8e40 |
| S1 | 74d640527824afc214acc13e75f948b39ec85eff2748d6d5c82e65afcaeabd6b | 0c7cab86eb6a34ac427424bf90b282624447af6d96fcb9674abbb0f4794a8e40 |
| S2 | 109903061040a235e3f3f4e620b4616a500bc7fba921aa7aa3a89e215e03d4a9 | 0c7cab86eb6a34ac427424bf90b282624447af6d96fcb9674abbb0f4794a8e40 |

EXPLAIN FORMAT=JSON captured all three formerly missing Q15 plans.
The exact SHOW VIEW grants were sufficient with the existing underlying
SELECT access. The final combined ledger and plan summaries are
`build/m4/20261206T112855283221Z/gate4c-qualification-checkpoint.json`
and `build/m4/20261206T112855283221Z/gate4c-default-plan-summaries.json`.
The ledger preserves the default Q17/Q20 timeout and approved
qualification-only retry provenance. The initial blocked reports
remain intact.

Final counts are 66 successful query executions, 44 strict direct
passes, 66 supplied-answer passes, and 66 default optimizer plans.
The independent final inventory found only the approved base objects,
with all three locks free. The original reports and accepted
populations were preserved. After cleanup, C: had 184,306,491,392
free bytes and 32,940,478,464 bytes of available physical memory.
The provisional 150 GiB SF 10 free-space screen retains about 21.7 GiB
of margin, subject to validating query temporary space, transaction
undo, rollback headroom and a common optimizer and timeout policy
before formal experiments. SF 0.01 Q15 plan visibility is a documented
Stage A limitation and no SF 0.01 privileges were changed.

- [x] All 66 executions, 44 strict direct comparisons, and 66 supplied-answer comparisons passed.
- [x] All Q15 lifecycles, cleanup, and default plans verified.
- [x] Full logical matrix and 66 default physical plans recorded, with qualification-only plans identified separately.
- [x] All accepted counts, content evidence, prior reports, and scope boundaries preserved.
- [x] 74 offline tests, pip check, M0 smoke, M1 repeat, 126 vendor hashes, and Git hygiene passed.
- [x] Storage, redundancy and conditional SF 10 assessment finalized.

### Final Git checkpoint

The user accepted Gate 4C and authorized the local M4 commit.
Of the 66 successful unique SF 1 query executions, 64 completed
under the default optimizer, including both resumed variant Q15
queries. The two S0 exceptions passed only in the authorized
qualification-only retry. All 66 default optimizer plans are
available, including the non-executing default plans for those
two exceptions. Plan availability is independent of execution
success. The qualification and capacity timings are engineering
diagnostics, with formal performance measurement deferred to M5.

Final verification checked the original M2 pilot hashes, pinned
SF 1 verification and answer evidence, M3 reconstruction and failure
evidence, Gate 4A comparisons, Gate 4B commit intents and allocations,
and the Gate 4C default, retry and Q15 reports against the retained
ledger. Fresh read-only checks covered all three SF 0.01 contents,
all three SF 1 physical inventories and exact counts, and empty
Q15 view inventories. The offline suite and dependency, M0 smoke,
M1 repeat, vendor, documentation and Git checks passed.

The integration target is `workspace/akilis`, the branch containing
the accepted M3 baseline. This checkpoint authorizes the local commit
only. The 150 GiB screen remains a planning estimate. Before M5,
review scale-specific provisioning and verification, measured query
temporary-space and undo pressure, atomic rollback capacity, and a
common optimizer, timeout and formal measurement protocol.
