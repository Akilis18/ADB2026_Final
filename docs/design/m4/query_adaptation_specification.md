# SF 0.01 query adaptation specification

The [M3 access matrix](../m3/query_impact_matrix.md) identifies original
relations and candidate rewrite paths. M4 reads the accepted, hash-checked
QGEN SQL and runs it through the existing M2 adapter first. The accepted
QGEN seed is 1729. Original SQL and parameter log SHA-256, substitutions,
adaptation version, schema identity, and emitted SQL hashes are under the
ignored run directory. The M1 manifest supplies the exact parameters.

S0 uses the original position and type of each required JSON scalar.
Quoted `lines` expands one record per original line; order identity
comes from the enclosing order. The original binary text collation
and MySQL DECIMAL and DATE semantics are retained. No line expansion
appears in the header-only queries. S1 reads wide rows for line facts
and uses copied attributes only in a proven matching order-line
inner join. Queries at header grain deduplicate on original order
identity and union disjoint residual headers. Source cardinality,
predicate scope, Boolean filters, and aggregation are preserved.

Common relations, original join keys, supply-pair correlation,
aggregation arithmetic and ordering are inherited from M2. Query-level
rewrites change only access to ORDERS and LINEITEM and the matching
order-key predicate. No hints, indexes, persistent summaries, new
tie-breakers, or unrelated predicate rewrites are introduced.

| Q | Business question, attributes and predicates | Grain, grouping, correlation and result order | S0 | S1 |
| --- | --- | --- | --- | --- |
| 01 | Pricing summary by return flag/status. Ship-date cutoff uses generated day offset. Quantity, extended price, discount and tax drive sums and means. | Group and order by flags; count lines. | Project typed lines. | Direct wide lines. |
| 02 | Minimum-cost suppliers of parts matching size and type suffix in a region. Join PART/PARTSUPP by part, SUPPLIER by supplier, NATION/REGION by geography. | Correlate minimum supply cost to part; retain all qualifying offers before sorting by balance descending, nation, supplier and part. LIMIT 100. | Common joins unchanged. | Same. |
| 03 | Revenue for segment customers' orders before the date with lines shipped afterward. Customer joins via customer key. | Group by order key, date and shipping priority; revenue descending, then date. LIMIT 10. | Header plus local expansion. | Wide row with copied date, priority and customer. |
| 04 | Order priority count in a three-month window with any line committed before receipt. | One count per order. Order by priority. | Scalar count over local array tests positive existence. | Distinct and residual headers, with same-order wide-line EXISTS. |
| 05 | Local supplier revenue in region and order-date year window; supplier and customer must share nation. | Group by nation, revenue descending. | Header plus local expansion. | Wide row supplies customer/date. |
| 06 | Revenue change from discount over one shipping year, discount within one point, quantity below threshold. | One exact sum of price times discount, SQL NULL for empty input. | Typed lines. | Direct wide lines. |
| 07 | Bilateral shipping revenue between two nations in shipping years 1995–96. Supplier/customer nation roles distinct. | Derived shipping volume, sum by supplier nation, customer nation, year; same order. | Header and line from same parent. | Wide row supplies customer. |
| 08 | National market share within region for a part type and order-date range. | Numerator selects supplier nation; denominator retains all eligible volume. Group/order by order year. | Header and typed line. | Wide row supplies order year/customer. |
| 09 | Profit by supplier nation/year for part names containing the color. Match PARTSUPP using both part and supplier. | Sum discounted revenue less supply cost times quantity. Order by nation, year descending. | Header and typed line. | Wide row supplies order year. |
| 10 | Returned-item revenue per customer in a three-month order window. Use return flag and customer nation. | Group by customer attributes; revenue descending. LIMIT 20. | Header and typed line. | Wide row supplies customer/date. |
| 11 | Significant stock by part for suppliers in nation. Cost times available quantity. | Group by part; HAVING against the same-nation total times generated scale factor adjustment. Value descending. | Common joins unchanged. | Same. |
| 12 | Ship-mode priority counts with valid ship/commit/receipt order and receipt-year interval. | Count at line grain, grouping/ordering by mode, using two complementary priority CASE expressions. | Header plus typed line. | Copied order priority. |
| 13 | Customer distribution by number of orders, excluding comments matching generated word sequence. | Comment filter remains in LEFT JOIN ON; count non-null order keys, then count customers per bucket; bucket size and order count descending. | Direct header access. | Unique order headers plus residuals. |
| 14 | Percentage of eligible shipped revenue on promotional parts within one shipping month. | One scalar, same denominator scope and NULL semantics. | Typed lines joined to part. | Direct wide lines. |
| 15 | Top supplier(s) by discounted revenue within three shipping months. | Aggregate per supplier in the original-style transient view; retain all maximum ties, order by supplier key. | Typed lines feed view. | Wide lines feed view. |
| 16 | Supplier counts per eligible part brand/type/size, excluding complaint suppliers. | Preserve DISTINCT supplier count and NOT IN scope; count descending, then brand/type/size. | Common joins unchanged. | Same. |
| 17 | Revenue from small quantities for a brand and container. | Correlated same-part mean quantity from all its lines; use original fraction and yearly divisor. No order. | Typed line CTE reused in both scopes. | Direct wide lines in both scopes. |
| 18 | Large orders over the generated total-quantity threshold, including customer and order attributes. | Threshold aggregates all lines per order, outer aggregation at same order grain. Sort total price descending/date. LIMIT 100. | Header and local expansion plus line CTE for threshold. | Wide rows supply order/customer, separate threshold scope. |
| 19 | Discounted revenue from three brand/container/size/quantity branches, for air shipments delivered in person. | Preserve OR semantics, yielding at most one contribution per eligible line. Scalar sum. | Typed lines joined to part. | Direct wide lines joined to part. |
| 20 | Named suppliers in a nation with sufficient stock of parts matching a name prefix. | Compare availability with half of same-part/supplier shipments in one year; absent SUM remains NULL; order by supplier name. | Typed lines in correlated quantity calculation. | Direct wide lines in that calculation. |
| 21 | Suppliers who kept finalized multi-supplier orders waiting. Match supplier nation and late receipt. | Same order must have another supplier and no other late supplier. Count qualifying line occurrences, order by count descending/name. LIMIT 100. | Outer typed line and two same-parent correlated expansions. | Outer wide line uses status, correlated aliases match order key. |
| 22 | Potential customers in selected phone prefixes, with above-average positive balance and no orders. | Prefix-scoped positive average; anti-existence sees every header. Group/order by prefix. | Direct headers. | Unique headers including residuals. |

For Q4, the initial S0 correlated EXISTS produced counts 97, 111, 121,
136 and 130 versus S2's 91, 101, 114, 125 and 122. Positive scalar count
over the current order's array avoids the observed EXISTS behavior;
it leaves the original existence predicate and one-row-per-order
semantics intact. The full pilot and independent read-only fixtures
confirmed the corrected counts and excluded empty arrays.

The reconstruction controls retain the original S2 query structure
with run-local CTE projections in the variants. They are diagnostic
checks separate from the primary schema-native workload. The Q15
SELECT-only reconstruction control does not satisfy the live view
lifecycle criterion.

## Observed SF 0.01 parameters and complete output signatures

D = exact decimal, I = integer, T = text, DATE = date. A scalar decimal
can be NULL on an empty aggregate input. Parentheses denote column order.

| Query | QGEN substitutions in log order | S2 result columns and type families |
| --- | --- | --- |
| Q01 | 86 | l_returnflag T, l_linestatus T, sum_qty D, sum_base_price D, sum_disc_price D, sum_charge D, avg_qty D, avg_price D, avg_disc D, count_order I |
| Q02 | 23, TIN, AFRICA | s_acctbal D, s_name T, n_name T, p_partkey I, p_mfgr T, s_address T, s_phone T, s_comment T |
| Q03 | AUTOMOBILE, 1995-03-05 | l_orderkey I, revenue D, o_orderdate DATE, o_shippriority I |
| Q04 | 1993-09-01 | o_orderpriority T, order_count I |
| Q05 | ASIA, 1994-01-01 | n_name T, revenue D |
| Q06 | 1994-01-01, 0.08, 25 | revenue D |
| Q07 | CHINA, JAPAN | supp_nation T, cust_nation T, l_year I, revenue D |
| Q08 | JAPAN, ASIA, STANDARD PLATED BRASS | o_year I, mkt_share D |
| Q09 | blanched | nation T, o_year I, sum_profit D |
| Q10 | 1993-03-01 | c_custkey I, c_name T, revenue D, c_acctbal D, n_name T, c_address T, c_phone T, c_comment T |
| Q11 | ARGENTINA, 0.0100000000 | ps_partkey I, value D |
| Q12 | FOB, TRUCK, 1997-01-01 | l_shipmode T, high_line_count D, low_line_count D |
| Q13 | express, requests | c_count I, custdist I |
| Q14 | 1995-03-01 | promo_revenue D |
| Q15 | 1997-02-01 | s_suppkey I, s_name T, s_address T, s_phone T, total_revenue D |
| Q16 | Brand#32, PROMO PLATED, 29, 42, 23, 20, 38, 7, 9, 8 | p_brand T, p_type T, p_size I, supplier_cnt I |
| Q17 | Brand#25, MED CAN | avg_yearly D |
| Q18 | 315 | c_name T, c_custkey I, o_orderkey I, o_orderdate DATE, o_totalprice D, sum(l_quantity) D |
| Q19 | Brand#35, Brand#32, Brand#41, 1, 10, 26 | revenue D |
| Q20 | seashell, 1995-01-01, INDIA | s_name T, s_address T |
| Q21 | IRAN | s_name T, numwait I |
| Q22 | 18, 28, 12, 14, 13, 27, 20 | cntrycode T, numcust I, totacctbal D |
