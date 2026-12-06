# SF 1 query complexity matrix

The structural counts use the accepted SF 1 default-parameter SQL. Each cell lists base references, distinct bases, relational joins, selections, JSON expansions, typed JSON fields, DISTINCT, set operations, aggregates, correlated subqueries, derived relations, in that order. Zero indicates no explicit site in the statement. Q15 includes the view definition and consumer SQL.

| Query | S0 | S1 | S2 |
| --- | --- | --- | --- |
| Q01 | 1 / 1 / 0 / 1 / 1 / 7 / 0 / 0 / 8 / 0 / 2 | 1 / 1 / 0 / 1 / 0 / 0 / 0 / 0 / 8 / 0 / 0 | 1 / 1 / 0 / 1 / 0 / 0 / 0 / 0 / 8 / 0 / 0 |
| Q02 | 9 / 5 / 7 / 2 / 0 / 0 / 0 / 0 / 1 / 1 / 0 | 9 / 5 / 7 / 2 / 0 / 0 / 0 / 0 / 1 / 1 / 0 | 9 / 5 / 7 / 2 / 0 / 0 / 0 / 0 / 1 / 1 / 0 |
| Q03 | 2 / 2 / 1 / 1 / 1 / 3 / 0 / 0 / 1 / 0 / 0 | 2 / 2 / 1 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 | 3 / 3 / 2 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 |
| Q04 | 1 / 1 / 0 / 2 / 1 / 2 / 0 / 0 / 2 / 1 / 1 | 3 / 2 / 0 / 2 / 0 / 0 / 1 / 1 / 1 / 1 / 2 | 2 / 2 / 0 / 2 / 0 / 0 / 0 / 0 / 1 / 1 / 0 |
| Q05 | 5 / 5 / 4 / 1 / 1 / 3 / 0 / 0 / 1 / 0 / 0 | 5 / 5 / 4 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 | 6 / 6 / 5 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 |
| Q06 | 1 / 1 / 0 / 1 / 1 / 4 / 0 / 0 / 1 / 0 / 2 | 1 / 1 / 0 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 | 1 / 1 / 0 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 |
| Q07 | 5 / 4 / 4 / 1 / 1 / 4 / 0 / 0 / 1 / 0 / 1 | 5 / 4 / 4 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 1 | 6 / 5 / 5 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 1 |
| Q08 | 7 / 6 / 6 / 1 / 1 / 4 / 0 / 0 / 2 / 0 / 1 | 7 / 6 / 6 / 1 / 0 / 0 / 0 / 0 / 2 / 0 / 1 | 8 / 7 / 7 / 1 / 0 / 0 / 0 / 0 / 2 / 0 / 1 |
| Q09 | 5 / 5 / 4 / 1 / 1 / 5 / 0 / 0 / 1 / 0 / 1 | 5 / 5 / 4 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 1 | 6 / 6 / 5 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 1 |
| Q10 | 3 / 3 / 2 / 1 / 1 / 3 / 0 / 0 / 1 / 0 / 0 | 3 / 3 / 2 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 | 4 / 4 / 3 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 |
| Q11 | 6 / 3 / 4 / 3 / 0 / 0 / 0 / 0 / 3 / 0 / 0 | 6 / 3 / 4 / 3 / 0 / 0 / 0 / 0 / 3 / 0 / 0 | 6 / 3 / 4 / 3 / 0 / 0 / 0 / 0 / 3 / 0 / 0 |
| Q12 | 1 / 1 / 0 / 1 / 1 / 4 / 0 / 0 / 2 / 0 / 0 | 1 / 1 / 0 / 1 / 0 / 0 / 0 / 0 / 2 / 0 / 0 | 2 / 2 / 1 / 1 / 0 / 0 / 0 / 0 / 2 / 0 / 0 |
| Q13 | 2 / 2 / 1 / 0 / 0 / 0 / 0 / 0 / 2 / 0 / 1 | 3 / 3 / 1 / 0 / 0 / 0 / 1 / 1 / 2 / 0 / 3 | 2 / 2 / 1 / 0 / 0 / 0 / 0 / 0 / 2 / 0 / 1 |
| Q14 | 2 / 2 / 1 / 1 / 1 / 4 / 0 / 0 / 2 / 0 / 2 | 2 / 2 / 1 / 1 / 0 / 0 / 0 / 0 / 2 / 0 / 0 | 2 / 2 / 1 / 1 / 0 / 0 / 0 / 0 / 2 / 0 / 0 |
| Q15 | 2 / 2 / 1 / 2 / 1 / 4 / 0 / 0 / 2 / 0 / 2 | 2 / 2 / 1 / 2 / 0 / 0 / 0 / 0 / 2 / 0 / 0 | 2 / 2 / 1 / 2 / 0 / 0 / 0 / 0 / 2 / 0 / 0 |
| Q16 | 3 / 3 / 1 / 2 / 0 / 0 / 1 / 0 / 1 / 0 / 0 | 3 / 3 / 1 / 2 / 0 / 0 / 1 / 0 / 1 / 0 / 0 | 3 / 3 / 1 / 2 / 0 / 0 / 1 / 0 / 1 / 0 / 0 |
| Q17 | 2 / 2 / 1 / 2 / 1 / 3 / 0 / 0 / 2 / 1 / 2 | 3 / 2 / 1 / 2 / 0 / 0 / 0 / 0 / 2 / 1 / 0 | 3 / 2 / 1 / 2 / 0 / 0 / 0 / 0 / 2 / 1 / 0 |
| Q18 | 3 / 2 / 1 / 2 / 2 / 2 / 0 / 0 / 2 / 0 / 2 | 3 / 2 / 1 / 2 / 0 / 0 / 0 / 0 / 2 / 0 / 0 | 4 / 3 / 2 / 2 / 0 / 0 / 0 / 0 / 2 / 0 / 0 |
| Q19 | 2 / 2 / 1 / 1 / 1 / 6 / 0 / 0 / 1 / 0 / 2 | 2 / 2 / 1 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 | 2 / 2 / 1 / 1 / 0 / 0 / 0 / 0 / 1 / 0 / 0 |
| Q20 | 5 / 5 / 1 / 4 / 1 / 4 / 0 / 0 / 1 / 1 / 2 | 5 / 5 / 1 / 4 / 0 / 0 / 0 / 0 / 1 / 1 / 0 | 5 / 5 / 1 / 4 / 0 / 0 / 0 / 0 / 1 / 1 / 0 |
| Q21 | 3 / 3 / 2 / 3 / 3 / 9 / 0 / 0 / 1 / 2 / 2 | 5 / 3 / 2 / 3 / 0 / 0 / 0 / 0 / 1 / 2 / 0 | 6 / 4 / 3 / 3 / 0 / 0 / 0 / 0 / 1 / 2 / 0 |
| Q22 | 3 / 2 / 0 / 3 / 0 / 0 / 0 / 0 / 3 / 1 / 2 | 4 / 3 / 0 / 3 / 0 / 0 / 1 / 1 / 3 / 1 / 4 | 3 / 2 / 0 / 3 / 0 / 0 / 0 / 0 / 3 / 1 / 2 |

| Metric | S0 total / mean | S1 total / mean | S2 total / mean |
| --- | ---: | ---: | ---: |
| base references | 73 / 3.32 | 80 / 3.64 | 86 / 3.91 |
| distinct bases | 62 / 2.82 | 65 / 2.95 | 72 / 3.27 |
| relational joins | 42 / 1.91 | 42 / 1.91 | 51 / 2.32 |
| selections | 36 / 1.64 | 36 / 1.64 | 36 / 1.64 |
| JSON expansions | 20 / 0.91 | 0 / 0.00 | 0 / 0.00 |
| typed JSON fields | 71 / 3.23 | 0 / 0.00 | 0 / 0.00 |
| DISTINCT | 1 / 0.05 | 4 / 0.18 | 1 / 0.05 |
| set operations | 0 / 0.00 | 3 / 0.14 | 0 / 0.00 |
| aggregates | 41 / 1.86 | 40 / 1.82 | 40 / 1.82 |
| correlated subqueries | 7 / 0.32 | 7 / 0.32 | 7 / 0.32 |
| derived relations | 25 / 1.14 | 12 / 0.55 | 6 / 0.27 |

S0 has fewer explicit relational joins than S2 in Q03, Q05, Q07, Q08, Q09, Q10, Q12, Q18, Q21.

S1 has fewer explicit relational joins than S2 in Q03, Q05, Q07, Q08, Q09, Q10, Q12, Q18, Q21.

Q02, Q11 and Q16 use the same SQL and unchanged common relations on all
schemas. S1 Q04, Q13 and Q22 recover unique order headers with DISTINCT
and UNION ALL over residuals. S0 Q04 uses a scalar count as an
order-local existence test. S0 Q21 keeps both correlated JSON scopes
on the current parent order. S0 Q17 and Q20 retain dependent subqueries
over the typed line representation. See the adaptation specification
for the per-query rationale.

## Dependent JSON expansions

The SF 1 default non-executing plans for S0 Q17 and Q20 show a
dependent subquery reading NESTED_ORDERS and then the JSON table
function. Each inner order scan is estimated at 1,380,790 rows,
before JSON expansion. Those estimates describe plan nodes. They
provide no measured scan count. Q17 and Q20 each reached the
900-second limit in the default qualification run and returned
MySQL error 3024.

A separately captured EXPLAIN-only sensitivity check used
session-scoped derived_merge=off on the same SQL. Both candidate
plans materialized the existing line CTE and showed automatic
lookup indexes. These plans illustrate an option for a separately
approved qualification retry. They represent neither actual query
execution nor the default physical plan.

## Default MySQL plan evidence

All 66 default optimizer plans were captured using EXPLAIN FORMAT=JSON.
Q17 and Q20 S0 use the standalone read-only EXPLAIN captured under the
same default optimizer, because their executions timed out. The Q15
resume captured all three plans after exact-object SHOW VIEW provisioning.
The matrix below gives observed plan features as join edges,
JSON table functions, filesort sites, temporary sites, materialization,
grouping sites and dependent subqueries. Join edges are counted from
reported nested-loop lists, which can contain optimizer join-buffer
strategies; raw plans retain access methods, keys and estimates.

| Query | S0 | S1 | S2 |
| --- | --- | --- | --- |
| Q01 | 1 / 1 / 1 / 2 / 0 / 1 / 0 | 0 / 0 / 1 / 1 / 0 / 1 / 0 | 0 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q02 | 7 / 0 / 1 / 1 / 0 / 0 / 1 | 7 / 0 / 1 / 1 / 0 / 0 / 1 | 7 / 0 / 1 / 1 / 0 / 0 / 1 |
| Q03 | 2 / 1 / 1 / 2 / 0 / 1 / 0 | 1 / 0 / 1 / 1 / 0 / 1 / 0 | 2 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q04 | 0 / 1 / 1 / 2 / 0 / 1 / 1 | 1 / 0 / 1 / 3 / 1 / 1 / 0 | 1 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q05 | 5 / 1 / 1 / 2 / 0 / 1 / 0 | 4 / 0 / 1 / 1 / 0 / 1 / 0 | 5 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q06 | 1 / 1 / 0 / 1 / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| Q07 | 5 / 1 / 1 / 2 / 0 / 1 / 0 | 4 / 0 / 1 / 1 / 0 / 1 / 0 | 5 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q08 | 7 / 1 / 1 / 2 / 0 / 1 / 0 | 6 / 0 / 1 / 1 / 0 / 1 / 0 | 7 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q09 | 5 / 1 / 1 / 2 / 0 / 1 / 0 | 4 / 0 / 1 / 1 / 0 / 1 / 0 | 5 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q10 | 3 / 1 / 1 / 2 / 0 / 1 / 0 | 2 / 0 / 1 / 1 / 0 / 1 / 0 | 3 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q11 | 4 / 0 / 1 / 1 / 0 / 1 / 0 | 4 / 0 / 1 / 1 / 0 / 1 / 0 | 4 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q12 | 1 / 1 / 1 / 2 / 0 / 1 / 0 | 0 / 0 / 1 / 1 / 0 / 1 / 0 | 1 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q13 | 1 / 0 / 1 / 2 / 1 / 2 / 0 | 1 / 0 / 1 / 4 / 2 / 2 / 0 | 1 / 0 / 1 / 2 / 1 / 2 / 0 |
| Q14 | 2 / 1 / 0 / 1 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 / 0 / 0 |
| Q15 | 3 / 2 / 1 / 7 / 2 / 2 / 0 | 1 / 0 / 1 / 5 / 2 / 2 / 0 | 1 / 0 / 1 / 5 / 2 / 2 / 0 |
| Q16 | 2 / 0 / 2 / 2 / 1 / 1 / 0 | 2 / 0 / 2 / 2 / 1 / 1 / 0 | 2 / 0 / 2 / 2 / 1 / 1 / 0 |
| Q17 | 3 / 2 / 0 / 2 / 0 / 0 / 1 | 1 / 0 / 0 / 0 / 0 / 0 / 1 | 1 / 0 / 0 / 0 / 0 / 0 / 1 |
| Q18 | 3 / 2 / 1 / 4 / 1 / 2 / 1 | 1 / 0 / 1 / 2 / 1 / 2 / 1 | 2 / 0 / 1 / 2 / 1 / 2 / 1 |
| Q19 | 2 / 1 / 0 / 1 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 / 0 / 0 |
| Q20 | 4 / 1 / 1 / 3 / 1 / 0 / 1 | 3 / 0 / 1 / 2 / 1 / 0 / 1 | 3 / 0 / 1 / 2 / 1 / 0 / 1 |
| Q21 | 5 / 3 / 1 / 4 / 0 / 1 / 0 | 4 / 0 / 1 / 1 / 0 / 1 / 0 | 5 / 0 / 1 / 1 / 0 / 1 / 0 |
| Q22 | 1 / 0 / 1 / 1 / 0 / 1 / 0 | 1 / 0 / 1 / 4 / 2 / 1 / 0 | 1 / 0 / 1 / 1 / 0 / 1 / 0 |

Q03 S1 uses one indexed wide-line lookup after the customer scan;
S2 uses separate indexed order and line lookups. Q04 S0 expands only
the current order in its dependent subquery. Q13 and Q22 S1 expose
header materialization, UNION and duplicate removal in their plans.
Q21 S0 has three JSON nodes. The S1 and S2 plans instead show
original-key-based matching of related line aliases and a join buffer.
These choices explain physical differences without treating optimizer
row estimates as execution counts.

Q15 uses the same INVOKER view lifecycle for all three schemas. The
default S0 plan shows two JSON table-function sites and seven temporary
sites. The default S1 and S2 plans each show five temporary sites and
no JSON table functions. All three show two materialization and
grouping sites. The complete plan summaries are retained at
`build/m4/20261206T112855283221Z/gate4c-default-plan-summaries.json`.
The separate approved S0 Q17 and Q20 qualification retries passed
under session-only derived_merge=off. Their plans remain outside the
default matrix.
