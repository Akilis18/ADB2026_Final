# Q15 exact-object provisioning

Use the local administrator connection. First confirm that neither reserved
name exists. If either already exists, stop and inspect it.

```sql
SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE
FROM information_schema.TABLES
WHERE TABLE_SCHEMA IN ('tpch_s0_sf001', 'tpch_s1_sf001')
  AND TABLE_NAME = 'm2_q15_revenue';
```

If the result is empty, execute the established M2 placeholder procedure.

```sql
CREATE VIEW `tpch_s0_sf001`.`m2_q15_revenue` AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP ON `tpch_s0_sf001`.`m2_q15_revenue`
  TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW `tpch_s0_sf001`.`m2_q15_revenue`;

CREATE VIEW `tpch_s1_sf001`.`m2_q15_revenue` AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP ON `tpch_s1_sf001`.`m2_q15_revenue`
  TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW `tpch_s1_sf001`.`m2_q15_revenue`;
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

Recheck the inventory query. Expect zero rows and two additional exact
object grants. The schema-qualified names are distinct. S2 retains its
existing grant and accepted INVOKER view lifecycle. M4 uses that same
strategy for both variants. No database-wide grant is needed.

## SF 1 lifecycle grants

Use the administrator connection. First confirm an empty result:

```sql
SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE
FROM information_schema.TABLES
WHERE TABLE_SCHEMA IN ('tpch_s0_sf1', 'tpch_s1_sf1', 'tpch_original_sf1')
  AND TABLE_NAME = 'm2_q15_revenue';
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

S2 already has its lifecycle grant. Provision the variants only if their
grants are missing, then rerun the inventory and grant checks above.

```sql
CREATE VIEW tpch_s0_sf1.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP ON tpch_s0_sf1.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_s0_sf1.m2_q15_revenue;
CREATE VIEW tpch_s1_sf1.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP ON tpch_s1_sf1.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_s1_sf1.m2_q15_revenue;
```

## Optional SF 1 plan visibility, separate approval

MySQL EXPLAIN requires the query's execution privileges and SHOW VIEW on
referenced views. The existing schema SELECT grants cover the underlying
base tables in these INVOKER definitions. Exact-object SHOW VIEW is the
expected sufficient increment, subject to a live test on MySQL 9.3.0.
The same rule applies at both scales. Grant it only at the scale where
plan evidence is approved. Stage A remains accepted with its documented
SF 0.01 gap, so no SF 0.01 grant is required for this stage.
[MySQL EXPLAIN privilege requirements](https://dev.mysql.com/doc/refman/9.7/en/explain.html)

After separate approval and confirmation that all three names are absent,
use the same placeholder pattern because the named objects are transient.

```sql
CREATE VIEW tpch_s0_sf1.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT SHOW VIEW ON tpch_s0_sf1.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_s0_sf1.m2_q15_revenue;
CREATE VIEW tpch_s1_sf1.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT SHOW VIEW ON tpch_s1_sf1.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_s1_sf1.m2_q15_revenue;
CREATE VIEW tpch_original_sf1.m2_q15_revenue AS SELECT 1 AS placeholder;
GRANT SHOW VIEW ON tpch_original_sf1.m2_q15_revenue TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW tpch_original_sf1.m2_q15_revenue;
```

Rerun SHOW GRANTS and the empty-view inventory. The workload still
creates only the approved revenue view and drops it after each query.
