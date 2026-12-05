# M2 — Original TPC-H MySQL database

**Checkpoint: 2026-12-06 · Gate 1 and Gate 2 passed · M2 accepted**

### Stage C administrator provisioning

In the local **administrator** connection, check `CURRENT_USER()`,
`@@GLOBAL.partial_revokes`, and whether `tpch_original_sf1` already
exists. For a new empty schema, reuse the existing loader account:

```sql
CREATE DATABASE `tpch_original_sf1`
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
GRANT CREATE, INSERT, REFERENCES, SELECT ON `tpch\_original\_sf1`.*
  TO 'tpch_m2_loader'@'127.0.0.1';
CREATE VIEW `tpch_original_sf1`.`m2_q15_revenue` AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP ON `tpch_original_sf1`.`m2_q15_revenue`
  TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW `tpch_original_sf1`.`m2_q15_revenue`;
SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

The escaped grant applies when `partial_revokes=0`. If it is `1`,
use the unescaped schema name in the schema-level grant only. If the
schema already exists, inspect its objects and grants before applying
these instructions. The placeholder is created and removed solely to
attach the exact-name grant. Preserve the existing pilot grants and
credentials.

## Repository and artifact baseline

The starting tree was clean on `workspace/akilis`, tracking
`origin/workspace/akilis`, at accepted M1 commit
`a314aaa7a2525924d7e36c1ed050e269c93d6a36`. M2 work is on
`feat/m2-original-tpch` from that commit. Stages A and B authorize the
original schema and the SF 0.01 functional pilot. SF 1 qualification is
Stage C and requires approval after Gate 1. SF 10 remains the formal
experiment scale.

The M1 validator passed for the existing SF 0.01 dataset and repeated
outputs, covering eight files, 22 SQL files, and 22 parameter logs.
The eight files contain **86,805 rows** and **10,666,429 bytes**.
The scale-specific M1 manifest SHA-256 was
`bd5e455aae52e0443f15725896309835e58db6e20956dc78582aca484443bf49`.
Both generator executables match the hashes in M1. The specification
is 3.0.1 and the executables are 3.0.0 build 0. The supplied answers
directory contains 22 qualification output files.

MSVC C4477 warnings affect diagnostic formatting for row numbers and
seed usage/values. The inspected warning sites pass 64-bit values
to narrower format conversions. The seed update operations are separate
from these messages. C4311/C4312 warnings affect legacy integer/pointer
round trips in `print.c`. In the pilot printing path the affected
integer values include small fields such as order shipping priority and
nation region key. Identifiers are printed with the separate 64-bit
path. The repeat and integrity checks establish pilot behavior. SF 1
qualification and formal-scale generator validation remain necessary.

## Schema specification

The [DDL](../../sql/original/schema.sql) implements all 61 attributes
from the toolkit's `dss.ddl` and the eight foreign-key constraints from
`dss.ri`. The differences from the specification's constraint list are
documented below. Table and
column names use lowercase MySQL identifiers. Source field order and
nullability are preserved. The DDL is the source of truth for column
names, widths, keys, and the loader's conversion rules.

| Order | Table | Columns | Primary key | Foreign-key parents |
| ---: | --- | ---: | --- | --- |
| 1 | `region` | 3 | `r_regionkey` | |
| 2 | `part` | 9 | `p_partkey` | |
| 3 | `nation` | 4 | `n_nationkey` | REGION |
| 4 | `supplier` | 7 | `s_suppkey` | NATION |
| 5 | `customer` | 8 | `c_custkey` | NATION |
| 6 | `partsupp` | 5 | `ps_partkey, ps_suppkey` | PART, SUPPLIER |
| 7 | `orders` | 9 | `o_orderkey` | CUSTOMER |
| 8 | `lineitem` | 16 | `l_orderkey, l_linenumber` | ORDERS, PARTSUPP on `l_partkey, l_suppkey` |

| Source type | MySQL mapping |
| --- | --- |
| Identifier and integer | Signed `INT`. At SF 10, 15 million orders and the supplied two inserted sparse-key bits imply a base order key below 60 million for the current generator formula. Other base identifier limits are smaller. Validate observed ranges at each authorized scale. |
| Exact decimal | `DECIMAL(15,2)`. Preserves bundled DDL precision for amounts, discounts, taxes, and quantities. Integer quantity text is converted exactly. |
| Fixed and variable text | Original `CHAR(N)` and `VARCHAR(N)` widths, using `utf8mb4_0900_bin`. The server was directly verified to support the collation. Binary comparison preserves case distinctions in predicates. Source text is retained, and trailing ASCII spaces are canonicalized only for `CHAR` comparisons because MySQL strips CHAR padding on retrieval. |
| Date | `DATE` with explicit ISO calendar parsing. |

All tables use InnoDB. Primary keys supply clustered indexes. InnoDB
will reuse eligible prefixes or create supporting indexes for FKs.
The verifier inventories the actual indexes after DDL. No workload-specific
secondary indexes or normalization changes are included.

### Adopted reference-schema constraint policy

Live MySQL metadata, the project DDL, and the toolkit `dss.ri` agree
on the following eight constraints. The composite relationship occupies
two rows in `KEY_COLUMN_USAGE` and counts as one constraint.

| Constraint | Child columns | Parent columns |
| --- | --- | --- |
| `fk_nation_region` | `nation(n_regionkey)` | `region(r_regionkey)` |
| `fk_supplier_nation` | `supplier(s_nationkey)` | `nation(n_nationkey)` |
| `fk_customer_nation` | `customer(c_nationkey)` | `nation(n_nationkey)` |
| `fk_partsupp_part` | `partsupp(ps_partkey)` | `part(p_partkey)` |
| `fk_partsupp_supplier` | `partsupp(ps_suppkey)` | `supplier(s_suppkey)` |
| `fk_orders_customer` | `orders(o_custkey)` | `customer(c_custkey)` |
| `fk_lineitem_orders` | `lineitem(l_orderkey)` | `orders(o_orderkey)` |
| `fk_lineitem_partsupp` | `lineitem(l_partkey,l_suppkey)` | `partsupp(ps_partkey,ps_suppkey)` |

TPC-H 3.0.1 Clause 1.4.1 describes the logical references. Clause
1.4.2.3 lists ten constraints if foreign-key constraints are used, including
direct LINEITEM references to PART and SUPPLIER in addition to the
composite reference. The adopted reference schema follows the toolkit's
eight explicit constraints for this TPC-H-based study. It does not claim
the specification's ten-constraint implementation.

Each LINEITEM pair is non-null and must match a PARTSUPP row. That
row's part and supplier must in turn exist. Thus the composite and
PARTSUPP constraints jointly imply both direct parent relationships
and also validate the supplier-part pairing.

MySQL reports **eight clustered primary indexes and six secondary
indexes**. The secondary leading columns are `n_regionkey`,
`s_nationkey`, `c_nationkey`, `ps_suppkey`, `o_custkey`, and
`(l_partkey,l_suppkey)` on their respective tables. The PARTSUPP and
LINEITEM primary prefixes cover their other child references.
If added, a direct LINEITEM-to-PART constraint could use the composite
secondary index's leading part key. A direct LINEITEM-to-SUPPLIER
constraint would need a supplier-leading index, increasing storage and
changing the available access paths. Retain the eight constraints
and observed indexes as the reference policy at subsequent scales.
Any later deviation should be disclosed in experimental comparisons.
[InnoDB foreign-key index rules](https://dev.mysql.com/doc/refman/9.7/en/create-table-foreign-keys.html)

## Administrator provisioning

In MySQL Workbench, open the local administrator connection to
`127.0.0.1:3306`. Confirm the account and check for existing pilot objects.

```sql
SELECT CURRENT_USER(), @@GLOBAL.partial_revokes;
SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA
WHERE SCHEMA_NAME = 'tpch_original_sf001';
SELECT User, Host FROM mysql.user WHERE User = 'tpch_m2_loader';
```

If either object already exists, inspect it and its grants first. The
initial loader requires an empty schema. Existing tables and accounts
require explicit review before reuse.

For new objects, run these statements in the administrator tab, replacing
`<LOCAL_PASSWORD>` locally with a properly quoted new password:

```sql
CREATE DATABASE `tpch_original_sf001`
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
CREATE USER 'tpch_m2_loader'@'127.0.0.1' IDENTIFIED BY '<LOCAL_PASSWORD>';

GRANT CREATE, INSERT, REFERENCES, SELECT
  ON `tpch\_original\_sf001`.* TO 'tpch_m2_loader'@'127.0.0.1';

CREATE VIEW `tpch_original_sf001`.`m2_q15_revenue` AS SELECT 1 AS placeholder;
GRANT CREATE VIEW, DROP ON `tpch_original_sf001`.`m2_q15_revenue`
  TO 'tpch_m2_loader'@'127.0.0.1';
DROP VIEW `tpch_original_sf001`.`m2_q15_revenue`;

SHOW GRANTS FOR 'tpch_m2_loader'@'127.0.0.1';
```

If `partial_revokes` is `1`, omit the backslashes in the schema-level
`GRANT` only. The administrator creates and removes a placeholder to grant
view creation and cleanup on exactly one object name. Its object grant
persists after the placeholder is dropped. Foreign-key indexes are created
by InnoDB during table creation. The loader uses CREATE, INSERT, SELECT,
and REFERENCES for the pilot, with no standalone index changes.
[MySQL GRANT](https://dev.mysql.com/doc/refman/9.7/en/grant.html)
[InnoDB foreign-key privileges](https://dev.mysql.com/doc/refman/9.7/en/create-table-foreign-keys.html)

Add these fields to the existing ignored `.env`. Use the new password
locally and keep the existing M0 fields for the M0 smoke test.

```dotenv
MYSQL_M2_USER=tpch_m2_loader
MYSQL_M2_PASSWORD=
```

The user completed provisioning and executed the pilot load,
integrity verification, and query runner. A direct read-only check
authenticated `tpch_m2_loader@127.0.0.1` on MySQL 9.3.0 with
`tpch_original_sf001` selected. `SHOW GRANTS` confirmed escaped
schema-level CREATE, INSERT, REFERENCES and SELECT, object-level
CREATE VIEW and DROP on the reserved Q15 name, and global USAGE only.

## Loader, integrity checks, and commands

The loader restricts writes to `tpch_original_sf001` at SF 0.01 and
checks the selected database, authenticated loader identity, enabled FKs,
and strict SQL mode. It verifies source file sizes and hashes against
the repeat-verified manifest before connecting. An advisory lock
serializes cooperating M2 operations. Any existing schema object stops
the initial loader before writes.

The loader streams ASCII rows and consumes exactly one terminal pipe,
retaining other whitespace. It uses typed values and parameterized
INSERT batches of 500 rows, configurable from 1 to 1,000. DDL is tracked
separately because MySQL commits table creation. Data insertion and
precommit content verification run in one InnoDB transaction. An
insert error, warning, count discrepancy, or content difference rolls
back the data. A DDL failure can leave created tables in place. Inspect
the report and actual schema before retrying. If a connection fails
during commit, reconcile actual contents before any retry.

The verifier checks ordered column metadata, PK/FK definitions and
index inventory. It streams each MySQL table in primary-key order
against source rows ordered in a temporary disk-backed SQLite table.
It compares each canonical row, records ordered content hashes and
counts, and separately counts customers without orders in source and
MySQL. This verifies the stored facts independently of row counts.
The user executed these commands from the repository root for the
initial pilot:

```powershell
$pilotSchema = 'tpch_original_sf001'
& .venv/Scripts/python.exe scripts/tpch_pilot.py load --scale-factor 0.01 --schema $pilotSchema
& .venv/Scripts/python.exe scripts/tpch_pilot.py verify --scale-factor 0.01 --schema $pilotSchema
& .venv/Scripts/python.exe scripts/run_tpch_pilot_queries.py --scale-factor 0.01 --schema $pilotSchema
```

The original reports in ignored `build/m2/` were retained. The load
report shows all eight tables created in dependency order, **86,805
insertions**, zero insertion warnings, and a **committed** data
transaction. All eight ordered content hashes agree between the
user's load and verify reports. A direct rerun of the verifier's
schema and content functions in a read-only transaction reproduced all
eight counts and hashes and verified **500 customers without orders**.
Live metadata showed exactly eight original base tables and no
`m2_q15_revenue` view.

| Relation | Verified input and MySQL rows | Ordered canonical SHA-256 |
| --- | ---: | --- |
| REGION | 5 | `6bdf964235aa1f647f64b9c8b957e45f38178bb08880560943501ec3e36b3b26` |
| PART | 2,000 | `417600c66f2c9455960627b985d65ecab2fc04f69f61c4de73e0bbec621181ce` |
| NATION | 25 | `888533fb0e22d227d5f1beb45fb692e1a10b2788335d9760eaaae0c6931d1a41` |
| SUPPLIER | 100 | `575d785e5652b74568449272a37ef0a9292417d073a4b0cccc652ab4fca5c147` |
| CUSTOMER | 1,500 | `154067a721f9700fc976d7082f64c3da1cfd964ffc02d063c7915512bcfeeabd` |
| PARTSUPP | 8,000 | `61ae52a4a6f722d70e7c12b5c9cf88392d1c337096e643c777479fb675bb632c` |
| ORDERS | 15,000 | `463690586a8eef3cf6fb8708fdf43dec9d20efff362b35ac4cf25b025846d03f` |
| LINEITEM | 60,175 | `7cfaa06ac2a727cb60fe710cada37a83b5d891b998948f1eeb014eef223aa0d9` |
| **Total** | **86,805** | |

The initial load is complete. Keep the populated pilot for
regression and use the read-only verification path for future checks.

### Bulk-loading plan

The pilot used batch INSERT with schema-scoped INSERT. For the first
authorized SF 1 integration attempt, use the same bounded batch INSERT
technique after extending the pilot-only guards, manifest, and DDL/load
workflow to a separately authorized SF 1 schema. The pilot confirms
correctness of this path. Design and profile the SF 1 transaction and
recovery policy before the full load. A new bulk loader is unnecessary
for the first integration attempt unless a bounded trial shows
unacceptable runtime, redo growth, or disk and memory usage.
`LOAD DATA LOCAL INFILE` currently cannot run because `local_infile=0`.
It would require server and client enablement and strict warning and
row-loss checks. Server-side `LOAD DATA INFILE` needs an administrator
with global FILE and files under the configured Uploads directory.
The project account should continue without FILE. Treat server and
client configuration changes as separately approved operations.

Before adopting bulk loading, test exact pipe fields, CRLF, ASCII input,
literal backslashes and escape policy, numeric/date conversions, empty
and padded strings, and treatment of the terminal delimiter. One
approach is a terminal input variable that consumes the empty final
field. Check rejected input, SQL warning codes, and imported row counts,
then run the same key-ordered content comparison. Evaluate chunked
commits or a dedicated staged load with explicit recovery before
using larger files.
[MySQL LOAD DATA](https://dev.mysql.com/doc/refman/8.4/en/load-data.html)

## Query adaptations and execution status

The adapter consumes the verified raw M1 SQL and parameter logs and
writes local MySQL SQL under ignored `build/m2/adapted/`. This preserves
the originals and avoids redistribution of complete toolkit-derived SQL.

- All 22 queries lose the SQL Server `GO` and `SET ROWCOUNT` directives.
  Q2, Q3, Q10, Q18, and Q21 get the corresponding `LIMIT` after their
  existing `ORDER BY`. Other queries retain their original row semantics.
- Q1 removes only the interval precision suffix from `DAY (3)`.
  Date literals and interval values are preserved.
- Q13 names the inner COUNT expression directly and removes the
  derived-table column alias list. The LEFT JOIN and the comment
  predicate remain in the original clause.
- Q15 uses an invoker-security view with the reserved name
  `m2_q15_revenue`. It refuses a pre-existing object and drops a view
  it created in a finally block. If cleanup fails or the process is
  interrupted, inspect the reserved view and coordinate recovery before
  another query run. Query limits and view lifecycle have offline tests.

The offline adapter successfully produced **Q1–Q22** from the SF 0.01
seed-1729 parameter set. Independent Python calculations from source
files are ready for Q4 (correlated EXISTS), Q6 (filtered aggregation),
Q13 (outer join and distribution), and Q15 (supplier join and view
result). The source checks yielded 5, 1, 32, and 1 result rows,
respectively. Q6 independently evaluated to **1787210.8441**.
The query runner also checks result shape and row limits and records
input hashes, parameters, output columns, counts, an order-sensitive
result hash, warnings, errors, and diagnostic durations. Hashes retain
duplicates and row order. Ordering ties and SF 1 reference tolerances
require query-specific treatment in Stage C.

The user-run `queries.json` reports **22/22 PASS** with **zero SQL
warnings**. Each of the 22 current adapted SQL files matches its stored
SHA-256 in `adaptation.json` and `queries.json`, and matches the byte
output obtained by reapplying the adapter to the corresponding
verified M1 raw SQL. Raw hashes and seed-1729 parameter lists match
across the M1 manifest and both M2 reports. All four M2 reports identify
the accepted M1 manifest SHA-256 stated above. Q18 returned zero rows
for its pilot parameter set and passed the recorded shape check.

| Query | Rows | Query | Rows | Query | Rows | Query | Rows |
| --- | ---: | --- | ---: | --- | ---: | --- | ---: |
| Q1 | 4 | Q7 | 4 | Q13 | 32 | Q19 | 1 |
| Q2 | 6 | Q8 | 2 | Q14 | 1 | Q20 | 3 |
| Q3 | 10 | Q9 | 175 | Q15 | 1 | Q21 | 2 |
| Q4 | 5 | Q10 | 20 | Q16 | 312 | Q22 | 7 |
| Q5 | 5 | Q11 | 21 | Q17 | 1 | | |
| Q6 | 1 | Q12 | 2 | Q18 | 0 | | |

Four representative queries were directly rechecked against independent
calculations from the source files. The values, row order, and canonical
result hashes matched the user execution report:

| Query | Observed and independently calculated result |
| --- | --- |
| Q4 | Five priority counts in order: `1-URGENT=91`, `2-HIGH=101`, `3-MEDIUM=114`, `4-NOT SPECIFIED=125`, `5-LOW=122`. |
| Q6 | Exact decimal revenue **1787210.8441**. |
| Q13 | All 32 ordered histogram buckets matched. The zero-order bucket had **500 customers**. The next three buckets were `(8, 67)`, `(10, 66)`, and `(12, 65)` as `(qualifying order count, customer count)`. |
| Q15 | The full supplier row matched, with supplier key **60** and exact revenue **1290980.2899**. The direct recheck used a CTE for the view body, so it did not create or drop a view. |

The exact Q15 view lifecycle is evidenced by the user's successful
execution report and the direct absence check for the reserved view.
The pilot exercises all 22 statements, with independent semantic
comparisons for four. SF 1 reference-answer correctness remains open.

### Engineering diagnostics

Summing the eight per-table insertion intervals in `load.json` gives
**3.3883592 s**. This excludes DDL, comprehensive content verification,
and final commit latency. Summing the 22 `diagnostic_seconds` values
in `queries.json` gives **2.7437133 s**. These intervals include client
fetch and result checks, and Q15 includes view creation and cleanup.
Both are single pilot engineering diagnostics. They establish neither
formal benchmark performance nor a time estimate for SF 10.

## Regression and resource evidence

| Verification | Status |
| --- | --- |
| M0 authenticated Python smoke test | PASS, exit 0 |
| M1 repeat comparison at SF 0.01 | PASS, eight datasets, 22 SQL files and 22 logs |
| DDL compared with toolkit schema and RI files | PASS, 61 columns, eight PKs and eight FKs |
| M2 typed parse and manifest checks | PASS, all 86,805 input rows parsed |
| M2 user load, stage verification, and query reports | PASS, committed, eight hashes, 22 successful queries |
| M2 direct read-only verification | PASS, live metadata, all stored rows and four representative query results rechecked |
| Offline regression suite | PASS, 19 tests including all 10 M0/M1 tests |
| Dependency consistency | PASS, `pip check` |
| Git hygiene | PASS, tracked and untracked whitespace and local exclusions |

The workspace and confirmed MySQL data-directory volume are both on
`C:\`. MySQL reported its data directory beneath
`C:\ProgramData\MySQL\MySQL Server 9.3\Data\`. At Gate 1, the volume had
**188,025,458,688 free bytes (175.1 GiB)** out of 1,023,129,153,536 bytes. Windows reported
**68,470,730,752 usable RAM bytes (63.8 GiB)**, with
**31,307,710,464 bytes (29.2 GiB)** available at the memory sample.
These are point-in-time values.

MySQL 9.3.0 reported `REPEATABLE-READ`, a 128 MiB InnoDB buffer pool,
16 KiB pages, a 64 MiB maximum packet, `foreign_key_checks=1`,
`partial_revokes=0`, `lower_case_table_names=1`, and
`STRICT_TRANS_TABLES` and `ONLY_FULL_GROUP_BY` in the session SQL
mode. `local_infile=0` and `secure_file_priv` points to the MySQL
Uploads directory. No global settings changed.

| Relation | Clustered table bytes estimate | Secondary index bytes estimate |
| --- | ---: | ---: |
| REGION | 16,384 | 0 |
| PART | 360,448 | 0 |
| NATION | 16,384 | 16,384 |
| SUPPLIER | 49,152 | 16,384 |
| CUSTOMER | 327,680 | 49,152 |
| PARTSUPP | 2,637,824 | 147,456 |
| ORDERS | 2,637,824 | 278,528 |
| LINEITEM | 9,977,856 | 2,637,824 |
| **Total** | **16,023,552** | **3,145,728** |

These are InnoDB `information_schema.TABLES` page-allocation
estimates with the stats cache bypassed for the inspection session.
The combined **19,169,280 bytes** exclude separate estimates of free
space, redo and temporary files, and are unsuitable as exact file
sizes or formal storage measurements.

A pilot-byte extrapolation suggests roughly **1.07 GB raw** at SF 1.
The generator's SF 1 disk guard is 3 GiB. Plan additional capacity
for SQLite indexes/journal, MySQL clustered and FK indexes, redo and
temporary files, and optional repeat data. The extrapolation estimates
raw output only. SF 1 runtime, peak scratch usage and MySQL storage
have yet to be measured.

## Gate 1 checklist and planned Stage C

- [x] Accepted M1 baseline, branch, pilot inputs, and generator hashes verified.
- [x] Original schema, credential-free provisioning, and loader implemented.
- [x] Pilot data parsing, offline regression, and Q1–Q22 adaptation passed.
- [x] Resource snapshot, bulk-loader options, and compiler concerns documented.
- [x] Dedicated pilot database and loader account provisioned and verified.
- [x] Eight tables created and 86,805 rows loaded, with exact contents and keys verified.
- [x] All 22 queries passed on MySQL and four independent semantic checks agreed.
- [x] Toolkit constraint policy resolved and preserved.
- [x] Stage C separately authorized.

### Stage C execution plan

1. Obtain approval for SF 1. Verify current capacity for raw and
   optional repeat data, validation scratch indexes and journals,
   InnoDB tables and indexes, redo, and temporary files. Plan stop
   conditions and record the native generator hashes and unresolved
   compiler warnings. Preserve the pilot and its reports.
2. Generate the unmodified SF 1 population required by specification
   Clause 4.1.2 in a scale-specific directory, with no refreshes.
   Validate hashes, cardinalities, domains, key ranges, and exact
   relationships. Recheck outputs sensitive to legacy warnings.
   Measure generation and validation separately for elapsed time,
   peak process memory, disk scratch use, and output sizes.
3. Prepare a separate, manually provisioned SF 1 schema and least
   privileges after approval. Extend the loader and verifier to gate
   on that explicit scale and schema and consume the verified SF 1
   manifest. Keep the eight-FK and index policy. Start with the
   parameterized batch path and assess insert throughput, redo and
   disk usage on a bounded load before choosing the full transaction
   strategy. If that path is unsuitable, test the documented bulk
   alternatives and compare every value and warning on controlled
   input before adopting one.
4. Predeclare load failure recovery. Record DDL and each committed
   step. If DML fails, verify rollback and inspect the actual schema;
   DDL can persist. Reconcile uncertain commits against exact counts
   and hashes. Stopping on existing objects prevents duplicate loads.
   Seek explicit recovery approval before dropping, truncating, or
   rebuilding anything. Rerun complete structural and content checks
   before accepting a recovered load.
5. Add qualification parameter mode using QGEN `-d -s 1`, retaining
   raw and adapted SQL, generation logs, parameters, and hashes.
   Run all 22 queries on the verified SF 1 population. Compare with
   `dbgen/answers/` and the specification's query-specific output
   rules. Preserve column order, row multiplicity, required order,
   and case. Apply only the documented numeric rules in Clause
   2.1.3.5. Singleton values, counts, count-like sums, and designated
   quantity sums are exact. Apply the specified SUM and AVG/ratio
   tolerances to the mapped output columns, including mixed cases
   for Q8, Q14, and Q17. Investigate every mismatch and record it
   before any approval to proceed.
6. Report generation, validation, loading, comparison and recovery
   evidence separately. Measure actual storage and resource peaks
   before estimating SF 10 needs. Keep qualification runs and
   engineering diagnostics separate from formal experiments.

## Git status

The working branch is `feat/m2-original-tpch` at the accepted M1
commit. The tracked change extends `.env.example`. The schema, pilot
loader/verifier, query adapter/runner, offline tests, and this document
are new project files. No files are staged. Generated SQL, diagnostics,
SQLite files and pilot data remain local and ignored.

## Stage C evidence and Gate 2

The user accepted Gate 1 and authorized SF 1 qualification on
`feat/m2-original-tpch`. The supplied specification's database population
and query validation clauses require SF 1, with default query parameters
and no refresh activity. The toolkit README and QGEN source confirm
`dbgen -s 1` and `qgen -s 1 -d`. The package and specification are
revision 3.0.1. Both accepted MSVC x64 binaries still report 3.0.0 build 0.
Their SHA-256 hashes match M1:

- DBGEN `1ef139a20f6c0e44caae241c96460210863aa1fc498a473a7867a610e10ce37c`.
- QGEN `5a9c645b352cf6cdd182cfd37135aa99f4fd2750c611fb8a78500ae7360a334a`.

The 126 inventoried original toolkit files still match. The warning review
above remains applicable. SF 1 structure, counts, and keys passed, while
qualification results are still needed to establish answer correctness.

### Resource preflight and loader

Before generation, `C:\` had **187,887,497,216 free bytes (175.0 GiB)**.
The workspace, MySQL data directory, MySQL temporary directory, and SQLite
scratch directory on this workstation all use that volume. Windows
reported **68,470,730,752 usable RAM bytes** and **32,715,550,720 available
bytes (30.5 GiB)**. MySQL 9.3.0 still had a 128 MiB InnoDB buffer pool,
100 MiB redo capacity, 64 MiB maximum packet, `REPEATABLE-READ`,
`foreign_key_checks=1`, `local_infile=0`, `partial_revokes=0`, and
the previously documented Uploads restriction. Direct read-only pilot
verification reproduced all eight canonical hashes and 500 customers
without orders. The pilot's clustered and secondary estimates remained
16,023,552 and 3,145,728 bytes.

Stage C reserved at least **30 GiB free disk** across the involved volumes
and **8 GiB available RAM** at preflight. The disk floor allows for raw
files, SQLite key validation and full-content comparison, InnoDB data,
indexes, redo/undo and temporary writes, and recovery headroom. It is a
conservative gate, separate from measured consumption. Before a load,
recheck resource availability. Refuse a nonempty target, disabled
foreign keys, non-strict SQL mode, artifact mismatches, and insufficient
disk. Stop on SQL warnings, row discrepancies, connection failures,
or reliably detected resource exhaustion. Preserve the diagnostic
reports and reconcile server state before recovery.

The existing loader now accepts only the explicit mappings `0.01 →
tpch_original_sf001` and `1 → tpch_original_sf1`. SF 1 requires a
validated qualification manifest, and its row counts drive the exact
content comparison. Reports and SQLite scratch for SF 1 load and
verification go under `build/m2/sf1/` separately from all pilot reports.
The first attempt retains bounded 500-row INSERT batches and one InnoDB
data transaction, with streamed reads and a temporary SQLite canonical
comparison before commit. The 64 MiB packet setting exceeds the batch size
for the declared row widths. The 5-second connection timeout limits
authentication setup, while SQL execution and rollback can take
substantially longer. Redo capacity is a sizing input. It does not bound
total write volume or undo retained during a large transaction.
The SF 1 transaction, full content comparison, and scratch peaks require
measurement. DDL persists after a failed load, DML rolls back before
commit, and a lost commit acknowledgement requires checking actual
contents. There is no automatic destructive retry.

### Generated SF 1 population and default queries

The exact recorded generator forms are:

```text
dbgen.exe -b <copied-dists.dss> -s 1
qgen.exe -b <copied-dists.dss> -s 1 -d -l qNN.parameters.tsv <query-id>
```

The runner set `DSS_PATH` to `data/sf1/` and `DSS_QUERY` to the copied
numbered templates. All generation calls exited zero. Wall time for the
generation command was **23.47 s**, of which **23.11 s** was DBGEN.
There are **8,661,245 rows** and **1,109,354,375 raw bytes**. The complete
local manifest at `build/tpch/queries/sf1/artifact-manifest.json` has
SHA-256 `a648ec6c15220f922b778ca27b5466414787e63ad2ae3e78b606efce1a93c969`.

| Table | Rows | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| REGION | 5 | 394 | `f03079aa338c83c784ca11957a1325f262d255ed6fb1e1775a9c2f1645265e9f` |
| NATION | 25 | 2,249 | `44c72856538ea7f4aee55c1b164cf14441e64c40081db53005b530a7358f029b` |
| SUPPLIER | 10,000 | 1,419,184 | `cd27f50384be5300307fe69e5fa239a86a6a1d7db76256fa6ab11a31b0e7151e` |
| CUSTOMER | 150,000 | 24,496,144 | `8b244137e21a823c4cba52a58c02b153cc500f37fc4156adf6c8797c50f8b33a` |
| PART | 200,000 | 24,335,125 | `0bed48da7c1560a0d991ab892aab5d62fec48c9f87be213ed6c89265a428e484` |
| PARTSUPP | 800,000 | 119,784,616 | `53e03bfd62b0340a14dc867bf2a5a0464fa8aeeced038b3c52a08f20570bccd2` |
| ORDERS | 1,500,000 | 173,452,161 | `e369b185c564a8122c4290f49253c043d139aba18ca2279b683d21323887b09f` |
| LINEITEM | 6,001,215 | 765,864,502 | `685fd14b69342ce76881c005be32e09063c88301c21e39b7f6d3981e606e048f` |

Streaming structure and disk-backed key validation passed for all eight
relations and the composite relationship. The passing validator ran in
**63.87 s**, with a sampled scratch peak of **147,529,728 bytes**
and a Windows process peak working set of **62,537,728 bytes**.
Scratch was sampled every 250 ms, so short spikes could be missed.
Generation peak memory was not measured. The first validation pass
rejected Q11 because the log used `0.0001` and the SQL used
`0.0001000000`. Decimal comparison now verifies equality of those
formats while still validating the scale-dependent SQL literal. Validation
was rerun against unchanged inputs and passed. The original profile is
retained as `validation-profile-initial.json` in the ignored SF 1 directory.

All 22 default-parameter queries were adapted offline. Template and raw
hashes, substitution values, reference hashes, column rules and adapted
hashes are recorded in `build/m2/sf1/adaptation.json`. All 22 supplied
answer files parsed and self-compared successfully. No source answer was
modified. The live SF 1 comparison results are recorded below.

### Qualification comparison rules

The comparator parses each supplied pipe-delimited answer file by ordinal
column and excludes its header. It compares header width and result counts,
uses exact dates, integers, and case-sensitive text, and strips only
outer formatting spaces from text. SQL NULL remains distinct from zero
and empty text. Decimal arithmetic avoids early rounding. Clause 2.1.3.5
allows a $100 absolute difference for SUM, and a 1% relative difference
for AVG or ratios after rounding the observed value to two decimals.
Q8, Q14, and Q17 apply both bounds to their mixed expressions. Quantity
sums and count-like sums are exact. Query ordering is checked with the
specified projected keys and direction. Rows can permute within reference
ties, preserving duplicate multiplicity and all value rules.

| Q | Reference rows | Numeric rule by output column (one-based) |
| --- | ---: | --- |
| 1 | 4 | 3 exact quantity, 4–6 SUM, 7–9 AVG, 10 exact count |
| 2 | 100 | All exact |
| 3 | 10 | 2 SUM, remaining exact |
| 4 | 5 | All exact |
| 5 | 5 | 2 SUM |
| 6 | 1 | 1 SUM |
| 7 | 4 | 4 SUM |
| 8 | 2 | 2 mixed |
| 9 | 175 | 3 SUM |
| 10 | 20 | 3 SUM, remaining exact |
| 11 | 1,048 | 2 SUM |
| 12 | 2 | Both count-like sums exact |
| 13 | 42 | Both counts exact |
| 14 | 1 | 1 mixed |
| 15 | 1 | 5 SUM |
| 16 | 18,314 | All exact |
| 17 | 1 | 1 mixed |
| 18 | 57 | All exact, including quantity sum |
| 19 | 1 | 1 SUM |
| 20 | 186 | All exact |
| 21 | 100 | Count exact |
| 22 | 7 | 3 SUM, remaining exact |

### Provisioning blocker, remaining run, and readiness

The dedicated account's initial read-only SF 1 connection returned MySQL
error **1044**. After manual provisioning, the loader authenticated as
`tpch_m2_loader@127.0.0.1` with `tpch_original_sf1` selected. Read-only
preflight confirmed the exact-schema CREATE, INSERT, REFERENCES and SELECT
grants, object-specific Q15 CREATE VIEW and DROP, strict SQL mode, enabled
foreign keys, and a free advisory lock. The workspace and MySQL volume
had **184,063,340,544 free bytes (171.4 GiB)** and Windows reported
**33,215,066,112 available RAM bytes (30.9 GiB)**. The accepted manifest and
input hashes matched. The pilot still matches all eight canonical hashes,
with 86,805 rows and 500 customers without orders.

The initial load preflight required zero existing objects. It found all eight
original base tables, each with **zero committed rows** and the approved
schema and index inventory. The user's most recent loader attempt had
reported a lock conflict before starting its data transaction. The
previous operation's outcome is uncertain beyond the existing table
definitions and zero committed counts. Execution paused at that preflight
until the user explicitly authorized recovery.

The user subsequently authorized explicit recovery using the verified
empty tables. The default loader still refuses schemas with existing
objects. Recovery is a separate CLI mode limited to the SF 1 schema, the
existing loader account, and the accepted manifest SHA-256. It records
the attempt in a timestamped `recovery-load-*.json` and preserves the
original failed `load.json`.

### Recovery metadata and execution

With the advisory lock held, a no-DML rehearsal verified the eight exact
table and index definitions, all accepted keys, zero rows in each table,
least-privilege grants, and explicit lock release. There were no active
conflicting sessions visible to the loader. The current preflight measured
**183,843,680,256 free bytes** on the shared volume and **32,864,518,144
available RAM bytes**. The server-wide redo counter was 2,455,895,552
bytes. It is a baseline counter, not recovery write volume.

During recovery, exact primary-index counts use `FOR SHARE` in the same
InnoDB `REPEATABLE READ` transaction as the load. The initial rehearsal
using `FOR UPDATE` was denied under the existing grants. `FOR SHARE` works
with SELECT and holds locking reads through commit or rollback. The named
lock coordinates project tools. Locking reads and a bounded lock wait
protect the affected tables against conflicting writes. The loader's
process-list visibility is limited, so keep other tools from writing
to the target during recovery.
[MySQL InnoDB locking reads](https://dev.mysql.com/doc/refman/9.7/en/innodb-locking-reads.html)

The loader sees zero triggers, routines, and events, but lacks permissions
to establish that it can see all such objects. Verify these counts through
the existing administrator connection without changing grants:

```sql
SELECT
  (SELECT COUNT(*) FROM information_schema.TRIGGERS
   WHERE TRIGGER_SCHEMA = 'tpch_original_sf1') AS triggers,
  (SELECT COUNT(*) FROM information_schema.ROUTINES
   WHERE ROUTINE_SCHEMA = 'tpch_original_sf1') AS routines,
  (SELECT COUNT(*) FROM information_schema.EVENTS
   WHERE EVENT_SCHEMA = 'tpch_original_sf1') AS events;
```

The user confirmed that the local administrator ran this query in
Workbench and obtained **0 triggers, 0 routines, and 0 events** for
`tpch_original_sf1`. This satisfies the administrator metadata
precondition. This is user-confirmed evidence. The following commands
ran sequentially, with exit status checked after each:

```powershell
& .venv/Scripts/python.exe scripts/tpch_pilot.py load --scale-factor 1 --schema tpch_original_sf1 --reuse-empty-tables --admin-metadata-checked
& .venv/Scripts/python.exe scripts/tpch_pilot.py verify --scale-factor 1 --schema tpch_original_sf1
& .venv/Scripts/python.exe scripts/tpch_qualification.py --schema tpch_original_sf1
```

Record full MySQL counts and canonical hashes, no-order customers,
actual index and storage estimates, loading and verification wall time,
memory and scratch observations, query comparisons, and Q15 cleanup.
The qualifier retains actual rows as ignored JSONL and reports every
query separately. Review any mismatch before changing code or
repeating a run. Full SF 10 feasibility cannot be inferred from SF 1
raw validation alone. DB transaction size and duration, undo/redo,
full-content scratch requirements, database storage, and query work
remain outstanding input to that decision. The SF 10 plan must budget
for coexisting original and variant schemas and cannot assume linear
scaling.

### Committed SF 1 recovery load

The approved recovery command ran with both explicit flags. The
timestamped report `build/m2/sf1/recovery-load-20261205T154605762526Z.json`
recorded exit 0, status `PASS`, and data transaction `committed`.
The timestamp in the file name is UTC. The earlier failed `load.json`
was preserved. Recovery reported eight approved existing tables with
zero rows before loading, zero tables created, zero INSERT warnings,
and explicit advisory lock acquisition and release. Full canonical
content verification passed before commit, including **50,004 customers
without orders**.

| Table | Rows inserted | Insertion time (s) |
| --- | ---: | ---: |
| REGION | 5 | 0.001 |
| PART | 200,000 | 4.647 |
| NATION | 25 | 0.002 |
| SUPPLIER | 10,000 | 0.241 |
| CUSTOMER | 150,000 | 3.693 |
| PARTSUPP | 800,000 | 16.916 |
| ORDERS | 1,500,000 | 44.502 |
| LINEITEM | 6,001,215 | 821.310 |
| **Total** | **8,661,245** | **891.313** |

Full recovery wall time was **1,334.90 s**, including **441.34 s**
of precommit content verification. The 0.5-second profiler sampled
**1,360,099,632 bytes** of peak SQLite scratch including its journal,
a **180,768,542,720-byte** minimum free disk reading, and
**31,853,772,800 bytes** minimum available RAM. Windows reported a
**90,869,760-byte** peak working set for the recovery Python process.
The server-wide redo bytes-written counter increased from 2,455,895,552
to 4,707,469,312, a difference of **2,251,573,760 bytes** across the
load interval. This global counter may include other server work.
MySQL reported two active undo tablespaces during the load. The
privileges available did not expose per-transaction undo bytes.

After commit the clustered table and secondary index allocation estimates
were **1,344,372,736** and **264,159,232 bytes**, respectively, or
**1,608,531,968 bytes** combined. Those are InnoDB metadata estimates, with
the information-schema cache bypassed for the measurement session. They
exclude the separately reported 28,311,552 bytes of free extents and
cannot be treated as actual file sizes. The corresponding pilot estimates
were 16,023,552 and 3,145,728 bytes.

### Independent SF 1 postcommit verification

The separate verifier exited 0 and matched all eight precommit ordered
canonical hashes, all **8,661,245 records**, the accepted key and index
inventory, and **50,004 customers without orders**. The match covers
every stored value under the documented canonicalization. The accepted
foreign keys were enabled and the full match includes the composite
LINEITEM-to-PARTSUPP reference.

| Table | Postcommit ordered canonical SHA-256 (identical precommit) |
| --- | --- |
| REGION | `6bdf964235aa1f647f64b9c8b957e45f38178bb08880560943501ec3e36b3b26` |
| PART | `346c406634e9272a666345679148c75df8dbde119b3354234836f4e34093485d` |
| NATION | `888533fb0e22d227d5f1beb45fb692e1a10b2788335d9760eaaae0c6931d1a41` |
| SUPPLIER | `a8537e7b5b08b1095c59854e94d63c8010a0ae849673d5da184b7cdd6a89c1e4` |
| CUSTOMER | `cf8544dd4bdcd3787faf51cd728441f8dc7652beae0b7acca6a6c9c62eecc9e0` |
| PARTSUPP | `0747cfa840e2b87bb2ddc72d4d90e8a6918b994003a2adb3a0aa02aade7cb090` |
| ORDERS | `ffe2006c0bf0935001ea02a665c4aec227e03c13e6162a4aca4047be16eaf2f1` |
| LINEITEM | `f7adaabceedbddef2c178fc494d878ffb1031682bba10b66eb445b3a35c4b18f` |

The standalone verifier took **304.43 s**, including manifest checks. Its
sampled SQLite peak was **1,335,068,976 bytes**; Windows reported **90,144,768
bytes** of peak working set. Its sampled free-disk and available-RAM
minima were **180,780,843,008** and **31,017,963,520 bytes**, respectively.
The preceding committed load remains the reference for recovery diagnostics.

### SF 10 readiness from measured SF 1 evidence

| Engineering measure | SF 0.01 | SF 1 |
| --- | ---: | ---: |
| Source records | 86,805 | 8,661,245 |
| Raw table bytes | 10,666,429 | 1,109,354,375 |
| InnoDB clustered estimate, bytes | 16,023,552 | 1,344,372,736 |
| InnoDB secondary estimate, bytes | 3,145,728 | 264,159,232 |
| Total estimated table and index bytes | 19,169,280 | 1,608,531,968 |
| Cumulative insert intervals, seconds | 3.3884 | 891.313 |
| Full recovery wall time, seconds | No comparable measurement | 1,334.90 |
| Full verification wall time, seconds | No comparable measurement | 304.43 |
| Cumulative query diagnostic intervals, seconds | 2.7437 | 334.3449 |

LINEITEM accounted for about 92% of the SF 1 insert intervals. The
pilot and qualification use different transactions, checkpoint timings,
and parameter sets. These measurements cannot establish a controlled
scale-factor speedup or formal performance result.

The remaining disk and available memory were adequate for this single
SF 1 schema. Capacity for approximately 86.6 million SF 10 records,
the original and variant schemas, source files, clustered and
secondary storage, undo/redo, temporary files, and scratch has yet to
be proven together. For a rough budgeting scenario, ten times the
observed SF 1 raw bytes is about 11 GB, and ten times its allocated
table and index estimate is about 16 GB per original-like schema.
These are placeholders for a capacity budget, with significant
uncertainty about row widths, constraints, indexes, and variant sizes.
The measured SF 1 validation and load scratch costs must also be
budgeted separately.

Before formal SF 10 work, profile a bounded load trial under a
separate authorization. Evaluate bulk-loading options and a restartable
transaction or staging strategy with exact verification. The current
128 MiB buffer pool and 100 MiB redo capacity merit measurement in that
trial, as does the worst-case disk headroom for concurrent artifacts.
The SF 1 run does not establish that full-load atomicity or the
current batch path is practical at SF 10. No server settings or
research-methodology changes are required to close the qualification
gate.

### SF 1 qualification-answer comparison

The runner executed all **22** default-parameter queries and compared
each complete result with its supplied answer. All comparisons **passed**
with exact reference row counts and **zero SQL warnings**. No query
correction or tolerance change was needed during the live run.
The audited report `build/m2/sf1/qualification.json` contains the
accepted manifest hash, parameters, column and order rules, adapted SQL
and reference hashes, counts, result hashes, and diagnostic durations.
All recorded adapted SQL, reference answer, and retained JSONL result
hashes matched their local files.

| Q | Expected / actual rows | Comparison | Diagnostic seconds |
| --- | ---: | --- | ---: |
| Q1 | 4 / 4 | PASS | 7.982 |
| Q2 | 100 / 100 | PASS | 0.233 |
| Q3 | 10 / 10 | PASS | 46.658 |
| Q4 | 5 / 5 | PASS | 3.891 |
| Q5 | 5 / 5 | PASS | 5.827 |
| Q6 | 1 / 1 | PASS | 1.835 |
| Q7 | 4 / 4 | PASS | 16.043 |
| Q8 | 2 / 2 | PASS | 12.821 |
| Q9 | 175 / 175 | PASS | 75.784 |
| Q10 | 20 / 20 | PASS | 5.234 |
| Q11 | 1,048 / 1,048 | PASS | 4.205 |
| Q12 | 2 / 2 | PASS | 2.701 |
| Q13 | 42 / 42 | PASS | 117.610 |
| Q14 | 1 / 1 | PASS | 3.517 |
| Q15 | 1 / 1 | PASS | 3.883 |
| Q16 | 18,314 / 18,314 | PASS | 2.526 |
| Q17 | 1 / 1 | PASS | 1.088 |
| Q18 | 57 / 57 | PASS | 2.610 |
| Q19 | 1 / 1 | PASS | 1.805 |
| Q20 | 186 / 186 | PASS | 7.779 |
| Q21 | 100 / 100 | PASS | 9.940 |
| Q22 | 7 / 7 | PASS | 0.371 |

The full qualification workflow took **335.18 s**, including
334.34 s of cumulative per-query diagnostics. The Python peak working
set was **55,676,928 bytes**. This run sampled a free-disk minimum of
182,125,600,768 bytes and available-RAM minimum of 32,030,679,040 bytes,
with no SQLite scratch created for comparison. Query timing includes
fetch, canonical output, comparison, and Q15's view lifecycle as
applicable. It is engineering evidence.

After execution, an independent metadata check found exactly the eight
expected base tables, **zero** `m2_q15_revenue` views, and no holder of
the SF 1 advisory lock.

### Gate 2 checklist and Git

- [x] SF 1 generated and validated, with a recorded manifest and resource profile.
- [x] Default Q1–Q22 generated and adapted, answer files parsed, comparator tested offline.
- [x] Pilot hashes, row counts, and reports preserved.
- [x] 32 offline tests, dependency consistency, M0 connectivity, M1 repeat comparison, and vendor integrity passed.
- [x] SF 1 provisioning, authentication, exact grants, and resource floors verified.
- [x] Explicit recovery authorized, implemented, and rehearsed with eight empty tables.
- [x] Administrator confirmed absence of hidden schema objects and all eight SF 1 tables loaded and committed.
- [x] Full SF 1 content, keys, references, and index verification passed.
- [x] All 22 queries executed and compared successfully, with Q15 cleanup verified.
- [x] SF 1 loading and query resource evidence recorded and SF 10 feasibility risks assessed.

Final regressions passed all 32 offline tests, `pip check`, M0
authentication, M1 repeat-artifact validation, and all 126 vendor file
hashes. The direct SF 0.01 check reproduced its eight content hashes
and count of 500 customers without orders. All four original pilot reports
and the failed SF 1 load report retained their hashes. Credentials and
generated evidence remain ignored.

Stage C extends the M1 generation and validation scripts through optional
qualification mode, generalizes the M2 loader, and adds the qualification
comparator and tests. At the start of M2 closure, `feat/m2-original-tpch`
pointed to the accepted M1 commit. Generated data and reports remain ignored.
After Gate 2 acceptance and separate authorization, M3 would analyze
functional and multivalued dependencies and justify candidate normalization
variants against the established reference schema.
