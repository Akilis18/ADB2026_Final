# Candidate sequences and preservation contracts

This document preserves Gate 3A alternatives. The Stage B recommendation
changes A1 from full header retention to a residual header relation.
See the [final schema specification](final_schema_specification.md) and
[transformation contracts](transformation_contracts.md).

Stage names are targets. Both defensible candidates terminate at a
reference endpoint, R, with BCNF in the explicit business-key model
and conditional 4NF. Neither supplies an independent MVD transition.
No candidate has been implemented.

| Stage | A: order header copies | B: part descriptor copies |
| --- | --- | --- |
| S0, constructed NFNF | Seven relations. Replace ORDERS and LINEITEM with one order relation containing all header attributes and a line-record array. All other originals pass through. | Same order nesting. Enrich PARTSUPP with the eight nonkey PART descriptors. Keep the full PART anchor. Seven relations. |
| S1, atomic with partial FD | Eight relations. ORDERS remains the full anchor. LINEITEM has its 16 original scalars plus the eight nonkey ORDERS attributes. `(O,L)` is the sole key, `O → H` violates 2NF. | Unnest to original ORDERS and LINEITEM, preserving enriched PARTSUPP. Its key is `(P,S)`, `P → part descriptors` violates 2NF. Other relations remain original. Eight relations. |
| S2, partial FDs removed | Project LINEITEM back to its original fields and preserve the ORDERS anchor. Key is `(O,L)`. The resulting eight relations meet BCNF under Model K. | Project PARTSUPP back to its original fields and preserve the PART anchor. Key is `(P,S)`. Result is the same eight-table Model K endpoint. |
| S4, MVD split sought | No independent violation to remove. A second copy of R would not be a separate design. | Same conclusion. |

For A, the S1 minimal cover on enriched LINEITEM is the original line-key
singleton FDs plus `O → h` for each copied header attribute. For B, use
the original pair-key FDs plus `P → a` for copied part attributes.
Nontrivial added FD determinants are proper subsets of their composite
keys, so these whole designs are at most 1NF. Original anchor facts
are deliberately retained to preserve zero-participation cases. The
other base relations retain their original dependencies.

A four-stage stress scenario could add the synthetic order self-grid
to A at S0/S1/S2 and decompose it via O ↠ L_a into the two projections at
S4. For the grid alone this lossless projection/join argument is valid
on nonempty order groups, and the two projections can be deduplicated
into the same key membership already present in LINEITEM. The S2 grid
has the stated 4NF violation whereas the original sales facts do not.
All original facts would still be carried by the other tables, including
the zero-line order anchor. The grid adds no independent business fact,
inflates storage, and cannot be joined to Q1–Q22 naïvely without inflating
counts. Reject it as a research endpoint. The nation and part-offer
grids additionally introduce partial FDs and do not supply the target
BCNF intermediate. See [MVD feasibility](mvd_feasibility.md).

## NFNF alternatives

| Representation | Logical interpretation and engineering implications |
| --- | --- |
| Order JSON array, preferred for feasibility | One compound attribute is a collection of independently addressable 15-field line records keyed by line number within the order. This logical repeating group violates 1NF under the study's scalar-attribute model even if MySQL stores JSON in one physical column. Arrays of fixed-position arrays minimize repeated field labels, and named objects improve readability at additional size. JSON_TABLE can expand members, but type/width validation, parse and conversion work, collation and indexing differ from ordinary columns. Nested PK uniqueness and composite foreign keys need explicit validation. |
| Customer JSON with nested orders and lines | One customer anchor contains orders and each order contains lines. Preserves all logical facts with a second level of repeated records and an empty collection for orderless customers. Global order identity and pair constraints must be verified across documents. More expensive expansion paths and wider documents complicate Q4, Q13, Q18, Q21 and Q22. Reject as primary Stage A candidate. |
| Delimited text or TEXT-encoded JSON | Closest physically to IMDb's list-in-text baseline. A simple separator is unsafe for comments, escape characters and trailing spaces. Require a canonical escaping or length-prefix grammar and strict rejection on malformed input. SQL needs deterministic parsing into typed rows, with more parser overhead and weaker server validation. TEXT-encoded JSON is a possible encoding sensitivity check, subject to approval. |

Binary JSON layout and key dictionaries, text escaping, off-page values,
selectivity and plan behavior introduce confounds independent of the
logical form. An S0 encoding comparison must be labeled separately.
[MySQL JSON data type](https://dev.mysql.com/doc/refman/9.7/en/json.html)
[MySQL JSON_TABLE behavior](https://dev.mysql.com/doc/refman/8.4/en/json-table-functions.html)

## Forward and reverse information mapping

1. **S0 order document.** Drive from every ORDERS key. Copy the entire
   header, and append all matching LINEITEM records in ascending
   `L_LINENUMBER`. Omit only each member's inherited order key. Use
   `[]` for no lines. Encode exact decimal values as scale-two decimal
   strings, dates as ISO strings, and other fields with lossless escaping
   and whitespace retention. Treat positional values as a fixed typed
   record. Validation rejects missing fields, malformed types, duplicate
   line IDs, out-of-range values and unexpected nulls. Ordinality is
   an ordering check, while the stored line number remains the key.
2. **Unnest.** Project order headers independently from expansion.
   For each array element, decode without rounding, attach the parent
   order key, and map exactly one member to one LINEITEM key. An empty
   array produces zero lines and one header. Similar payloads on distinct
   line keys remain separate. Customer nesting uses the same mapping
   twice, preserving all customer anchors and global order keys.
3. **A enrichment.** For each original line, join exactly one referenced
   order and append its header fields. The enrichment decomposes
   losslessly into line projection and participating order projection
   because the common O determines H. The full original ORDERS anchor
   also carries nonparticipating orders. Equality of each cached copy
   with its anchor is an invariant requiring validation beyond a
   simple FK. Reverse by projection once per line key. Never recover
   header counts by summing repeated header rows.
4. **B enrichment.** For each original offer pair, copy its referenced
   part's descriptors. Project by pair key to recover all offers,
   and use the complete PART anchor for all parts. The overlap P
   determines the part descriptor group, so the enrichment join is
   lossless for participating parts. Never aggregate pair-specific
   attributes by deduplicating on just P or S. Verify every cached
   copy against its anchor.
5. **Both.** REGION, NATION, SUPPLIER, CUSTOMER and all other unchanged
   relations round-trip identically by original key. Preserve all
   500/50,004 customers with no orders and unsold PARTSUPP pairs.
   Derived tables with missing membership must not replace anchors.
   Validate every FK including the original composite via typed
   reconstruction, compare original and recreated records by key
   for every relation, and check multiplicity before hashes.
   Compare ordered canonical hashes and require zero missing/extra
   keys, zero conflicting copies and zero unexplained NULL differences.
   No global DISTINCT should erase legitimate bag multiplicity from
   query results. Functional dependency proofs are gate evidence,
   while implementation correctness remains to be tested.

**Recommendation for review:** A offers the clearest three-stage
methodological reproduction, with a shared order/line fact family across
the first two transitions. B is an alternative atomic contrast for
capacity or query review. Use the original as the reference endpoint
under the explicit dependency model. Obtain approval for the reduced
design and encoding before any implementation.
