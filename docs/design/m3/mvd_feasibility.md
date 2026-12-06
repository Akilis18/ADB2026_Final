# Multivalued dependency feasibility

For relation R, define Y outside X and Z = R minus (X union Y).
`X ↠ Y` requires every two tuples with equal X to permit both
swaps of Y and Z within that same X group. A valid nontrivial MVD
states `R = π(X,Y)(R) ⋈ π(X,Z)(R)` as sets. It is trivial if Y is
contained in X or Z is empty. It violates 4NF if nontrivial and X is
not a superkey. An FD implies an MVD, but an FD-driven split does
not supply a separate BCNF-to-4NF contrast.
[Fagin (1977), §§2–3](https://doi.org/10.1145/320557.320571)

| Candidate schema | X | Y / Z | Determinant and recombination result |
| --- | --- | --- | --- |
| Joined order header and line facts `R(O,H,L,F)` | O | H / (L,F) | H is the scalar header and O → H. This is a nontrivial FD-induced MVD with non-superkey O. Swapping headers yields the same valid header. Decompose losslessly on O for represented orders, preserving an order anchor for zero-line orders. F and L are correlated, with (O,L) → F. |
| LINEITEM projected to `R(O,L)` | O | L / empty | One-to-many with a trivial MVD. Adding line details does not make them independent from line identity. Swapping quantities or dates between lines changes facts. |
| PARTSUPP `R(P,S,F)` | P | S / pair payload F | P is a non-superkey, and the determinant/dependent sets are nontrivial, but the MVD fails. Swapping quantity, cost or comment between suppliers changes the offer identified by (P,S). `R(P,S)` has only a trivial P ↠ S. |
| Observed part/supplier sale association `R(P,S,O,L)` | P | S / (O,L) | A line buys from a specific supplier. Swapping suppliers across observed lines can invent sales, so decomposing these facts on P is lossy. Enforcing the part/supplier bridge alone does not make the swap valid. |
| Part offers crossed with lines for the same part `R(P,S_offer,O,L)` | P | S_offer / (O,L) | The view definition permits the swap by construction. It describes eligible offers crossed with sales, and does not record the seller of the observed line. With global line identity, (O,L) → P adds a non-superkey FD in the grid, so it is not a BCNF intermediate. Decomposition recovers the two participating projections; retain original parents and offers for unsold parts. |
| Customer, order and line `R(C,O,L,F)` | C | O / (L,F) | Order and line data are correlated. A customer's multiple order records form one child collection, and order-local line numbers and payload cannot be swapped into other orders. Customer demographics are scalar dependencies if joined, not a second independent list. |
| Nation customers × suppliers `R(N,C,S)` | N | C / S | For the defined Cartesian membership view, the two sets are independent by construction. The MVD is nontrivial with non-superkey N. It has a lossless binary join decomposition for represented nations. In addition, C → N and S → N hold because identifiers are global, so the grid is not BCNF. This does not record a customer–supplier business relationship. Countries with either side empty lose both projected memberships unless independently anchored. |
| Order lines crossed with themselves `R(O,L_a,L_b)` | O | L_a / L_b | The complete ordered self-grid satisfies O ↠ L_a by definition; line identifiers are local to O. In the model with only key FDs, the triple is the key and the grid can be BCNF yet fail 4NF. Both projections must be the **same** order-line set, a cross-projection constraint. This is a manufactured duplicate membership role, not an independent TPC-H business fact. |

The three constructed grids are analytical definitions only. No pairing
was materialized. For an actual order with two lines, reversing the
quantity/supplier assignment produces a different fact set. For offers,
suppose two suppliers of one part have different costs. The cross swaps
would either assign both costs to the same offer key or invent an offer
attribute. These legal counterexamples disprove the proposed independence
rules without relying on observed correlation.

For the original eight relations, the conditional Model K classification
can be stated more strongly than absence of an observed violation. For
any proposed nontrivial MVD X ↠ Y with X missing a key component, choose
two tuples equal on X and different on each remaining attribute. In the
FD-only model these have distinct keys. Each recombined tuple is absent
from the two-row instance, so that MVD does not follow from the model.
The argument assumes the stated scalar domains allow two distinct values
for the chosen columns and no additional rule forces equality. Constant or
otherwise restricted generator values belong to a separately declared
model. Foreign-key existence requirements can be met by populating the
appropriate target keys and do not assert arbitrary pairing in a child.

**Finding:** No natural BCNF-but-not-4NF intermediate has been justified.
The nation grid is also impractical at SF 10, and smaller mathematical
grids still lack a business interpretation. Decomposition of a contrived
grid would primarily measure the removal of intentionally manufactured
pairings. It does not justify a fourth experimental schema.
