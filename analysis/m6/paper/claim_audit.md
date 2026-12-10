# Scientific claim audit

The manuscript uses the accepted M5 closure at
`0c1fd6a55bc641b6ab49eace486623978a12c2e2` and the M6-A analysis
at `0f20d66b64f654bacb543ecffd59c79f0f6b6319`. The
[evidence registry](../../../docs/design/m5/evidence_registry.json)
links the exact input reports, journals, manifests and execution identities.
[verify.py](verify.py) checks the displayed data against these inputs.

| Claim family | Evidence and check | Interpretation boundary |
| --- | --- | --- |
| Study configuration and sample boundaries | D1 and D2b-1 immutable manifests, M5-C audits, M6-A methodology. Verified MySQL 9.3.0, Windows, 20 logical CPUs, 128 MiB buffer pool, two scales and three repetitions. | Natural cache state. Throughput has no dedicated warm-up. |
| Design equivalence and partial dependency | M3 transformation contracts, accepted DDL, canonical checks and M4 typed result qualification. Verified that the order key determines the eight non-key header fields. | The conclusion covers targeted header facts under the adopted dependency model. |
| Storage and allocation transitions | M5-C storage reports and consolidated per-table and per-design exports. Verified all six allocation rows and recomputed the transitions with the starting design as denominator. | Metadata represents allocated storage. The comparison does not quantify individual page utilization, encoding, or fragmentation effects. |
| Redundant facts and JSON | M5-C targeted canonical counts and native storage JSON. Checked header, field, payload and JSON totals and native overhead relative to serialized UTF-8. | Canonical payload, native JSON representation and allocated storage are distinct measures. |
| Query structure and default plans | 66 structural vectors and 132 default plans. Checked joins, derived relations, nested SELECT blocks and JSON counts. Recounted nine changed plan pairs using access or feature changes, excluding estimate-only changes. | Plan access and estimated cardinalities can motivate explanations. They do not establish elapsed-time causation. |
| Latency and case studies | D1 formal evidence and accepted case tables. Recomputed all 132 successful medians from individual outcomes. Checked Q6 and Q15 displayed precision, winner counts, Q17/Q20 outcomes and Q9 comparison. | Warm-ups, feasibility and engineering excluded from measured summaries. S0 Q17/Q20 at SF 1 each had three measured timeouts and zero successful medians. |
| Complete offered workloads | D2b-1 exact run journal and exports. Checked all 18 runs, 4,158 offered and admitted, 4,151 correct, seven timeouts, 189 Q15 records and displayed ranges and medians. | Complete-workload elapsed time includes actual timeout exposure. Throughput error bars are observed ranges across three repetitions. |
| Relative rate and Pareto comparison | Rechecked absolute allocation and group-median rate ordering. Separately verified ratio of group medians and median of matched repetition ratios. | At SF 1, S1 and S2 are nondominated and S2 dominates S0 for these observed group medians only. |
| External comparison | Taipalus v1 §§3–5 and Fig. 2, and TPC-H rev. 3.0.1 cover, history and clauses 1–5. Actual sources reviewed in M6-A. | Compare methodology and patterns. IMDb and PostgreSQL rates cannot be treated as matched to TPC-H-derived MySQL observations. |

## Publication requirements

### Detailed schema revision

Checked all seven/eight/eight relations, 46/69/61 top-level
columns, seven/eight/eight primary keys and six/eight/eight foreign
keys against the accepted DDL. REGION, NATION, CUSTOMER, SUPPLIER,
PART, and PARTSUPP are common relations. PK and FK ordinal labels
show composite membership without counting each column as a
constraint. Every PDF includes the original table and attribute
labels as selectable text. See the [DDL and output fingerprints](../schema_figure_manifest.json).

- **S0:** NESTED_ORDERS preserves ORDERS' nine columns and adds the
  JSON array. The order PK and customer FK remain declared. No
  line-level SQL PK or PARTSUPP FK is drawn for JSON members.
- **S1:** WIDE_LINEITEM retains all 16 LINEITEM attributes plus
  o_custkey, o_orderstatus, o_totalprice, o_orderdate,
  o_orderpriority, o_clerk, o_shippriority and o_comment. Its PK is
  ordered (l_orderkey, l_linenumber). It references CUSTOMER and the
  ordered PARTSUPP key. RESIDUAL_ORDERS retains ORDERS' nine fields
  and its own customer reference. Both accepted populations had
  zero residual rows. Copy agreement and disjointness are validated
  transformation conditions.
- **S2:** ORDERS is keyed by o_orderkey. LINEITEM's ordered PK is
  (l_orderkey, l_linenumber). It references ORDERS and has one
  composite FK on (l_partkey, l_suppkey) to (ps_partkey, ps_suppkey).
  S2 satisfies BCNF under Model K. The adopted scope established
  no separate 4NF decomposition.
- **Proof and empirical checks:** O determines the header, so the
  common attribute O makes the wide-relation projection lossless.
  The projections retain O→H and OL→D locally. Orders without lines
  receive separate preservation. Canonical population verification
  and typed result equality complement the FD argument. Declared
  integrity coverage varies by representation.

The earlier experimental values, result figures and aggregation
methods are unchanged. The original draft's unqualified reference
to verified orders without lines was clarified: the contract handles
them, while the accepted populations had zero residual orders.

- The included figures are the accepted schema transformation, physical
  allocation, SF 1 latency, S2-relative latency, and successful throughput
  outputs. The dense latency panels use full-width placement.
- The latency caption identifies the six timeouts and explains the signs
  of log₂ relative latency. The throughput caption defines observed
  minimum–maximum error bars. The makespan discussion reports 440 versus
  22 offered operations per run.
- The manuscript uses exact bytes in tables and MiB in figures, defines
  decimal MB/GB, and distinguishes relational joins, derived relations,
  and nested SELECTs. The SF 1 Pareto statement is limited to observed
  allocation and group-median correct throughput.
- Publication completion Figure 10 is omitted. It remains available in
  the accepted package with its original axis label. No accepted figure
  file or fingerprint changed.

## Bibliographic and submission metadata

The [reference verification record](reference_verification.md) documents
all six sources and the claims they support. Relational data independence
comes from Codd; workload-dependent denormalization analysis from Sanders
and Shin; MVDs and 4NF from Fagin; the comparative method from Taipalus v1;
workload provenance from TPC-H 3.0.1; and engine semantics from Oracle's
archived MySQL 9.3 manual. These citations introduce no new measurements.

The project establishes the Advanced Database course context and the
owner has requested IEEE conference format. No course rubric or explicit
page limit was available in the workspace. Legal author names, order,
affiliations, institution, course section and approved contact details
remain unconfirmed. The PDF marks author details as pending. Git author
metadata was not used as a substitute for manuscript authorship.

The owner supplied a five-person candidate roster for this revision.
Official English spellings, final order, affiliations, and any course
permission to print Chinese names or student IDs were unavailable.
Confirm each with the owner before replacing the placeholder.
