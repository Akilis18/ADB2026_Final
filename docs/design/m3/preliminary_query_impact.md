# Preliminary Q1–Q22 impact review

This is the Gate 3A review. The [Stage B matrix](query_impact_matrix.md)
uses the recommended residual-header design and records the accepted
ordering and LIMIT rules.

Inventory from the accepted SF 1 raw QGEN SQL and the M2 MySQL adaptation
record. R is the original endpoint. S0 in A and B has the same order-line
document, with B additionally carrying enriched PARTSUPP. Under S0 a
reference to L must reconstruct a typed row per line. References only to
O read the header directly, without expanding arrays. Ship filters can
need member scans even when order-header predicates can be pushed down.
Under S1-A, O fields listed below are available on enriched L as well as
the O anchor. Under S1-B, the listed nonkey P fields are available on
enriched PS for matched offers. No rewrite or query execution was
performed for a variant.

**Legend** Rg REGION, N NATION, S SUPPLIER, C CUSTOMER, P PART,
PS PARTSUPP, O ORDERS, L LINEITEM. Attribute prefixes in the impact
column follow the original names. Q15 also uses its M2 transient view.

| Q | Original base relations | Affected facts, reconstruction and main risk |
| --- | --- | --- |
| 1 | L | Ship date, return/status, quantity, price, discount, tax. S0 unnest with exact decimals. Preserve each member for SUM/AVG/COUNT. |
| 2 | N P PS Rg S | P size/type/manufacturer and PS cost, part/supplier keys. S0 has no line expansion. B can read P descriptors from PS once per pair, including the correlated minimum-cost/tie logic. Preserve order and top 100. |
| 3 | C O L | O customer/date/priority and L price/discount/ship date. A1 can avoid the header join for matched lines. Maintain group by order plus ordered top 10. |
| 4 | O L | Order key/date/priority and L commit/receipt. S0 can test existence on members. A1 still needs one qualifying header per order and must keep EXISTS semantics. |
| 5 | C O L N Rg S | O customer/date and L supplier, price, discount. A1 can use matched header fields. Preserve both nation conditions and exact revenue grouping. |
| 6 | L | Ship date, quantity, discount and price. S0 unnest and filter typed exact numeric values. |
| 7 | C L N O S | O customer and L supplier, ship date, price, discount. Preserve roles for the two NATION aliases and the paired trade conditions. |
| 8 | C L N O P Rg S | O customer/date, L part/supplier/price/discount and P type. A1 can remove its header join. B retains direct P lookup unless a verified pair lookup is already useful. Keep all sales in denominator. |
| 9 | L N O P PS S | O date, P name, PS supply cost, L part/supplier/quantity/price/discount. B may get name via the existing composite PS join. Join by both keys or profit duplicates. |
| 10 | C L N O | O customer/date and L return flag/price/discount. A1 can remove the matched header join. Preserve per-customer grouping and top 20. |
| 11 | N PS S | Pair cost and availability. No line expansion. Avoid multiplying pair inventory through sales or duplicated descriptor access. |
| 12 | L O | O priority and L ship/commit/receipt dates/mode. A1 can remove matched header join. Preserve high/low count partition and exact date comparisons. |
| 13 | C O | Order customer/key/comment. Read headers without unnesting. Preserve LEFT JOIN and comment predicate placement, zero-order customers and grouped distribution. |
| 14 | L P | P type and L part/ship date/price/discount. Do not filter promotional numerator rows out of denominator. B keeps original necessary lookup by default. |
| 15 | L S | Supplier, ship date, exact price/discount. Expand one line once in the view body. Keep view lifecycle, all maximum-revenue ties and cleanup. |
| 16 | P PS S | P brand/type/size, supplier membership and complaint predicate. B can replace matched P–PS join. Preserve distinct supplier counts and exclusion. |
| 17 | L P | P brand/container, L part/quantity/price. Both line references need the same canonical facts under S0, including correlated AVG over all matching lines. |
| 18 | C L O | O customer/total/date and L quantity/order key in both outer and aggregate subquery. A1 may supply header fields after proving correct order grain. Preserve sum threshold, group and top 100. |
| 19 | L P | P brand/size/container and L ship instructions/mode/quantity/price/discount. Maintain Boolean branch semantics and prevent OR branches from producing duplicate lines. |
| 20 | L N P PS S | P name, PS availability, L part/supplier/quantity/ship date. B may avoid P lookup for qualifying offers. Keep exact pair correlation and supplier semijoin semantics. |
| 21 | L N O S | O order status, L supplier and commit/receipt across three aliases. A1 may source matched status. Preserve same-order EXISTS/NOT EXISTS, supplier inequality and per-supplier top 100. |
| 22 | C O | O customer. Use header membership without unnesting. Keep nonparticipants, country-code predicate, positive-balance average scope and exact output counts. |

A1 and B1 may expose canonical projections for correctness first.
Any later join removal must rely on the copy-equality and participation
contract and independently pass equivalent results against the same
reference parameters. Correlated scans and nested type/collation
behavior remain plan and correctness risks, especially Q17, Q20,
Q21 and the Q15 view. Reconstructing the offered pair or an order's
unrelated children by crossing sets changes multiplicities.
Rejected MVD grids can only support equivalent behavior by first
projecting verified original keys and avoiding grid joins in query
bodies. That would remove the intended independent contrast. Neither
viable reduced sequence has a known semantic impossibility given
its reconstruction contract, and neither has an implemented or
verified variant workload.
