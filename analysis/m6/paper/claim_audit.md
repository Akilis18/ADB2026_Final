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

The references are Toni Taipalus, arXiv:2501.07449v1, January 2025 (arXiv
submission on 13 January UTC, title page dated 14 January), and the
Transaction Processing Performance Council corporate-authored TPC-H
Standard Specification revision 3.0.1, 28 April 2022. Both entries were
checked against the retained PDFs and versioned source records.

The project establishes the Advanced Database course context and the
owner has requested IEEE conference format. No course rubric or explicit
page limit was available in the workspace. Legal author names, order,
affiliations, institution, course section and approved contact details
remain unconfirmed. The PDF marks author details as pending. Git author
metadata was not used as a substitute for manuscript authorship.
