# Stage B schema and encoding specification

The approved sequence is S0 constructed NFNF → S1 atomic 1NF with a
partial dependency → S2 original TPC-H, the 2NF target and BCNF under
Model K. It reproduces the first two normalization transitions of
Taipalus's study. The investigated fact model did not justify a distinct
BCNF-to-4NF transition. The [Gate 3A MVD analysis](mvd_feasibility.md)
preserves the rejected candidates and the limits of that finding.
[Taipalus 2025, §3.2 and Figure 1](https://arxiv.org/html/2501.07449v1#S3.SS2)

## Shared relations and exact record signatures

REGION, NATION, CUSTOMER, SUPPLIER, PART, PARTSUPP use exactly their
accepted [columns, domains, nullability and keys](original_dependency_analysis.md#full-inventory)
and [MySQL types](../../../sql/original/schema.sql) in all three stages.
The following layouts complete the schema. All attributes below are
NOT NULL. I = signed INT, D = DECIMAL(15,2), C(n) = CHAR(n), V(n) =
VARCHAR(n), Date = DATE. Text uses utf8mb4 and utf8mb4_0900_bin.

| Record | Ordered fields |
| --- | --- |
| Order key O | o_orderkey I |
| Header H | o_custkey I, o_orderstatus C(1), o_totalprice D, o_orderdate Date, o_orderpriority C(15), o_clerk C(15), o_shippriority I, o_comment V(79) |
| Line member M | l_partkey I, l_suppkey I, l_linenumber I, l_quantity D, l_extendedprice D, l_discount D, l_tax D, l_returnflag C(1), l_linestatus C(1), l_shipdate Date, l_commitdate Date, l_receiptdate Date, l_shipinstruct C(25), l_shipmode C(10), l_comment V(44) |

| Stage | Additional relations beyond the six shared relations |
| --- | --- |
| S0 | **NESTED_ORDERS(O,H,lines)**. PK O. The proposed MySQL type of lines is non-null JSON. Logically it contains a collection of independently addressable M records with order-local uniqueness of l_linenumber. |
| S1 | **WIDE_LINEITEM(l_orderkey,M,H)**. PK (l_orderkey,l_linenumber). **RESIDUAL_ORDERS(O,H)**. PK O, constrained to cover orders without lines exclusively. |
| S2 | **ORDERS(O,H)** and **LINEITEM(l_orderkey,M)**, with their original keys. These and the six shared relations are exactly the accepted M2 DDL. |

## Normalization proof and choice of scope

Under the accepted business-key model, the WIDE_LINEITEM minimal FD
cover is the singleton expansion of `(O,L) → M minus L` and
`O → H`, where L is line number and l_orderkey is O. The copies do not
add a new business determination. `O+` contains O and H, `L+` is L,
and `(O,L)+` contains the full relation. Any candidate key must contain
both O and L, since neither is a right-side attribute. The determinant
of each copied header field is a proper subset of the sole key,
and each such field is nonprime. This violates 2NF. Every stored column
is a scalar, so the relation satisfies 1NF. The residual relation
uses the original order-key FD. The six other relations retain their
dependency model. Generator patterns such as constant shipping
priority or brand coding remain separate from business FDs.

In S2, removing H from the line relation eliminates O → H as an
intra-relation partial dependency. ORDERS retains the separate fact.
Each S2 relation's justified nontrivial FD determinants are superkeys
under Model K, so S2 satisfies BCNF and hence 2NF. Any 4NF classification
depends on the completeness assumptions discussed in the
[dependency analysis](original_dependency_analysis.md#fd-basis-closures-and-normal-forms).

Moving copied PART descriptors into PARTSUPP would also create a partial
FD on part within the offer key. It would change a different fact family
from the S0 unnesting, narrowing the workload contrast and weakening
interpretability. ORDERS–LINEITEM focuses both transitions on the same
facts, exposes the order-versus-line grain, and leaves the offer pairing
unchanged. Only the ORDERS–LINEITEM scope is recommended.

## Header-retention decision

Let N be orders, Z orders without lines, and L total lines.

| Option | Structure and rows in the order/line family | Integrity, cost and fidelity |
| --- | --- | --- |
| A, full header anchor | WIDE_LINEITEM plus ORDERS with L+N rows | Retains ordinary line-to-header FK and simple header-only queries. Header equality still needs validation. Every copied header is excess because the full header remains. This adds permanent materialization beyond the partial FD alone. |
| B, residual headers, recommended | WIDE_LINEITEM plus RESIDUAL_ORDERS with L+Z rows | Stores headers on lines when there are lines and exactly once otherwise. Recover one header per order by verified key grouping plus a disjoint union. An ordinary FK cannot enforce this union or uniform header copies. This directly measures repetition removed by decomposition. |
| C, one wide relation with marker rows | L+Z rows with a separate order/line discriminator and placeholder payload for each zero-line order | Can preserve keys with a tagged identity and typed rules, but requires synthetic rows, nullable line attributes or sentinels, and systematic filtering. Conventional line FK checks and query cardinality become more complicated. Reject for this design. |

The three options preserve zero-line orders if implemented correctly.
Both observed populations have Z=0. Option B still creates the residual
relation as part of the schema, so its preservation argument applies
when Z is positive. Count it even when empty. Keep ordinary row counts
separate from logical facts and pages allocated to an empty table.

## S0 encoding decision

Use native MySQL JSON with a compact outer array of fixed-position
15-element arrays in the M layout above. Each inner array carries an
entire line record. Its position within the outer array is a display and
serialization property. The stored line number defines identity. The
independently addressable repeating group is the logical 1NF violation
under the study's scalar-domain convention.

- Sort members by numeric line number and encode an empty collection as
  `[]`. Reject duplicate line keys and missing, extra or null members.
  Equal payloads with distinct line numbers survive. The inherited order
  key is supplied by the parent exactly once per decoded line.
- For stable Stage C interchange, encode all 15 scalars as JSON strings.
  Use minimal signed decimal integer spellings, canonical scale-two
  decimal strings, ISO YYYY-MM-DD dates, and original logical text with
  no Unicode normalization. Normalize signed numeric zero. Preserve
  meaningful spaces and distinguish the empty string from NULL.
  Preserve accepted CHAR retrieval semantics and keep VARCHAR text
  exact. Encode as UTF-8, with compact separators and standard JSON
  escapes for quotes, backslashes and controls. Compare typed values
  or re-encode them canonically for hashes. MySQL's own binary JSON
  serialization is a physical observation.
- Decode with validated positional paths. Explicitly check field
  shapes, lexemes, ranges, scale and lengths before conversions. Use
  exact DECIMAL and DATE casts and the accepted text collation. JSON
  conversion warnings, missing fields and truncation fail validation.
  Test casts, collation and ordinality behavior in the SF 1 trial.
  [MySQL JSON_TABLE](https://dev.mysql.com/doc/refman/8.4/en/json-table-functions.html)
- Named JSON objects offer readable field labels but add repeated keys.
  TEXT storing exactly the same compact JSON grammar is a reversible
  alternative closer to the IMDb text representation. It needs explicit
  valid-document checks and parsing to typed rows. Raw delimited text
  would need separate escaping or length framing and a deterministic
  parser. Both representations need the same type and round-trip checks.
  Native JSON provides structural validation and a supported expansion
  path, which is why it is preferred.
  [MySQL JSON data type](https://dev.mysql.com/doc/refman/9.7/en/json.html)

Gate 3A observed at most seven lines per order. The compact proxy for
the largest collection was 1,118/1,162 bytes at SF 0.01/SF 1, before
canonical scale-two quantity formatting. That formatting adds at most
21 bytes at seven lines. With the observed header maxima, the respective
header-plus-document payload bounds for those inputs are **1,277/1,325
bytes**, excluding row and storage metadata. For the permitted DDL
field widths, a conservative UTF-8 serialized ceiling at seven members
is about 5.6 KB for the array using 800 bytes per member including
separators. Neither seven members nor these measurements are limits of
the logical domain. A valid instance with more children can be mapped
logically, while an arbitrarily large order could exceed MySQL or
client packet/document limits. Stage C must measure and enforce the
actual document limit before writes and fail on overflow. Any chunked
fallback would preserve identities but change physical design and needs
separate approval. Parse cost, binary JSON overhead and page placement
are separate confounds from partial-FD removal.
