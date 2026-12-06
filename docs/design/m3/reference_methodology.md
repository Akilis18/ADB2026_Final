# Reference methodology and experimental controls

Primary source: Toni Taipalus (2025), arXiv:2501.07449v1. Section 2.1 gives
the normalization framework. Sections 3.1–3.2, Table 1 and Figure 1
document the four IMDb schemas. The supplied PDF is
`references/2501.07449v1.pdf`. The only other local reference PDF is the
TPC-H specification, which defines the workload and business domain.
No second approved normalization-study paper was identifiable. The paper's
supplement link opened as a repository shell without inspectable files in
this review. File names and their described purposes below are sourced
to the paper, and file contents were not verified.
[Taipalus v1](https://arxiv.org/html/2501.07449v1)
[Linked supplement](https://anonymous.4open.science/r/f4-normalization-74E7)

## Methodology fidelity matrix

| Component | Taipalus evidence and location | Proposed TPC-H/MySQL treatment | Classification |
| --- | --- | --- | --- |
| Dataset and source schema | §3.1 and Fig. 1a. IMDb public snapshot, seven baseline relations, nonuniform compound lists stored as text | Accepted DBGEN facts and eight-table reference. SF 0.01 pilot, SF 1 integration/qualification and SF 10 formal. The reference columns are atomic under the fact model | Adapted |
| Direction and target stages | §3.2 and Fig. 1. Baseline NFNF → 1NF → 2NF → 4NF, 7/8/10/13 relations | Propose a reversible nested baseline and partial-FD stage. Separate 4NF contrast depends on genuine independent facts | Adapted |
| Actual highest form | §3.2 and Table 1. Baseline fails 1NF. The 1NF design includes partial FDs. The 2NF design is already BCNF, but fails 4NF. Highest form above 4NF was not evaluated | Report target and proven or conditional classification independently. No fabricated transitive or multivalued dependencies | Directly retained |
| Compound attributes | §3.2 and Fig. 1a–b. Remove host-table grouping and unnest text lists, then formulate relations | Introduce a recoverable order-line collection from existing facts since TPC-H has no native NFNF baseline | Adapted |
| FDs and candidate keys | §3.2 and Table 1. Identify determinants and candidate keys. Split title and person relations to remove two partial FD groups | Explicit minimal covers and closures grounded in business keys, with generator-only FDs analyzed separately | Adapted |
| MVDs | §3.2, Table 1 and Fig. 1c–d. Split title type/attribute, director/writer, and profession/known-for relations | Test independence and lossless recombination. The examined TPC-H products do not supply a defensible analogous stage | Adapted |
| Constraint enforcement | §§3.1–3.2. No PK/FK constraints defined, though Fig. 1 depicts logical references | Preserve accepted M2 eight-FK policy. Variant enforcement and comparable integrity checks require approval | Adapted |
| Indexes | §3.3. Candidate-key-based primary indexes and query-specific secondary indexes by schema | InnoDB clusters by PK. M2 has constraint-supporting indexes. Common secondary-index policy and JSON path indexing remain open | Unresolved |
| Workload | §§3.3, 5.3. Seven equivalent read-only tasks, branching by schema, based on conjectured IMDb use | Equivalent Q1–Q22 using the same parameters and output policies, with logical reconstruction tested before timing | Adapted |
| Query complexity | §3.5 and Figs. 3–4. Query trees, selections, tables and joins from plan analysis | Report logical input tables, joins and selections consistently, plus unnest nodes and actual plan operators separately | Adapted |
| Throughput | §3.6, Table 2, §4.3 and Fig. 5a. pgbench, fixed 48 clients, three one-hour runs per database | Same-machine read-only throughput remains optional pending design and feasibility. Define transaction unit and client scheduling | Unresolved |
| Storage and structural size | §3.4, Fig. 2. Catalog allocation with/without indexes, counts of tables and rows | Count base tables and rows, include member facts in nested counts, report clustered allocation including PK and secondary allocation separately | Adapted |
| Database creation | §3.6, Fig. 5d and §5.1. One bulk-creation measurement per derived schema, with natural IMDb baseline excluded | May time transformation, DDL, load, index builds and verification as distinct phases using common boundaries | Adapted |
| Energy | §3.6 and Fig. 5b–d. System-level powerstat measurement and energy per transaction | Excluded by approved scope | Excluded |
| Dependency redundancy and latency | §§3.4–3.6 focus on space, structural complexity, throughput, and power | Count redundant occurrences per determinant and attribute. Add latency distributions with explicit fetch boundary | Project-specific extension |
| Baseline comparability | §§5.2–5.3. Treat baseline as illustrative. Findings are workload-, dataset- and system-specific | Report NFNF contrast as illustrative because nesting and encoding introduce extra differences | Directly retained |

Figure 2 and §4.1 show that storage and row counts do not move together.
Figures 3–4 and §4.2 report more complex trees in many normalized cases.
Figure 5 and §§4.3–4.4 compare throughput and energy, including creation.
The paper's abstract and §4.1 report different percentage increases for
2NF → 4NF storage. This study does not use either percentage as a target.
The paper describes its supplement as containing DDL/load/index/query
scripts, configuration, and query plans in §§3.3–3.5. This is a
methodological reproduction under a different dataset, workload and DBMS.
[Taipalus v1](https://arxiv.org/html/2501.07449v1#S3)

## Preliminary MySQL controls

- Use one machine, engine version, collation, exact types, and identical
  source population and substitution set. Document schema-specific
  constraints, indexes and integrity work. Leave the accepted reference
  intact. Document a common minimal indexing policy and any optional
  matched workload-indexed comparison before building.
- InnoDB allocated clustered pages contain table records and PK structure.
  Report secondary allocation separately. JSON internal layout, page fill,
  off-page storage, PK suffixes in secondary indexes and free extents
  prevent catalog estimates or text serialization from being exact file
  sizes. Prefer consistent measurement boundaries and separate observations
  for individual JSON value sizes.
  [MySQL JSON storage](https://dev.mysql.com/doc/refman/9.7/en/json.html)
- For complexity, count logical base accesses per occurrence, explicit join
  and selection nodes, and expansion/reconstruction nodes. Count repeated
  aliases and correlated blocks consistently. Explain optimizer plans
  outside timing runs. Record rows read or expanded without treating them
  as static query complexity.
- Specify latency start/end, result fetch and verification boundaries,
  repeated runs, query order, cache/warm-up, concurrency and failure
  reporting. Keep correctness, instrumentation and timed retrieval
  distinct. If throughput is approved, use a fixed workload mix and record
  the completed logical operations per second. M2 setup and qualification
  timings are engineering diagnostics only.
- Dependency redundancy uses `rows per determinant minus one` for copies
  of the same fact, plus separately counted explicit anchors. Measure
  payload bytes and occurrences by dependent attribute. Identical
  balances, comments or dates across different determinants do not count.
  Storage and query timing cannot alone separate encoding, layout and
  constraint effects from normalization.
