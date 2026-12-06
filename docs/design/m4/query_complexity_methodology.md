# Preliminary query complexity methodology

The Stage B measurement protocol draws on Taipalus and controls the
index policy, query semantics, and performance boundaries. This
initial inventory applies explicit SQL structure counts to MySQL.

Count each base relation occurrence, including repeated aliases and
references inside subqueries or view definitions, and record the distinct
set. Count explicit JOIN and comma-separated FROM joins. A JSON_TABLE
join is marked separately because it expands one document into members;
subtract lateral cross-join expansions from the total when describing
ordinary structural joins. For JSON_TABLE in a subquery FROM, there is
an expansion but no explicit join. Count typed JSON paths as declared
extraction sites, independent of row counts or optimizer evaluation.

Count each WHERE and HAVING as a selection clause, and DISTINCT
modifiers, UNION/UNION ALL operators and aggregate function sites as
separate textual measures. Correlated-subquery counts are reviewed
query-level counts and include same-order JSON references. Count
query-block CTE definitions and derived-table sources; Q15 retains one
separately reported view definition. These counts describe SQL structure.
Logical algebra may represent one clause with multiple operators.

Store `EXPLAIN FORMAT=JSON` plans alongside results where supported.
Plan operator counts, join strategies, JSON expansion and optimizer
materialization are distinct from the textual inventory. EXPLAIN
diagnostic notes are recorded separately from execution warnings.
Query durations measure one execute-and-fetch and exclude EXPLAIN
and ordered LIMIT candidate checks. No EXPLAIN ANALYZE or repeated
performance measurement is part of this stage. Revisit the structural
and physical analysis after SF 1 qualification.

## Stage C metric layers

Taipalus §3.5 counts selections, tables and joins using query trees
informed by PostgreSQL EXPLAIN ANALYZE. Here the analogous structural
layer applies fixed SQL syntax conventions across representations.
The physical layer uses MySQL optimizer plans with no execution.
[Taipalus 2025, §3.5](https://arxiv.org/html/2501.07449v1#S3.SS5)

1. Count relation references and distinct base names, WHERE and HAVING
   sites, and explicit and comma-separated relational joins. A join in
   a derived block or view definition is counted at its definition.
2. Report JSON_TABLE invocation and declared typed fields separately.
   The explicit JOIN edge into JSON_TABLE is excluded from relational
   joins. A correlated expansion in a subquery FROM has no explicit
   join edge. Keep DISTINCT, UNION, aggregates, correlations and derived
   structures as independent counts, without summing a weighted score.
3. Read MySQL EXPLAIN FORMAT=JSON for table access, chosen keys,
   optimizer join shapes, JSON table functions, sorting, temporary
   tables, grouping, materialization, and dependent subqueries.
   Rows per scan and per join are optimizer estimates. Mark unavailable
   plans and preserve EXPLAIN notes separately from query warnings.

The [SF 1 matrix](sf1_query_complexity.md) applies the first two
layers to all 66 emitted statements and summarizes totals and means.

## Initial 22-by-3 matrix

Each cell lists base references / distinct base tables / structural
joins including JSON / selection clauses / JSON expansions and typed
paths / DISTINCT sites / set operations / aggregate sites / correlated
subqueries / derived relations. See the run report for named base
relations and the Q15 view-definition count.

| Query | S0 | S1 | S2 |
| --- | --- | --- | --- |
| Q01 | 1 / 1 / 1 / 1 / 1:7 / 0 / 0 / 8 / 0 / 2 | 1 / 1 / 0 / 1 / 0:0 / 0 / 0 / 8 / 0 / 0 | 1 / 1 / 0 / 1 / 0:0 / 0 / 0 / 8 / 0 / 0 |
| Q02 | 9 / 5 / 7 / 2 / 0:0 / 0 / 0 / 1 / 1 / 0 | 9 / 5 / 7 / 2 / 0:0 / 0 / 0 / 1 / 1 / 0 | 9 / 5 / 7 / 2 / 0:0 / 0 / 0 / 1 / 1 / 0 |
| Q03 | 2 / 2 / 2 / 1 / 1:3 / 0 / 0 / 1 / 0 / 0 | 2 / 2 / 1 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 | 3 / 3 / 2 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 |
| Q04 | 1 / 1 / 0 / 2 / 1:2 / 0 / 0 / 2 / 1 / 1 | 3 / 2 / 0 / 2 / 0:0 / 1 / 1 / 1 / 1 / 2 | 2 / 2 / 0 / 2 / 0:0 / 0 / 0 / 1 / 1 / 0 |
| Q05 | 5 / 5 / 5 / 1 / 1:3 / 0 / 0 / 1 / 0 / 0 | 5 / 5 / 4 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 | 6 / 6 / 5 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 |
| Q06 | 1 / 1 / 1 / 1 / 1:4 / 0 / 0 / 1 / 0 / 2 | 1 / 1 / 0 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 | 1 / 1 / 0 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 |
| Q07 | 5 / 4 / 5 / 1 / 1:4 / 0 / 0 / 1 / 0 / 1 | 5 / 4 / 4 / 1 / 0:0 / 0 / 0 / 1 / 0 / 1 | 6 / 5 / 5 / 1 / 0:0 / 0 / 0 / 1 / 0 / 1 |
| Q08 | 7 / 6 / 7 / 1 / 1:4 / 0 / 0 / 2 / 0 / 1 | 7 / 6 / 6 / 1 / 0:0 / 0 / 0 / 2 / 0 / 1 | 8 / 7 / 7 / 1 / 0:0 / 0 / 0 / 2 / 0 / 1 |
| Q09 | 5 / 5 / 5 / 1 / 1:5 / 0 / 0 / 1 / 0 / 1 | 5 / 5 / 4 / 1 / 0:0 / 0 / 0 / 1 / 0 / 1 | 6 / 6 / 5 / 1 / 0:0 / 0 / 0 / 1 / 0 / 1 |
| Q10 | 3 / 3 / 3 / 1 / 1:3 / 0 / 0 / 1 / 0 / 0 | 3 / 3 / 2 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 | 4 / 4 / 3 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 |
| Q11 | 6 / 3 / 4 / 3 / 0:0 / 0 / 0 / 3 / 0 / 0 | 6 / 3 / 4 / 3 / 0:0 / 0 / 0 / 3 / 0 / 0 | 6 / 3 / 4 / 3 / 0:0 / 0 / 0 / 3 / 0 / 0 |
| Q12 | 1 / 1 / 1 / 1 / 1:4 / 0 / 0 / 2 / 0 / 0 | 1 / 1 / 0 / 1 / 0:0 / 0 / 0 / 2 / 0 / 0 | 2 / 2 / 1 / 1 / 0:0 / 0 / 0 / 2 / 0 / 0 |
| Q13 | 2 / 2 / 1 / 0 / 0:0 / 0 / 0 / 2 / 0 / 1 | 3 / 3 / 1 / 0 / 0:0 / 1 / 1 / 2 / 0 / 3 | 2 / 2 / 1 / 0 / 0:0 / 0 / 0 / 2 / 0 / 1 |
| Q14 | 2 / 2 / 2 / 1 / 1:4 / 0 / 0 / 2 / 0 / 2 | 2 / 2 / 1 / 1 / 0:0 / 0 / 0 / 2 / 0 / 0 | 2 / 2 / 1 / 1 / 0:0 / 0 / 0 / 2 / 0 / 0 |
| Q15 | 2 / 2 / 2 / 2 / 1:4 / 0 / 0 / 2 / 0 / 2 | 2 / 2 / 1 / 2 / 0:0 / 0 / 0 / 2 / 0 / 0 | 2 / 2 / 1 / 2 / 0:0 / 0 / 0 / 2 / 0 / 0 |
| Q16 | 3 / 3 / 1 / 2 / 0:0 / 1 / 0 / 1 / 0 / 0 | 3 / 3 / 1 / 2 / 0:0 / 1 / 0 / 1 / 0 / 0 | 3 / 3 / 1 / 2 / 0:0 / 1 / 0 / 1 / 0 / 0 |
| Q17 | 2 / 2 / 2 / 2 / 1:3 / 0 / 0 / 2 / 1 / 2 | 3 / 2 / 1 / 2 / 0:0 / 0 / 0 / 2 / 1 / 0 | 3 / 2 / 1 / 2 / 0:0 / 0 / 0 / 2 / 1 / 0 |
| Q18 | 3 / 2 / 3 / 2 / 2:2 / 0 / 0 / 2 / 0 / 2 | 3 / 2 / 1 / 2 / 0:0 / 0 / 0 / 2 / 0 / 0 | 4 / 3 / 2 / 2 / 0:0 / 0 / 0 / 2 / 0 / 0 |
| Q19 | 2 / 2 / 2 / 1 / 1:6 / 0 / 0 / 1 / 0 / 2 | 2 / 2 / 1 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 | 2 / 2 / 1 / 1 / 0:0 / 0 / 0 / 1 / 0 / 0 |
| Q20 | 5 / 5 / 2 / 4 / 1:4 / 0 / 0 / 1 / 1 / 2 | 5 / 5 / 1 / 4 / 0:0 / 0 / 0 / 1 / 1 / 0 | 5 / 5 / 1 / 4 / 0:0 / 0 / 0 / 1 / 1 / 0 |
| Q21 | 3 / 3 / 3 / 3 / 3:9 / 0 / 0 / 1 / 2 / 2 | 5 / 3 / 2 / 3 / 0:0 / 0 / 0 / 1 / 2 / 0 | 6 / 4 / 3 / 3 / 0:0 / 0 / 0 / 1 / 2 / 0 |
| Q22 | 3 / 2 / 0 / 3 / 0:0 / 0 / 0 / 3 / 1 / 2 | 4 / 3 / 0 / 3 / 0:0 / 1 / 1 / 3 / 1 / 4 | 3 / 2 / 0 / 3 / 0:0 / 0 / 0 / 3 / 1 / 2 |
