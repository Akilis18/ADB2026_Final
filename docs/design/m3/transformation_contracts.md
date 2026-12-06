# Stage B transformation and verification contracts

Notation follows the [schema specification](final_schema_specification.md).
Use S2 for the original fact model, W for S1 WIDE_LINEITEM, Z for S1
RESIDUAL_ORDERS, and J for S0 NESTED_ORDERS. Projection outputs exact
typed values. Reconstruction is a logical contract for valid inputs.
An invalid representation must be rejected before any deduplication.

| Original relation | From S0 | From S1 | Identity and value invariants |
| --- | --- | --- | --- |
| REGION | Identity projection | Identity projection | r_regionkey. Preserve optional r_comment including NULL. |
| NATION | Identity projection | Identity projection | n_nationkey, preserve region FK and optional n_comment. |
| CUSTOMER | Identity projection | Identity projection | c_custkey, preserve every customer and the nation FK, including customers without orders. |
| SUPPLIER | Identity projection | Identity projection | s_suppkey, preserve every supplier and the nation FK even without offers or sales. |
| PART | Identity projection | Identity projection | p_partkey, retain all attributes and parts without offers or sales. |
| PARTSUPP | Identity projection | Identity projection | (ps_partkey,ps_suppkey), retain every offer, including offers without sales, and do not recombine independent projections. |
| ORDERS | Project O,H from J once per document, including an empty array | Validate identical H within each W order key, take exactly one O,H per participating O, then disjoint bag union with Z | o_orderkey, non-null header types, one customer reference, retained zero-line orders. |
| LINEITEM | Decode each member M, attach J.O as l_orderkey | Project original l_orderkey,M from every W row | (l_orderkey,l_linenumber), preserve each line and its exact original part–supplier pairing. |

## Forward operations

1. **S2 → S0.** Iterate all ORDERS as anchors. For each O collect only
   LINEITEM rows matching that order, sort by numeric line number,
   encode all fields in M and attach the collection to the exact header.
   Generate one J row per header. A zero-line order produces an empty
   collection. Copy the six shared relations once.
2. **S2 → S1.** Using the non-null order FK and unique order header,
   join each line to its one order and append H while retaining all
   original line fields. Produce Z by an anti-semijoin of ORDERS to
   LINEITEM on O. A residual key can never appear in W. Copy the six
   shared relations once.
3. **S0 → S1.** For each J row, decode once. For a nonempty collection,
   emit one W row per member by attaching O and H. For an empty
   collection, emit one Z row. This yields the same S1 facts as step 2.
4. **S1 → S2.** Apply the table above. Within a W group recover exactly
   one canonical H only after proving equality of every copied field.
   Combine the recovered headers with Z using disjoint UNION ALL.
   Project W to LINEITEM without DISTINCT.

## Preservation argument

The S0 encoder and typed decoder are inverses when members obey the
encoding, key and datatype contract. Canonical order is irrelevant to
bag identity and useful for reproducible hashes. Projection of the
header is independent from expansion, so an empty array contributes
exactly one order and zero lines. The six common relations are
unchanged. The exact round trip covers every key and value.

For participating orders, the enriched W decomposition into
`(O,H)` and `(O,M)` is lossless because O → H. Their intersection
determines the header projection. A valid W row joins one recovered
header and yields one original line, with no spurious combinations.
The residual captures all orders absent from that join. Its disjointness
prevents duplicate headers and ensures the derived order FK is total
for W. Conversely, for a valid S1 instance the reconstructed reference
rebuilt into S1 has the same W and Z values. The shared facts and
participation for customers, suppliers and offers follow from the
identity mappings.

The logical proof handles any representable order including zero lines.
Physical S0 representability depends on the document bound in the
[encoding specification](final_schema_specification.md#s0-encoding-decision).
Report the base-table row count, document member count and reconstructed
fact count separately.

## Integrity and acceptance of a future implementation

- Check exact column type, collation, widths, precision, scale and
  nullability. Preserve exact decimal, date and string semantics across
  all mappings, including empty strings, trailing VARCHAR spaces and
  NULL comments in the shared originals. MySQL CHAR comparison uses the
  accepted M2 retrieval contract.
- Verify key uniqueness and every dependency before reconstruction.
  Check W groups for byte/typed equality per header field, validate Z
  disjointness, and validate the reconstructed customer and line
  references. Ordinary FKs cannot assert copy equality, an FK to the
  reconstructed union, or array-member identity and composite pair
  references inside J. Do not add sentinel lines to represent an
  absent child.
- Compare canonical key-ordered streams for every original relation
  against the accepted manifest and reference content, reporting missing,
  extra and changed keys or fields. Require exact counts plus equality
  of ordered canonical hashes and checks for multiplicity. Exercise
  explicit zero-line orders, orderless customers, unsold offers,
  repeated payload on different line keys, and malformed copy/JSON
  cases. Synthetic cases are test fixtures only.
- Establish exact reconstructed base facts before comparing the
  Q1–Q22 workload under the accepted M2 result policy. Keep duplicate
  output rows, ties, agreed decimal tolerances, order and LIMIT.
  Query equivalence requires the [M4 validation gates](query_impact_matrix.md),
  even after relation-level reconstruction succeeds.
