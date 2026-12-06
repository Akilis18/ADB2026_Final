# Isolated S1 rollback rehearsal

Stage A3 authorizes this rehearsal after manual provisioning and
preflight. The executable gate is open only for this exact rehearsal.
Target only tpch_s1_rollback_rehearsal
with the approved S1 DDL and schema-required indexes. None of the
accepted SF 0.01, SF 1 or future SF 10 targets participates as a write
target.

The pinned accepted SF 1 files supply all six common relations
(1,160,030 rows), followed by the first 250,000 complete orders
and their 1,000,049 lines. The prefix ends at order key 1,000,000.
The accepted source has zero empty orders. Expected inserted
physical rows are 2,160,079, including zero residual headers.
The limit selects about one sixth of SF 1 orders and exercises
the S1 wide rows and two wide secondary indexes while keeping
the trial clearly smaller than SF 10. The earlier read-only
prefix check confirmed the line count without generating or
writing files. A future rehearsal creates temporary derived input
in its own run directory and cleans that scratch on normal exit.

## Administrator provisioning after authorization

```sql
SELECT CURRENT_USER(), @@GLOBAL.partial_revokes;
SELECT SCHEMA_NAME FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME='tpch_s1_rollback_rehearsal';
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
CREATE DATABASE tpch_s1_rollback_rehearsal CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
GRANT SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s1\_rollback\_rehearsal`.*
TO 'tpch_m2_loader'@'127.0.0.1';
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

Stop before CREATE if the target exists. Use the unescaped name
in the grant with partial_revokes=1. As administrator, verify
that TABLES (including views), TRIGGERS, ROUTINES and EVENTS each
have zero rows for the exact target. Confirm the grant and result to
the operator. The rehearsal uses no Q15 grant or view.

```sql
SELECT 'table/view', TABLE_SCHEMA, TABLE_NAME FROM information_schema.TABLES
WHERE TABLE_SCHEMA='tpch_s1_rollback_rehearsal'
UNION ALL
SELECT 'trigger', TRIGGER_SCHEMA, TRIGGER_NAME FROM information_schema.TRIGGERS
WHERE TRIGGER_SCHEMA='tpch_s1_rollback_rehearsal'
UNION ALL
SELECT 'routine', ROUTINE_SCHEMA, ROUTINE_NAME FROM information_schema.ROUTINES
WHERE ROUTINE_SCHEMA='tpch_s1_rollback_rehearsal'
UNION ALL
SELECT 'event', EVENT_SCHEMA, EVENT_NAME FROM information_schema.EVENTS
WHERE EVENT_SCHEMA='tpch_s1_rollback_rehearsal';
```

## Execution and cleanup

```powershell
& .venv/Scripts/python.exe scripts/tpch_sf10_construction.py rehearse --scale-factor 1 --stage s1 --schema tpch_s1_rollback_rehearsal --approved-live-phase --admin-confirmed-empty
```

Use the monitor wrapper instead of starting a second invocation. It
takes a baseline sample, launches exactly the command above and
observes the run through at least 60 seconds after its process exits.

```powershell
& .venv/Scripts/python.exe scripts/tpch_rehearsal_monitor.py --admin-confirmed-empty
```

The adapter acquires the target advisory lock, verifies the empty
inventory and grant, creates the approved S1 tables, confirms
metadata, then begins one data transaction. Insert common
relations in dependency order, then wide and residual rows using
the packet-aware batches and exact expected row counts. The owning
session will count every uncommitted table and record timestamps for
transaction start, insert completion, rollback request and acknowledgment.
After the exact counts and a resource check, intentionally
roll back instead of requesting commit. There is no commit intent
for the intentionally rolled-back data. The initial DDL remains.
An independent locked read-only session checks exact schema
inventory and zero committed rows in all eight relations. Both
locks must release. No automated schema removal is provided.

Start with at least 30 GiB free disk and 8 GiB available RAM.
Stop at the next checkpoint below 15 GiB free or 4 GiB available,
on a failed resource forecast, any mismatch, warning or competing
operation. Sampling is client-side about every five seconds of
active streaming; record independent five-second host samples during
rollback, which can block the client. Capture process working set,
insert counts and timings, rollback acknowledgment duration, global
redo and available free disk and memory. Capture session sorts and
temporary counts, and continue sampling until resources stabilize.
Resource-stop or interruption triggers rollback if possible. Lost
connections or interrupted rollback require read-only row and lock
reconciliation and a new review. A zero-row inventory cannot establish
that rollback completed within its target time unless timed directly.

When existing privileges allow, inspect
performance_schema status/session observations and InnoDB
tablespace file growth through read-only OS sampling. Global redo
is cumulative. History-list length and visible undo tablespace
growth are indirect, global observations, and file allocation can
outlive transactions. An administrator may optionally supply
read-only InnoDB metrics or status without granting broader
privileges. Exact per-transaction undo bytes may remain unavailable.

After reviewing the retained reports, an administrator may remove
the isolated rehearsal schema or revoke its grant only under
separate cleanup authorization and after confirming zero rows,
no active sessions and free locks. The tool never deletes the
schema. This rehearsal reduces uncertainty about bounded rollback,
interruption handling and resource monitoring. It cannot establish
full SF 10 atomic rollback capacity or its worst-case duration.

## Completed rehearsal

On 2026-12-06, the monitor launched the command above after the
administrator's confirmation and direct loader preflight. The owning
transaction verified 2,160,079 uncommitted rows across the eight
relations and then requested rollback. MySQL acknowledged after
18.753 seconds. No data commit was requested. Two read-only checks
confirmed zero committed rows across the eight retained tables.
The monitor observed the lock released and no residual rehearsal
sessions. Leave the empty definitions and schema in place pending a
separate cleanup decision.

[Milestone checkpoint](../../milestones/M5_formal_experiments.md#stage-a3-live-rollback-checkpoint)
records the per-relation counts and raw report paths.
[Capacity assessment](sf10_capacity_and_recovery.md#stage-a3-rehearsal-observations-and-conditional-assessment)
records the independent monitoring results and measurement limits.

## Further isolated live-safety verification, separate approval

The explicit rollback exercise does not cover statement timeout,
worker interruption, Q15 ownership or optimizer restoration.
Use two loader connections on a disposable target after separate
approval. Prefer the retained rehearsal schema after it is confirmed
empty and quiescent. It needs no additional schema-level privileges.
For Q15-only tests an administrator may provision the exact object
grant after confirming it is absent, using a harmless placeholder:

```sql
SELECT TABLE_NAME FROM information_schema.TABLES
WHERE TABLE_SCHEMA='tpch_s1_rollback_rehearsal' AND TABLE_NAME='m2_q15_revenue';
CREATE VIEW tpch_s1_rollback_rehearsal.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP, SHOW VIEW ON tpch_s1_rollback_rehearsal.m2_q15_revenue
TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_s1_rollback_rehearsal.m2_q15_revenue;
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

On the first loader session, run the following bounded timeout check
and verify MySQL error 3024 or record the actual outcome. Reset session
settings afterward and demonstrate a usable connection.

```sql
USE tpch_s1_rollback_rehearsal;
SET SESSION max_execution_time=200;
SELECT IF(SLEEP(2)=0,1,0);
SET SESSION max_execution_time=0;
SELECT 1;
```

For cancellation, record CONNECTION_ID() for loader session A and
start `SELECT IF(SLEEP(15)=0,1,0)`. From loader session B, confirm
that ID, exact schema, loader account and active SELECT in
performance_schema.processlist before issuing `KILL QUERY <A_ID>`.
Confirm that A's query stopped and that A can still run SELECT 1.
For a separate interruption attempt, close only the disposable
worker connection during the bounded SELECT. Confirm its session
and lock disappear before reusing the test target.

For Q15, A calls
`SELECT GET_LOCK('tpch_s1_rollback_rehearsal:m5:q15',1)`;
B calls the same and must receive 0. A checks absence, creates
`CREATE SQL SECURITY INVOKER VIEW m2_q15_revenue AS SELECT 1 AS supplier_no, 1 AS total_revenue`,
executes SELECT and EXPLAIN, drops its owned view and releases the
same lock. B must then acquire and release the lock. To test stale
detection, deliberately leave A's view after ending its owner
connection in a dedicated approved attempt. A new worker must stop
on existing-object detection. Preserve evidence and arrange
authorized manual removal of the fixture. Confirm the final inventory.

For optimizer restoration, capture `@@SESSION.optimizer_switch`
in `@m5_saved_optimizer`, apply
`SET SESSION optimizer_switch='derived_merge=off'`, run SELECT 1
and restore with `SET SESSION optimizer_switch=@m5_saved_optimizer`.
Assert exact equality after a normal operation and repeat restoration
after the separately approved timeout path. These tests remain pending.

## A4 full SF 1 late-failure rehearsal, pending approval

A3 has been accepted. Its retained tables report 607,879,168 combined
clustered and secondary bytes. Reusing them could absorb some inserts
inside already allocated extents and understate new volume demand.
Resetting the A3 schema would require destructive cleanup and would
discard the retained physical state. Use a fresh
`tpch_s1_late_rollback_rehearsal` instead. Preserve the A3 schema
and both raw reports. No partial-DDL recovery or empty-table reuse
path is authorized for the new target.

After explicit approval, use the local administrator session. Check
that the name is absent before CREATE. If it already exists, stop
for review. The escaped grant below is for `partial_revokes=0`;
use the unescaped schema name if the variable is 1.

```sql
SELECT CURRENT_USER(), @@GLOBAL.partial_revokes;
SELECT SCHEMA_NAME FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME='tpch_s1_late_rollback_rehearsal';
CREATE DATABASE tpch_s1_late_rollback_rehearsal
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
GRANT SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s1\_late\_rollback\_rehearsal`.*
TO 'tpch_m2_loader'@'127.0.0.1';
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
SET @target = 'tpch_s1_late_rollback_rehearsal';
SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=@target;
SELECT TRIGGER_NAME FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=@target;
SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=@target;
SELECT EVENT_NAME FROM information_schema.EVENTS WHERE EVENT_SCHEMA=@target;
```

Require all four inventory queries to return empty results, and record
administrator confirmation. After approval opens the separate late
execution gate, launch the wrapper exactly once from the repository root.

```powershell
& .venv/Scripts/python.exe scripts/tpch_rehearsal_monitor.py --late --admin-confirmed-empty
```

The wrapper independently observes the exact underlying command
below before launch, every five seconds where practical, and for at
least 60 seconds after exit. Use the wrapper as the execution entry point.

```powershell
& .venv/Scripts/python.exe scripts/tpch_sf10_construction.py rehearse-late --scale-factor 1 --stage s1 --schema tpch_s1_late_rollback_rehearsal --approved-live-phase --admin-confirmed-empty
```

Loader preflight checks authentication, full exact schema grant,
collation, strict mode, foreign keys, shared disk, visible empty
inventory, concurrent sessions, and the exact advisory lock
`tpch_s1_late_rollback_rehearsal:m5`. It checks the accepted SF 1
manifest and source files and the pinned reference and qualification
reports. The loader reads the accepted source directly. The approved
DDL creates eight base tables and their existing S1 indexes. DDL
persists independently of the one atomic data transaction.

| Relation | Expected stored rows |
| --- | ---: |
| REGION | 5 |
| NATION | 25 |
| SUPPLIER | 10,000 |
| CUSTOMER | 150,000 |
| PART | 200,000 |
| PARTSUPP | 800,000 |
| WIDE_LINEITEM | 6,001,215 |
| RESIDUAL_ORDERS | 0 |
| Total | 7,161,245 |

Require zero insertion warnings, exact owning-session counts and full
canonical comparison of all eight original relations totaling
8,661,245 reconstructed rows. The disk-backed verifier compares
canonical values and hashes, checks copied headers and residual
disjointness, and requires exactly 50,004 customers without orders.
Only after verification and the final resource check does the runner
reach the commit boundary and request rollback. It emits no data
commit intent. Require rollback acknowledgment, acknowledged release
of both lock acquisitions, independent exact zero counts, approved
inventory and no visible residual session. Preserve phase durations,
counts, canonical hashes, sampled scratch peak, resource and redo
observations, zero-row evidence and remaining allocation. Missing
acknowledgment is uncertain pending read-only reconciliation.

Retain the empty target and original evidence at trial closure. If
later separately authorized to remove the new schema, first preserve
and fingerprint the raw reports, establish all eight zero counts,
confirm only the approved tables exist, confirm no sessions using it
and verify `IS_FREE_LOCK('tpch_s1_late_rollback_rehearsal:m5')=1`.
Use the administrator session with the same grant escaping rule.

```sql
REVOKE SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s1\_late\_rollback\_rehearsal`.*
FROM 'tpch_m2_loader'@'127.0.0.1';
DROP DATABASE tpch_s1_late_rollback_rehearsal;
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
SELECT SCHEMA_NAME FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME='tpch_s1_late_rollback_rehearsal';
```

### A4 full rehearsal outcome

The monitored full SF 1 run passed on 2026-12-07 Taipei time.
It verified 7,161,245 uncommitted stored rows, 8,661,245
reconstructed rows, all eight pinned hashes and 50,004 customers
without orders before requesting rollback. MySQL acknowledged
after 297.313 seconds. Two read-only checks confirmed eight
approved empty tables and the monitor observed a free lock and
no residual session. Preserve the late target and A3 target
until separately authorized cleanup.

[Final milestone evidence](../../milestones/M5_formal_experiments.md#a42-completed-late-rollback)
records the hash inventory and timing evidence.

## Administrator cleanup for the three disposable schemas

This procedure is ready for separate operator approval and execution.
The closure review verified the A3 and A4 runner and monitor
fingerprints, both acknowledged rollbacks, exact zero-row counts,
and absence of a commit-intent record. The safety schema had no
objects. All three disposable schemas had no other sessions or
held rehearsal locks. Preserve the full ignored evidence paths
and hash inventory in the milestone report before cleanup.

Use MySQL Workbench as the local administrator. Keep other clients
disconnected from these targets. Run the inspection block first.
Expect three schemas at `utf8mb4_0900_bin`, eight InnoDB base
tables in each rehearsal schema, and zero table/view entries
for the safety schema. For each rehearsal schema, require exactly
`region`, `nation`, `supplier`, `customer`, `part`, `partsupp`,
`wide_lineitem`, and `residual_orders`, with all 16 count results
equal to zero. Require empty session, trigger, routine, event
and cross-schema inbound FK results. All six lock checks must
return 1. Capture the grants and allocation results. Stop before
revoking or dropping if any precondition differs or there is
an unresolved transaction outcome.

```sql
SELECT CURRENT_USER(), DATABASE(), @@GLOBAL.partial_revokes;
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';

SELECT SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME
FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME IN ('tpch_m5_live_safety', 'tpch_s1_rollback_rehearsal', 'tpch_s1_late_rollback_rehearsal');

SET SESSION information_schema_stats_expiry = 0;
SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE, ENGINE, DATA_LENGTH, INDEX_LENGTH, DATA_FREE
FROM information_schema.TABLES
WHERE TABLE_SCHEMA IN ('tpch_m5_live_safety', 'tpch_s1_rollback_rehearsal', 'tpch_s1_late_rollback_rehearsal')
ORDER BY TABLE_SCHEMA, TABLE_NAME;

SELECT TRIGGER_SCHEMA, TRIGGER_NAME FROM information_schema.TRIGGERS
WHERE TRIGGER_SCHEMA IN ('tpch_m5_live_safety', 'tpch_s1_rollback_rehearsal', 'tpch_s1_late_rollback_rehearsal');
SELECT ROUTINE_SCHEMA, ROUTINE_NAME FROM information_schema.ROUTINES
WHERE ROUTINE_SCHEMA IN ('tpch_m5_live_safety', 'tpch_s1_rollback_rehearsal', 'tpch_s1_late_rollback_rehearsal');
SELECT EVENT_SCHEMA, EVENT_NAME FROM information_schema.EVENTS
WHERE EVENT_SCHEMA IN ('tpch_m5_live_safety', 'tpch_s1_rollback_rehearsal', 'tpch_s1_late_rollback_rehearsal');

SELECT ID, USER, DB, COMMAND, STATE FROM performance_schema.processlist
WHERE DB IN ('tpch_m5_live_safety', 'tpch_s1_rollback_rehearsal', 'tpch_s1_late_rollback_rehearsal')
  AND ID <> CONNECTION_ID();

SELECT TABLE_SCHEMA, TABLE_NAME, CONSTRAINT_NAME, REFERENCED_TABLE_SCHEMA
FROM information_schema.KEY_COLUMN_USAGE
WHERE REFERENCED_TABLE_SCHEMA IN ('tpch_m5_live_safety', 'tpch_s1_rollback_rehearsal', 'tpch_s1_late_rollback_rehearsal')
  AND TABLE_SCHEMA NOT IN ('tpch_m5_live_safety', 'tpch_s1_rollback_rehearsal', 'tpch_s1_late_rollback_rehearsal');

SELECT IS_FREE_LOCK('tpch_m5_live_safety:m5'), IS_FREE_LOCK('tpch_m5_live_safety:m5:q15'),
       IS_FREE_LOCK('tpch_s1_rollback_rehearsal:m5'), IS_FREE_LOCK('tpch_s1_rollback_rehearsal:m5:q15'),
       IS_FREE_LOCK('tpch_s1_late_rollback_rehearsal:m5'), IS_FREE_LOCK('tpch_s1_late_rollback_rehearsal:m5:q15');

SELECT 'A3 region' AS relation_name, COUNT(*) AS row_count FROM tpch_s1_rollback_rehearsal.region
UNION ALL SELECT 'A3 nation', COUNT(*) FROM tpch_s1_rollback_rehearsal.nation
UNION ALL SELECT 'A3 supplier', COUNT(*) FROM tpch_s1_rollback_rehearsal.supplier
UNION ALL SELECT 'A3 customer', COUNT(*) FROM tpch_s1_rollback_rehearsal.customer
UNION ALL SELECT 'A3 part', COUNT(*) FROM tpch_s1_rollback_rehearsal.part
UNION ALL SELECT 'A3 partsupp', COUNT(*) FROM tpch_s1_rollback_rehearsal.partsupp
UNION ALL SELECT 'A3 wide_lineitem', COUNT(*) FROM tpch_s1_rollback_rehearsal.wide_lineitem
UNION ALL SELECT 'A3 residual_orders', COUNT(*) FROM tpch_s1_rollback_rehearsal.residual_orders
UNION ALL SELECT 'A4 region', COUNT(*) FROM tpch_s1_late_rollback_rehearsal.region
UNION ALL SELECT 'A4 nation', COUNT(*) FROM tpch_s1_late_rollback_rehearsal.nation
UNION ALL SELECT 'A4 supplier', COUNT(*) FROM tpch_s1_late_rollback_rehearsal.supplier
UNION ALL SELECT 'A4 customer', COUNT(*) FROM tpch_s1_late_rollback_rehearsal.customer
UNION ALL SELECT 'A4 part', COUNT(*) FROM tpch_s1_late_rollback_rehearsal.part
UNION ALL SELECT 'A4 partsupp', COUNT(*) FROM tpch_s1_late_rollback_rehearsal.partsupp
UNION ALL SELECT 'A4 wide_lineitem', COUNT(*) FROM tpch_s1_late_rollback_rehearsal.wide_lineitem
UNION ALL SELECT 'A4 residual_orders', COUNT(*) FROM tpch_s1_late_rollback_rehearsal.residual_orders;
```

The closure snapshot verified `partial_revokes=0` and the exact
escaped schema grants below. If the variable or SHOW GRANTS
output changes, stop and reconcile the stored grant spelling.
Do not mechanically change the escape spelling for existing grants.
After separate approval and a passing preflight, run each statement
in order. Stop and retain the result if any statement fails.
The database drops are irreversible and run outside a recovery
transaction.

```sql
REVOKE DROP, CREATE VIEW, SHOW VIEW ON `tpch_m5_live_safety`.`m2_q15_revenue`
FROM 'tpch_m2_loader'@'127.0.0.1';
REVOKE SELECT ON `tpch\_m5\_live\_safety`.*
FROM 'tpch_m2_loader'@'127.0.0.1';
REVOKE SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s1\_rollback\_rehearsal`.*
FROM 'tpch_m2_loader'@'127.0.0.1';
REVOKE SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s1\_late\_rollback\_rehearsal`.*
FROM 'tpch_m2_loader'@'127.0.0.1';

DROP DATABASE `tpch_m5_live_safety`;
DROP DATABASE `tpch_s1_rollback_rehearsal`;
DROP DATABASE `tpch_s1_late_rollback_rehearsal`;

SELECT SCHEMA_NAME FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME IN ('tpch_m5_live_safety', 'tpch_s1_rollback_rehearsal', 'tpch_s1_late_rollback_rehearsal');
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

Require zero remaining disposable schemas. Compare the saved
SHOW GRANTS outputs. Only the four revoked lines should disappear.
All six accepted schema grants and their six Q15 object grants
must still match. Record post-cleanup free disk and the SQL results.
