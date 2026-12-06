# Original TPC-H inventory and dependencies

Evidence labels used here are **DDL** (implemented constraint), **SPEC**
(TPC-H business model or normative generation rules), **LOGIC** (inference),
**GEN** (generator behavior), **OBS** (accepted artifact evidence), and
**ASSUMPTION** (model boundary). The source locations are TPC-H 3.0.1
Clauses 1.2–1.4 and 4.2, including the datatype layouts under 1.4.1,
the toolkit's `dbgen/dss.ddl`, `dbgen/dss.ri`, `build.c` and
`dss.h`, and the accepted [MySQL DDL](../../../sql/original/schema.sql).
Direct read-only checks matched the accepted table, column, key and
index metadata in both M2 schemas. This analysis does not change the
[M2 eight-FK policy](../../milestones/M2_original_database.md).

## Full inventory

Columns are given in DDL order. Abbreviations are **I** signed INT,
**D** DECIMAL(15,2), **C(n)** CHAR(n), **V(n)** VARCHAR(n), and **date**
SQL DATE. All columns are NOT NULL except `R_COMMENT` and `N_COMMENT`.
All text is `utf8mb4_0900_bin`. Each listed PK is the sole declared
uniqueness constraint. Secondary indexes support FKs and are nonunique.
No separate domain CHECKs enforce the business or generator descriptions.
Column names below use the specification's uppercase spelling.

| Relation | Complete attributes and SQL domains | Implemented identity and references |
| --- | --- | --- |
| REGION | R_REGIONKEY I, R_NAME C(25), R_COMMENT V(152) | PK R_REGIONKEY |
| NATION | N_NATIONKEY I, N_NAME C(25), N_REGIONKEY I, N_COMMENT V(152) | PK N_NATIONKEY, N_REGIONKEY → REGION |
| SUPPLIER | S_SUPPKEY I, S_NAME C(25), S_ADDRESS V(40), S_NATIONKEY I, S_PHONE C(15), S_ACCTBAL D, S_COMMENT V(101) | PK S_SUPPKEY, S_NATIONKEY → NATION |
| CUSTOMER | C_CUSTKEY I, C_NAME V(25), C_ADDRESS V(40), C_NATIONKEY I, C_PHONE C(15), C_ACCTBAL D, C_MKTSEGMENT C(10), C_COMMENT V(117) | PK C_CUSTKEY, C_NATIONKEY → NATION |
| PART | P_PARTKEY I, P_NAME V(55), P_MFGR C(25), P_BRAND C(10), P_TYPE V(25), P_SIZE I, P_CONTAINER C(10), P_RETAILPRICE D, P_COMMENT V(23) | PK P_PARTKEY |
| PARTSUPP | PS_PARTKEY I, PS_SUPPKEY I, PS_AVAILQTY I, PS_SUPPLYCOST D, PS_COMMENT V(199) | PK (PS_PARTKEY, PS_SUPPKEY), references PART and SUPPLIER |
| ORDERS | O_ORDERKEY I, O_CUSTKEY I, O_ORDERSTATUS C(1), O_TOTALPRICE D, O_ORDERDATE date, O_ORDERPRIORITY C(15), O_CLERK C(15), O_SHIPPRIORITY I, O_COMMENT V(79) | PK O_ORDERKEY, O_CUSTKEY → CUSTOMER |
| LINEITEM | L_ORDERKEY I, L_PARTKEY I, L_SUPPKEY I, L_LINENUMBER I, L_QUANTITY D, L_EXTENDEDPRICE D, L_DISCOUNT D, L_TAX D, L_RETURNFLAG C(1), L_LINESTATUS C(1), L_SHIPDATE date, L_COMMITDATE date, L_RECEIPTDATE date, L_SHIPINSTRUCT C(25), L_SHIPMODE C(10), L_COMMENT V(44) | PK (L_ORDERKEY, L_LINENUMBER), L_ORDERKEY → ORDERS, (L_PARTKEY, L_SUPPKEY) → PARTSUPP |

An identifier orders or identifies facts in its own role. Account balances
are signed amounts, availability and part size are integer counts,
quantities and monetary values are exact arithmetic, and discount and tax
are rates. Status and return flags, ship mode/instructions, market segment,
container and priority are coded values. Names/addresses/comments are text.
Phone numbers are atomic strings in this model, even when Q22 reads a
prefix. The logical FK listed in the spec may be absent as a direct
constraint in MySQL, notably LINEITEM's PART and SUPPLIER references.
Both follow by the enforced non-null pair reference and PARTSUPP's FKs.

| Relation | Business meaning and participation | Generator behavior and limits of inference |
| --- | --- | --- |
| REGION | Geography grouping. A region can have zero or many nations in DDL | `mk_region` reads the distribution. Five reference rows, names happen to distinguish them |
| NATION | One region per nation and zero or many customers/suppliers per nation in DDL | `mk_nation` uses a fixed lookup of 25. Generated country/name and resulting geography are not extra SQL keys |
| SUPPLIER | One nation per supplier, zero or many part offers. Can exist without sales | `mk_supp` formats names from keys, derives phone country prefix from nation, and generates address, account balance and comment |
| CUSTOMER | One nation per customer, zero or many orders | `mk_cust` formats name and phone, samples segment and balance. `mk_order` avoids a subset of customer keys via `CUST_MORTALITY`. There are 500/50,004 customers with no orders in the accepted scales |
| PART | Part catalogue entry, zero or many offers in DDL | `mk_part` constructs manufacturer and brand, computes retail price from identifier, and generates four supplier offers using `PART_SUPP_BRIDGE` and `SUPP_PER_PART` |
| PARTSUPP | Pair-specific offer with available quantity, cost and comment. Both parents mandatory. A pair can exist without matching sales | `mk_part` fills pair data and chooses suppliers by the bridge. Four rows per part in both artifacts. Some pairs have no LINEITEM |
| ORDERS | Order header, exactly one customer. Header survives independent of line collection size in the DDL model | `mk_order` creates sparse order IDs, 1–7 lines, ship priority 0, and calculates header status/price using details. No DDL rule requires every order to have a line |
| LINEITEM | One line within an order with one offered part/supplier pair. Dates describe different milestones | Sequential line numbers within each order. `mk_order` chooses a part/supplier offer, generates quantities, computes extended price and samples dates, discounts and tax. An order line's supplier is correlated with the chosen part |

## FD basis, closures and normal forms

**Model K** includes enforced key uniqueness and business identity. Treat
a nullable comment as one optional scalar and reason over logical facts
with agreed missing-value semantics. For each row below, write a
singleton-right-side dependency `K → a` for every listed nonprime
attribute, using the complete inventory for expansion. These eight
families are the minimal covers in Model K. Removing a singleton
consequent would leave that attribute outside `K+`. For the composites,
removing either determinant attribute leaves only the remaining key
component in the closure. Neither component is extraneous.

| Relation | K and prime attributes | Nonprime set (FD right sides) | K+ | Proper subsets of K |
| --- | --- | --- | --- | --- |
| REGION | R_REGIONKEY | R_NAME, R_COMMENT | all 3 | ∅+ = ∅ |
| NATION | N_NATIONKEY | N_NAME, N_REGIONKEY, N_COMMENT | all 4 | ∅+ = ∅ |
| SUPPLIER | S_SUPPKEY | S_NAME, S_ADDRESS, S_NATIONKEY, S_PHONE, S_ACCTBAL, S_COMMENT | all 7 | ∅+ = ∅ |
| CUSTOMER | C_CUSTKEY | C_NAME, C_ADDRESS, C_NATIONKEY, C_PHONE, C_ACCTBAL, C_MKTSEGMENT, C_COMMENT | all 8 | ∅+ = ∅ |
| PART | P_PARTKEY | P_NAME, P_MFGR, P_BRAND, P_TYPE, P_SIZE, P_CONTAINER, P_RETAILPRICE, P_COMMENT | all 9 | ∅+ = ∅ |
| PARTSUPP | PS_PARTKEY, PS_SUPPKEY | PS_AVAILQTY, PS_SUPPLYCOST, PS_COMMENT | all 5 | each singleton closes to itself; ∅+ = ∅ |
| ORDERS | O_ORDERKEY | O_CUSTKEY, O_ORDERSTATUS, O_TOTALPRICE, O_ORDERDATE, O_ORDERPRIORITY, O_CLERK, O_SHIPPRIORITY, O_COMMENT | all 9 | ∅+ = ∅ |
| LINEITEM | L_ORDERKEY, L_LINENUMBER | All other 14 columns | all 16 | each singleton closes to itself; ∅+ = ∅ |

For any set X missing at least one component of K, `X+=X` in this
model. For a set containing K, `X+=R`. Thus K is the sole justified
candidate key per relation and all superkeys are its supersets. This is
logical inference from the model, with existence of the keys directly
supported by DDL. No other candidate key follows from the constraints.
Finite-population name uniqueness is not evidence of a business key.

**Classification by relation.** REGION, NATION, SUPPLIER, CUSTOMER, PART,
PARTSUPP, ORDERS and LINEITEM each satisfy 1NF with the given scalar
domains and each satisfies 2NF, 3NF and BCNF **under Model K**. There is
no partial nonprime dependency or transitive FD through a non-superkey in
that cover. For all eight, 4NF is **conditional on Model K being complete
for FDs and nontrivial MVDs**. Under that explicit model the FD-induced
nontrivial MVDs have superkey determinants and the remaining trivial
MVDs do not affect 4NF. The review did not establish unconditional
business-domain 4NF. It did not identify a justified non-key MVD in any
of the eight relations. See [MVD feasibility](mvd_feasibility.md).

**Other dependencies must keep their evidence labels.**

An independent source-file check at both accepted scales observed 25 brand
codes, each mapped to one manufacturer, and only ship priority zero.
This verifies the two properties in these populations.

- **GEN/SPEC generation**. `mk_part` uses the manufacturer digit in
  `P_BRAND`. Thus `P_BRAND → P_MFGR` holds in the generated coding.
  If treated as a universal FD, it makes PART fail 3NF and BCNF because
  brand is not a superkey and manufacturer is nonprime. The Model K cover
  would replace `P_PARTKEY → P_MFGR` with this new FD, keeping
  `P_PARTKEY → P_BRAND`. The evidence supports a deterministic generation
  convention rather than a newly imposed business constraint in MySQL.
- **GEN/SPEC generation**. `∅ → O_SHIPPRIORITY` holds in this population
  generation because `mk_order` assigns 0. Under that extra FD
  `∅+` includes O_SHIPPRIORITY and the FD violates BCNF and 3NF. Under
  the formal definition allowing an empty proper subset it also violates
  2NF. Preserve the field and do not manufacture an experimental stage
  from the generator constant.
- **GEN**. Extended price is computed from part retail price and quantity
  in `mk_order`, yielding `(L_PARTKEY,L_QUANTITY) → L_EXTENDEDPRICE`
  in the generator model with exact generator arithmetic. This
  determinant is not a superkey of LINEITEM; under that enriched model
  it violates 3NF and BCNF. A nonprime generator determinant is
  different from a partial dependency on the line key. Supplier/customer
  names formatted from IDs, fixed lookup names, phone prefixes,
  and computed totals are likewise generated conventions. Some are
  cross-relation or aggregate rules, not base-table FDs. No exhaustive
  classification over all generator coincidences is claimed.
- **LOGIC**. In a LINEITEM–ORDERS merge keyed by
  `(order,line)`, `order → order header`. In a PARTSUPP–PART merge
  keyed by `(part,supplier)`, `part → part descriptors`. Joining
  SUPPLIER as well adds `supplier → supplier descriptors`. Adding
  NATION names via CUSTOMER or SUPPLIER can create transitive FDs
  through nation. None of those joined attributes occur together
  as such in the original base table. Unjustified uniqueness of
  text, all parents having children, and independently recombinable
  part/supplier sets are not assumptions adopted here.
