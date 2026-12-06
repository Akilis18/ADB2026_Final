# Bounded SF 1 capacity trial preparation

Stage A was accepted with all 44 direct comparisons passing. The
Stage A SQL, comparison rules and evidence remain in place. Q15
EXPLAIN still requires visibility outside the existing object grants.
Stage B uses no Q15 views. SF 1 query qualification and performance
measurements belong to later gates.

## Source and scalability review

Source: existing `tpch_original_sf1` and accepted M1 SF 1 artifacts.
Manifest SHA-256 is
`a648ec6c15220f922b778ca27b5466414787e63ad2ae3e78b606efce1a93c969`.
The code pins the M2 SF 1 independent verification and qualification
report hashes and checks file hashes and all eight cardinalities.
The accepted report records 8,661,245 records, eight hashes, and
50,004 customers without orders. The separate qualification report
passed all 22 checks. The successful recovery report records a
1,334.90 s load including 441.34 s precommit verification.
The independent verification ran for 304.43 s. Its sampled scratch
was 1.335 GB, with 1.360 GB sampled during precommit verification.
These historical values characterize S2 only.

| Prior implementation location | Scaling issue | SF 1 implementation |
| --- | --- | --- |
| M3 `order_groups` and `transform` | Per-order accumulation is small on the accepted data, but large or unordered groups could break the assumption. S1 scans the two source files separately for wide and residual output. | Check strict order identities and cap each accepted SF 1 group at seven lines. Stream one order; keep the two sequential scans to avoid a spool or simultaneous insert cursors. |
| M3 `load` and connector INSERT rewrite | Single JSON inserts increase round trips. A row-count batch alone does not bound wire bytes. | Use at most 500 rows with conservative UTF-8 and escape budgeting. Cap estimated statement size at the lesser of 4 MiB and half the session packet value. Reject oversize rows before sending SQL. |
| M3 `verify_variant` and `original_rows` | Python sorts a complete source relation; S1 buffers all residual headers; S0 globally sorts expanded lines and accumulates document sizes. | Use the accepted M2 canonical serialization and disk-backed key index with a 64 MiB SQLite cache. Stream DB rows or use bounded S0 order windows. Accumulate metrics incrementally. |
| M2 `verify_content` | Full disk-backed match is viable, but cached index and journal sizes grow with scale. Variant reconstruction also introduces JSON and header obligations. | Rebuild a temporary keyed index per relation under the run report directory. Compare exact canonical bytes and hash in original key order. For S1 orders, stream deduplicated wide headers and residuals separately, claiming each source key exactly once. |
| M3 `collect_metrics` and M2 resource probes | Timing and volume snapshots miss transient work, and immediate allocation metadata can lag after writes. | Sample available bytes and memory during streaming. Record temporary-table/sort counters, redo deltas, independent read-only allocation, and sampled process working set and scratch peaks. |
| M2 and M3 data transactions and recovery | Undo, redo pressure, lock duration and rollback cost grow. DDL and the data transaction have different durability. | Keep one data transaction per variant and separate postcommit verification. Protected SF 1 targets use empty-schema guards; the SF 0.01 S0 partial-DDL recovery option is unavailable. |

## Correctness and resource architecture

S0 keeps an order header and its deterministic, typed JSON document.
Exact type extraction uses the M3 position map. Verification separately
decodes every stored document and streams typed JSON_TABLE rows, in
keyset windows of at most 2,048 parent orders, with a per-window
SQL ordering. S1 retains every original line and eight copied header
attributes. The verifier checks that all copies agree, rejects
wide/residual overlaps and duplicates, and claims every source
header exactly once. For the other relations and original line
records, cardinality and canonical row equality are checked in
original key order. Exact original row values and keys preserve
tuple multiplicity and supplier-part pairings. An independent
anti-existence query checks customer participation in each variant.

The temporary SQLite index stores canonical bytes with the original
numeric primary key. It rejects duplicate source keys, reads in
key order and computes the original SHA-256 incrementally.
Temporary directories are unique under ignored `build/m4/sf1/`.
Normal completion and caught exceptions remove them. If the process
is terminated, inspect any leftover scratch and commit intent before
resuming. The implementation neither loads an entire source table
in Python nor relies on a sample for content verification.

## Transaction, recovery and stop conditions

Keep a single data transaction after successful DDL and schema
verification. Precommit verification reads the uncommitted data on
the same connection. Persist a manifest-bound commit-intent record
after verification and before requesting commit. Once a commit is
confirmed, run independent verification in a new read-only
transaction. Never consider a target complete while commit state
is uncertain or either verifier is missing.

For a recoverable error or interrupt before commit, explicitly roll
back the data transaction. If the driver cannot roll back because
its stream is unread or the connection is interrupted, close the
connection and treat the outcome as unconfirmed until reconciled
read-only. MySQL may retain DDL and may need time to roll back.
If a commit acknowledgment is lost, reconcile using the intent,
live counts and the complete verifier before any further write.
Preserve the schema state and reports. No automatic DROP, TRUNCATE,
recreate, or resume is provided. A multi-transaction design would
require separate review before implementation or execution.

Require at least **30 GiB free** on each relevant volume and **4 GiB
available physical memory** at start. Stop at the next checkpoint
below **15 GiB free**, below **2 GiB available physical memory**, or
above **8 GiB verifier scratch**. Also stop for invalid manifest,
target, grants, metadata or source identities, an active cooperating
lock, packet oversize, warnings, any mismatch, or a transaction
outcome that cannot be confirmed. Advisory locks protect cooperating
processes. Do not run concurrent writers against either target.
Sampling runs roughly every five seconds when the client is active.
Blocking SQL, connection loss and rollback can delay observation.
Use independent machine monitoring during the trial and stop before
crossing a floor if free-space trends indicate insufficient rollback
headroom.

The retained SF 0.01 allocations scale to rough screens of
1.76 GB clustered and 0.051 GB secondary for S0, and 1.97 GB
clustered and 0.552 GB secondary for S1. Reserve at least 3 GB for
either variant's persistent allocation and eight GiB for comparison
scratch. Keep the remainder of the usable 15 GiB envelope for server
JSON sort/temporary work, undo and redo-related disk demand. These
estimates are planning allowances rather than observed SF 1 peaks.
S0's serialized source footprint is 918,506,406 bytes. Applying the
pilot native-to-serialized ratio as a screening assumption suggests
about 1.05 GB native JSON, included in clustered storage. For S1
the 441,468,668-byte copied payload is a logical measure, included
in the separate clustered allocation estimate rather than added
again. The existing source occupies 1,109,354,375 bytes in its
eight raw files. Its database allocation is separate and already
on disk.

## Manual provisioning after approval

Inspect grants and target existence first. If either target already
exists, stop and inspect its objects before running the applicable
creation block. Use the local administrator connection.

```sql
SELECT CURRENT_USER(), @@GLOBAL.partial_revokes;
CREATE DATABASE tpch_s0_sf1 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
CREATE DATABASE tpch_s1_sf1 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
GRANT SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s0\_sf1`.* TO 'tpch_m2_loader'@'127.0.0.1';
GRANT SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s1\_sf1`.* TO 'tpch_m2_loader'@'127.0.0.1';
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

When partial_revokes is 1, omit backslashes in the schema grant
names. Inspect these categories as administrator before asserting
that each target is empty:

```sql
SELECT 'table/view', TABLE_SCHEMA, TABLE_NAME
FROM information_schema.TABLES WHERE TABLE_SCHEMA IN ('tpch_s0_sf1','tpch_s1_sf1')
UNION ALL
SELECT 'trigger', TRIGGER_SCHEMA, TRIGGER_NAME
FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA IN ('tpch_s0_sf1','tpch_s1_sf1')
UNION ALL
SELECT 'routine', ROUTINE_SCHEMA, ROUTINE_NAME
FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA IN ('tpch_s0_sf1','tpch_s1_sf1')
UNION ALL
SELECT 'event', EVENT_SCHEMA, EVENT_NAME
FROM information_schema.EVENTS WHERE EVENT_SCHEMA IN ('tpch_s0_sf1','tpch_s1_sf1');
```

Later Stage C will need independently approved Q15 grants. After
checking the exact names are absent, the prospective administrator
procedure is:

```sql
CREATE VIEW tpch_s0_sf1.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP ON tpch_s0_sf1.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_s0_sf1.m2_q15_revenue;
CREATE VIEW tpch_s1_sf1.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP ON tpch_s1_sf1.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_s1_sf1.m2_q15_revenue;
```

## Future execution sequence

The plan command inspects the approved SF 1 reference read-only.
The load and verify commands require separately approved live
execution. The switches record operator confirmation and do not
substitute for authorization.

```powershell
& .venv/Scripts/python.exe scripts/tpch_capacity_trial.py plan --scale-factor 1 --stage s0 --schema tpch_s0_sf1
& .venv/Scripts/python.exe scripts/tpch_capacity_trial.py load --scale-factor 1 --stage s0 --schema tpch_s0_sf1 --approved-live-trial --admin-confirmed-empty
& .venv/Scripts/python.exe scripts/tpch_capacity_trial.py verify --scale-factor 1 --stage s0 --schema tpch_s0_sf1 --approved-live-trial
```

The load performs authenticated preflight and data insertion,
precommit verification and commit. The verify command performs
independent postcommit reconstruction and reports allocation.
Review S0's exact hashes and counts, committed state, independent
verification, disk and memory trends, scratch, redo and temporary
observations before starting S1. An S0 failure or projected resource
breach stops the sequence.

```powershell
& .venv/Scripts/python.exe scripts/tpch_capacity_trial.py plan --scale-factor 1 --stage s1 --schema tpch_s1_sf1
& .venv/Scripts/python.exe scripts/tpch_capacity_trial.py load --scale-factor 1 --stage s1 --schema tpch_s1_sf1 --approved-live-trial --admin-confirmed-empty
& .venv/Scripts/python.exe scripts/tpch_capacity_trial.py verify --scale-factor 1 --stage s1 --schema tpch_s1_sf1 --approved-live-trial
```

After both verifiers pass, take the three-schema metadata snapshot
from a read-only connection. Run the following in Workbench with
no maintenance statements:

```sql
SET SESSION information_schema_stats_expiry=0;
SELECT TABLE_SCHEMA, TABLE_NAME, DATA_LENGTH AS clustered_bytes,
       INDEX_LENGTH AS secondary_bytes,
       DATA_LENGTH+INDEX_LENGTH AS combined_bytes, DATA_FREE
FROM information_schema.TABLES
WHERE TABLE_SCHEMA IN ('tpch_s0_sf1','tpch_s1_sf1','tpch_original_sf1')
  AND TABLE_TYPE='BASE TABLE'
ORDER BY TABLE_SCHEMA,TABLE_NAME;
```

Retain the reports with expected and actual counts, hashes, all
phase timings, JSON document size and native allocation, repeated
payload, transaction state, warnings, allocation estimates and
release outcome. Report sampled process working set and scratch,
free-space deltas, global redo deltas and session temporary/sort
counters as engineering diagnostics. Global redo can include
unrelated work. Exact per-transaction undo bytes, MySQL temporary
file peak bytes and exact InnoDB file size attribution are not
measured by the runner. Review SF 1 evidence before estimating
SF 10 capacity or requesting Gate 4B acceptance.

## SF 10 screening after the SF 1 trials

Both SF 1 trials completed under the atomic policy, with independent
verification, no warning-driven stops, and matching canonical hashes.
On the common final metadata boundary, S0, S1 and S2 allocated
1,660,239,872, 2,235,138,048 and 1,608,531,968 combined bytes,
respectively. Both loads and verifiers sampled about 1.13 GB peak
comparison scratch. S1 used the full 500-row batch size and its
maximum conservative statement estimate was 267,358 bytes.
The [Gate 4B checkpoint](../../milestones/M4_query_equivalence.md#gate-4b-readiness)
records the detailed resource observations, per-relation allocation,
and cross-scale ranking reversal.

SF 10 remains outside the trial authorization. The following is a
shared-volume planning scenario based on approximately ten times the
retained SF 1 measurements, with rounded individual allowances.
Existing SF 0.01 and SF 1 datasets and schemas already consume disk
and remain outside this estimate of additional space required.

| Additional SF 10 component | Screening estimate or basis | Allowance |
| --- | --- | ---: |
| Raw source | About 11.09 GB from SF 1 manifested source bytes | 13 GiB |
| S0 persistent | About 16.60 GB from measured SF 1 clustered and secondary allocation | 20 GiB |
| S1 persistent | About 22.35 GB from measured SF 1 clustered and secondary allocation | 27 GiB |
| S2 persistent | About 16.09 GB from measured SF 1 clustered and secondary allocation | 20 GiB |
| One verifier's scratch | About 11.30 GB from SF 1 sampled comparison scratch; budget for index and journals | 16 GiB |
| Server temporary work | Reserve for SQL sorting and temporary tables, including JSON windows; no direct peak measurement | 8 GiB |
| Transaction growth | Separate allowance for undo and other transient data-volume growth during one load | 16 GiB |
| Untouched rollback and disk reserve | Preserve through the end of the longest atomic transaction and any rollback | 30 GiB |
| **Total free-disk planning screen** | All three variants retained, one load or verifier active | **150 GiB** |

The largest sampled SF 1 actual client working set across the trial
was about 121 MB. Order grouping, batches, JSON extraction windows
and a fixed SQLite cache bound the largest Python data structures
independent of corpus size. For screening, allow 1 GiB for the client
and at least 8 GiB physical memory available at start, while monitoring
the server separately. A larger control dataset could increase server
memory, file pressure and transaction lifetime even with bounded
client memory. Global SF 1 redo increased 1.76 GB for S0 and 2.81 GB
for S1. A tenfold write-volume screen would be about 17.6 and 28.1 GB
across a run; these are cumulative bytes written, while the observed
redo log capacity is a recycled 100 MiB. Undo and temporary allocation
need direct instrumentation because redo and sort counters cannot
measure those byte peaks.

Before proposing live SF 10, obtain separate permission and implement
exact target guards and manifest pins for that scale. Add phase and
throughput checkpoints, server temporary and undo-volume observation,
disk-growth projection, and monitoring that stays active during
blocking statements. Test interruption, rollback duration, storage
reclamation, and uncertain commits with isolated fixtures. Run one
variant at a time. Confirm the actual volume headroom can hold the
worst measured allocation and a rollback reserve. A single transaction
is plausible only if the staged resource evidence supports the redo,
undo and rollback duration. Any resumable alternative requires review
of atomicity, manifest-bound checkpoint identity, and full verification.

Stage C still requires authorization for SF 1 default-parameter
query adaptation and direct variant-to-original comparison, separate
qualification-answer checks, and exact-object Q15 grants and cleanup
for the two variants. Q15 EXPLAIN remains restricted by view visibility.

### Workload conditions before M5

The 150 GiB screen above is a construction and rollback scenario. It
does not validate query temporary-space bounds or concurrent execution.
Leave a separately measured reserve for worst-case JSON expansion,
dependent subquery work, materialization and sorting. Record session
temporary counters and observe OS volume usage during representative
single-query qualification. Keep verification scratch outside that
window so its disk demand can be attributed separately.

Plan proofs and the SF 1 default-parameter result checks precede any
SF 10 performance claim. Before measurement, approve SF 10 target
and scale guards, generated and pinned parameters, Q15 object-scoped
lifecycle and plan privileges, timeout policy, run order, cache and
warm-up boundaries, repetition count and failure reporting. The SF 1
15-minute statement limit is an operational qualification bound and
does not define SF 10 latency or a performance exclusion rule. Keep
default-parameter qualification separate from any formal workload
parameter design. Obtain distinct approval before changing transaction
strategy or global resource settings.

Gate 4C completed all SF 1 results and captured all 66 default
optimizer plans, including Q15 after exact-object visibility grants.
The two default S0 timeouts and the successful session-only retries
remain separate evidence. Final available disk was 184,306,491,392
bytes, about 21.7 GiB above the 150 GiB screen. This margin does not
establish worst-case query temporary-space or rollback requirements.
The [Gate 4C closure](../../milestones/M4_query_equivalence.md#gate-4c-final-closure)
records the required M5 decisions.
