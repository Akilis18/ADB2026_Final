# Stage C pilot provisioning

Use the administrator connection in Workbench. Check
`SELECT CURRENT_USER(), @@GLOBAL.partial_revokes;` and inspect any existing
`tpch_s0_sf001` or `tpch_s1_sf001` before proceeding. For new,
empty targets, reuse the existing `tpch_m2_loader@127.0.0.1` account.

```sql
CREATE DATABASE tpch_s0_sf001 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
CREATE DATABASE tpch_s1_sf001 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
GRANT SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s0\_sf001`.* TO 'tpch_m2_loader'@'127.0.0.1';
GRANT SELECT, INSERT, CREATE, REFERENCES ON `tpch\_s1\_sf001`.* TO 'tpch_m2_loader'@'127.0.0.1';
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

Use literal schema names without backslashes in the schema-level grants
if `partial_revokes=1`. The escaped names above apply when it is 0.
No separate object grants are needed for Stage C. In particular, Stage C
does not create workload views. Keep the existing local loader credentials
and original database grants. The tools read S2 without writes.

After provisioning, close any session using the variant schemas for writes.
The initial loader requires each target to have no tables or views. Review
any failed attempt before retrying because MySQL can retain created DDL
after an insert rollback.

Before handing off, use the administrator session to confirm both targets
contain zero objects, including objects the loader cannot see:

```sql
SELECT 'tables/views' AS kind, TABLE_SCHEMA AS target, TABLE_NAME AS object_name
FROM information_schema.TABLES WHERE TABLE_SCHEMA IN ('tpch_s0_sf001', 'tpch_s1_sf001')
UNION ALL
SELECT 'triggers', TRIGGER_SCHEMA, TRIGGER_NAME
FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA IN ('tpch_s0_sf001', 'tpch_s1_sf001')
UNION ALL
SELECT 'routines', ROUTINE_SCHEMA, ROUTINE_NAME
FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA IN ('tpch_s0_sf001', 'tpch_s1_sf001')
UNION ALL
SELECT 'events', EVENT_SCHEMA, EVENT_NAME
FROM information_schema.EVENTS WHERE EVENT_SCHEMA IN ('tpch_s0_sf001', 'tpch_s1_sf001');
```

Expect an empty result grid. If any object appears, preserve it and report
the inventory for review.
