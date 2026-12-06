# Concurrent Q15 and future provisioning

| Option | Semantics and permissions | Measurement and recovery |
| --- | --- | --- |
| Serialize the accepted view on each schema | Keep the common INVOKER view name and SELECT. Grant exact-object CREATE VIEW and DROP, plus SHOW VIEW for EXPLAIN. | Named advisory lock and empty-object check, held through cleanup. View wait appears in throughput operation time. An interrupted server session releases the lock but may leave the view. |
| One predefined exact view per client | Same relational definition but qualified names differ, and each worker needs its own exact grants. | Avoids lock serialization but adds grant inventory, name provenance and leaked objects. May change contention and requires a separate control. |
| One common CTE strategy | Can preserve rows, but optimizer materialization/lifecycle differs from accepted Q15. | No view collision or view privilege. Requires methodological approval and renewed equivalence and plan checks across all schemas. |

Recommend serialized lifecycle for the primary protocol. Use one
schema-specific lock, for example tpch_s0_sf10:m5:q15, acquired on
the same executing session for at most 30 seconds. Check exact
absence while locked. Set an ownership marker in the client only
after successful creation, remove only that invocation's view,
verify absence and release the lock in finally. On disconnect or
uncertain cleanup, stop admissions on the affected schema and
reconcile ownership and inventory read-only before administrator
cleanup. Never automatically drop a view found during preflight.
Lock and cleanup overhead is common by policy but may differ in
observed contention. Report it explicitly.

Stage A2 implements this lifecycle in the guarded SF 10 workload
adapter. The worker verifies the exact-object privileges and records
lock wait, creation, SELECT fetch, cleanup and total operation time.
Competing workers use GET_LOCK on their own connection with the
same schema-specific key. Before create and after drop each worker
checks the reserved name. A stale view stops the lifecycle. When a
resource watchdog interrupts a query it targets the active SELECT,
leaving ownership cleanup to the original session. If a socket error
prevents cleanup or release, reconcile live inventory without
automatic removal. Only offline tests have exercised these paths.

## Future administrator-only SQL

Obtain later approval for schema creation, exact-schema grants and
the transaction strategy. Check current user, partial_revokes,
existing schemas, and loader grants. If any target exists, inspect it
before issuing creation statements. The examples use escaped
underscores for partial_revokes=0. For partial_revokes=1 use literal
schema names without backslashes in schema-level grants.

```sql
SELECT CURRENT_USER(), @@GLOBAL.partial_revokes;
SELECT SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME
FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME IN ('tpch_s0_sf10','tpch_s1_sf10','tpch_original_sf10');
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
CREATE DATABASE tpch_s0_sf10 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
CREATE DATABASE tpch_s1_sf10 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
CREATE DATABASE tpch_original_sf10 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
GRANT SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s0\_sf10`.* TO 'tpch_m2_loader'@'127.0.0.1';
GRANT SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s1\_sf10`.* TO 'tpch_m2_loader'@'127.0.0.1';
GRANT SELECT, INSERT, CREATE, REFERENCES ON `tpch\_original\_sf10`.* TO 'tpch_m2_loader'@'127.0.0.1';
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

Validate exact empty inventories before each load as administrator,
including all object types the loader may not see:

```sql
SELECT 'table/view', TABLE_SCHEMA, TABLE_NAME FROM information_schema.TABLES
WHERE TABLE_SCHEMA IN ('tpch_s0_sf10','tpch_s1_sf10','tpch_original_sf10')
UNION ALL SELECT 'trigger', TRIGGER_SCHEMA, TRIGGER_NAME FROM information_schema.TRIGGERS
WHERE TRIGGER_SCHEMA IN ('tpch_s0_sf10','tpch_s1_sf10','tpch_original_sf10')
UNION ALL SELECT 'routine', ROUTINE_SCHEMA, ROUTINE_NAME FROM information_schema.ROUTINES
WHERE ROUTINE_SCHEMA IN ('tpch_s0_sf10','tpch_s1_sf10','tpch_original_sf10')
UNION ALL SELECT 'event', EVENT_SCHEMA, EVENT_NAME FROM information_schema.EVENTS
WHERE EVENT_SCHEMA IN ('tpch_s0_sf10','tpch_s1_sf10','tpch_original_sf10');
```

Only after accepting the common Q15 strategy and approving workload
provisioning, confirm those exact view names are absent and run:

```sql
CREATE VIEW tpch_s0_sf10.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP, SHOW VIEW ON tpch_s0_sf10.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_s0_sf10.m2_q15_revenue;
CREATE VIEW tpch_s1_sf10.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP, SHOW VIEW ON tpch_s1_sf10.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_s1_sf10.m2_q15_revenue;
CREATE VIEW tpch_original_sf10.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP, SHOW VIEW ON tpch_original_sf10.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_original_sf10.m2_q15_revenue;
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE FROM information_schema.TABLES
WHERE TABLE_SCHEMA IN ('tpch_s0_sf10','tpch_s1_sf10','tpch_original_sf10')
  AND TABLE_NAME='m2_q15_revenue';
```

Expect the exact object grants and zero placeholder views. The
privilege plan needs no global FILE, broad DROP or additional account.
## A4 isolated Q15 safety fixture

This fixture is pending separate approval. Use the dedicated
`tpch_m5_live_safety` schema and only `m2_q15_revenue`. From the local
administrator session, verify the schema name is absent. Stop if
it exists. These grant statements assume `partial_revokes=0`;
use the unescaped schema name for the schema grant if it is 1.

```sql
SELECT CURRENT_USER(), @@GLOBAL.partial_revokes;
SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='tpch_m5_live_safety';
CREATE DATABASE tpch_m5_live_safety CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
GRANT SELECT ON `tpch\_m5\_live\_safety`.* TO 'tpch_m2_loader'@'127.0.0.1';
CREATE SQL SECURITY INVOKER VIEW tpch_m5_live_safety.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP, SHOW VIEW ON tpch_m5_live_safety.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_m5_live_safety.m2_q15_revenue;
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA='tpch_m5_live_safety';
SELECT TRIGGER_NAME FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA='tpch_m5_live_safety';
SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA='tpch_m5_live_safety';
SELECT EVENT_NAME FROM information_schema.EVENTS WHERE EVENT_SCHEMA='tpch_m5_live_safety';
```

Start with all four inventories empty, free lock, and the resource
floors in the [live-safety runbook](workload_measurement_protocol.md#a4-isolated-live-safety-runbook).
Use two dedicated authenticated loader sessions. Set
`SET SESSION lock_wait_timeout=3;` in each. Capture results and
timings separately. Treat any unexpected object, unconfirmed
ownership or lock release as a stop and preserve the observed
state for administrator inspection.

**Owner and contender.** On A, run the following. Require both
lock checks to return 1 and the inventory to be empty before CREATE.

```sql
USE tpch_m5_live_safety;
SELECT GET_LOCK('tpch_m5_live_safety:m5:q15',1) AS acquired;
SELECT IS_USED_LOCK('tpch_m5_live_safety:m5:q15')=CONNECTION_ID() AS owns_lock;
SELECT TABLE_NAME FROM information_schema.TABLES
WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='m2_q15_revenue';
CREATE SQL SECURITY INVOKER VIEW m2_q15_revenue AS SELECT 1 AS supplier_no, 1 AS total_revenue;
SHOW CREATE VIEW m2_q15_revenue;
SELECT * FROM m2_q15_revenue;
EXPLAIN FORMAT=JSON SELECT * FROM m2_q15_revenue;
```

On B, run `SELECT GET_LOCK('tpch_m5_live_safety:m5:q15',1);`.
Expect 0 within approximately one second while A owns the lock.
B records the owner ID using `IS_USED_LOCK` and executes no fixture
DDL. A verifies it still owns the lock and drops its own view with
`DROP VIEW m2_q15_revenue;`, checks absence, then runs
`SELECT RELEASE_LOCK('tpch_m5_live_safety:m5:q15');`. Expect 1.
B now acquires and releases the lock with the same commands, both
returning 1. Complete the sequence within 30 seconds after CREATE.
The observer verifies absence and a free lock.

**Stale fixture.** On fresh A, repeat the lock and absence checks
and create the same view. Close A with the fixture still present.
B independently confirms A's session is gone and the lock free.
B acquires it within one second, then runs the same inventory check.
The existing view must be classified as an unexpected object.
B records `SHOW CREATE VIEW m2_q15_revenue;`, releases its lock,
and performs no CREATE, DROP or SELECT from the stale fixture.
An observer verifies that the fixture definition still matches and
the lock is free. The stale check should finish within 30 seconds
of A disconnecting. Unexpected reuse or mutation is FAIL, loss of
ownership evidence is UNCERTAIN.

After verifying the exact stale test definition, no active fixture
owner and free lock, the administrator can remove the planned stale
fixture using `DROP VIEW tpch_m5_live_safety.m2_q15_revenue;`.
Independently repeat the inventory and lock check. With separate
cleanup approval, and after all loader sessions are closed and
inventories empty, the administrator can remove the grants and schema.

```sql
REVOKE CREATE VIEW, DROP, SHOW VIEW ON tpch_m5_live_safety.m2_q15_revenue FROM 'tpch_m2_loader'@'127.0.0.1';
REVOKE SELECT ON `tpch\_m5\_live\_safety`.* FROM 'tpch_m2_loader'@'127.0.0.1';
DROP DATABASE tpch_m5_live_safety;
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='tpch_m5_live_safety';
```
