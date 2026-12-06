# Stage B query impact and M4 adaptation contract

The table lists the accepted M2 S2 base relations and variant access
paths. Common tables pass through in every row. O=ORDERS, L=LINEITEM,
C=CUSTOMER, S=SUPPLIER, N=NATION, Rg=REGION, P=PART, PS=PARTSUPP.
J is S0 NESTED_ORDERS, J.L is typed one-row-per-member expansion, W is
S1 WIDE_LINEITEM and H1 is its reconstructed one-row-per-order header
union with RESIDUAL_ORDERS. J and J.L can share an order-qualified
expansion when the original query joins O by its order key.
Each occurrence of L, including correlated uses, must recover the
same full line relation. “Keep” means use the same original tables
and relationships. Q15's transient revenue view remains a separate
lifecycle operation.

| Query | S2 originals | S0 access | S1 access | Grain, semantic guard, and ordering / LIMIT |
| --- | --- | --- | --- | --- |
| Q1 | L | J.L | W→L | One member per line. Exact amounts and dates for aggregates. ORDER return flag, line status. |
| Q2 | N P PS Rg S | Keep | Keep | Correlated minimum cost and all tied offers before ordered limit. Keep part–supplier pairing. ORDER account balance DESC, nation, supplier, part key. LIMIT 100. |
| Q3 | C O L | J + J.L | W with copied H, plus C | Can remove matching header join in both variants. Apply line and order predicates in their original scopes. Group by order. ORDER revenue DESC, order date. LIMIT 10. |
| Q4 | O L | J with correlated EXISTS on J.L | H1 with EXISTS on W | One header per qualifying order. Never count one row per late line. ORDER order priority. |
| Q5 | C O L N Rg S | J + J.L | W with H | Can remove the matched header join. Preserve supplier/customer nation equality and original regional filters. ORDER revenue DESC. |
| Q6 | L | J.L | W→L | Scalar revenue. Decode exact decimal and date predicates before aggregation. No ORDER/LIMIT. |
| Q7 | C L N O S | J + J.L | W with H | Preserve both nation aliases, reciprocal country combinations, sale year and supplier identity. A matched O join can be folded. ORDER supplier nation, customer nation, line year. |
| Q8 | C L N O P Rg S | J + J.L | W with H | Only matched headers needed. Preserve type and nation roles and all selected volume in denominator. ORDER order year. |
| Q9 | L N O P PS S | J + J.L | W with H | Use order date with each line. PS joins on both part and supplier. Preserve signed profit and grouping. ORDER nation, order year DESC. |
| Q10 | C L N O | J + J.L | W with H | Use line return status and matched order date/customer; count revenue once per return line. ORDER revenue DESC. LIMIT 20. |
| Q11 | N PS S | Keep | Keep | Inventory calculation on offer pairs. Preserve threshold subquery and avoid joining through sales. ORDER value DESC. |
| Q12 | L O | J + J.L | W with H | Fold matched order join, keep line date/mode predicates and priority from same order. ORDER ship mode. |
| Q13 | C O | J headers only | H1 | Header count per customer, including orders without lines. Preserve LEFT JOIN and comment predicate in ON. ORDER distribution DESC, order count DESC. |
| Q14 | L P | J.L | W→L | Preserve promotional numerator and unfiltered eligible denominator. No ORDER/LIMIT. |
| Q15 | L S | J.L inside revenue definition | W→L inside revenue definition | Group by supplier, retain all max-revenue ties, order by supplier key. Preserve isolated view creation and cleanup on success and failure. No LIMIT. |
| Q16 | P PS S | Keep | Keep | Distinct supplier counts and complaint exclusion operate on offer pairs. ORDER supplier count DESC, brand, type, size. |
| Q17 | L P | J.L for both occurrences | W→L for both | Correlated AVG at matching part and qualifying line revenue. Avoid extra grouping and early filtering in denominator. No ORDER/LIMIT. |
| Q18 | C L O | J + J.L, J.L also in threshold subquery | W with H, W→L in threshold subquery | Preserve grouping per order and order quantity threshold on all lines. Aggregate totals at original grain. ORDER total price DESC, order date. LIMIT 100. |
| Q19 | L P | J.L | W→L | Match Boolean branch predicates without multiplying lines that satisfy more than one branch. No ORDER/LIMIT. |
| Q20 | L N P PS S | J.L in correlated sales subquery | W→L in correlated sales subquery | Preserve exact pair and date correlation. Do not substitute summed sales for inventory when there are no matches. ORDER supplier name. |
| Q21 | L N O S | J + J.L for outer line, J.L for both correlated line references | W with H for outer line, W→L for correlated references | Preserve O status, same-order supplier inequality and late-line EXISTS/NOT EXISTS semantics. ORDER numwait DESC, supplier name. LIMIT 100. |
| Q22 | C O | J headers only | H1 | Customer anti-existence uses all order headers. Preserve positive-balance average scope and phone prefix. ORDER country code. |

The proposed access paths that fold an order join are optional M4
rewrites with proof obligations, not approved timing optimizations.
They apply to inner matches with verified one-header-per-line semantics.
First verify the reconstruction-based version of every query. Then
verify any equivalent folded version against the same parameters and
results. Q13 and Q22 need the full order-header relation without expanding
or multiplying lines. Q4 needs EXISTS at order grain. Ensure Q15 drops
only its own created view and record warnings and residual objects.

The [M4 implementation specification](../m4/query_adaptation_specification.md)
records the verified access paths. S0 Q4 implements the existence test
as a positive scalar count over the current array to preserve order-local
evaluation in MySQL. S0 Q21 scopes both correlated expansions to the
current order's document.

Expected equivalence is the same typed relational result under accepted
column mappings, parameters, NULL rules, row multiplicity, ordering
and LIMIT. Preserve unrounded arithmetic and the established per-query
numeric comparison rules. For ordered ties, use M2's within-tie
multiset comparison. If a LIMIT boundary can cut a tied group, compare
the allowed tie membership and preserve the original ordering keys.
Do not add DISTINCT to a whole workload to mask duplication. Report
which JSON paths or conversions are used, whether headers were grouped,
and where reconstruction joins are introduced or folded. The accepted
M2 SF 1 reference SQL and result hashes provide the comparison evidence.
Variant query correctness remains untested until M4.
