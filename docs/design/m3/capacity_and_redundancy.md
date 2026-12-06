# Stage B redundancy and capacity model

## Counting rules

Each original key identifies one business fact in its original relation.
For order o let n(o) be its line count and let c(o) be the stored
occurrences of its eight nonkey header values as one fact. In S0 and
S2, c(o)=1. In residual-header S1, c(o)=n(o) for n(o)>0 and c(o)=1
otherwise. Thus with N orders, L lines and Z zero-line orders:

- Header fact occurrences = L+Z. Excess header facts = L+Z−N =
  sum over o of max(n(o)−1,0).
- Redundant nonkey occurrences = 8×(L+Z−N).
- Logical redundant payload bytes = sum over o of
  max(n(o)−1,0)×width(H(o)), using a documented canonical scalar UTF-8
  byte count with exact decimal/date spelling. For the worked inputs
  the DBGEN field spelling for H already has this form.
- Original-fact occurrences overall = original fact count plus excess
  header facts. Count line members in S0. Keep identifiers repeated
  to represent original relationships, array delimiters/escapes, and
  physical index or row metadata in separate accounts.

For the full-anchor alternative, c(o)=1+n(o), so excess copies are L,
excess nonkey values are 8L, and excess bytes equal the entire copied
H payload. Under the residual strategy, no-line orders contribute
exactly one fact and zero excess. Equal comments, dates, or amounts
across different original keys contribute zero redundancy. Attribute
copies are counted once against O even if a dependency derivation passes
through a common attribute. The fact-copy and scalar-copy metrics
describe the same redundancy at different granularities and must not
be added.

Total logical representation size is the sum of scalar UTF-8 payloads
plus the proposed JSON document byte lengths where applicable,
excluding external record delimiters. Logical excess is distinct from
allocated clustered table bytes, secondary-index bytes, and their
combined sum. InnoDB's clustered allocation already includes the PK
structure. Do not add another PK estimate to the total.

## Accepted input counts and worked examples

| Measure | SF 0.01 | SF 1 |
| --- | ---: | ---: |
| Original facts | 86,805 | 8,661,245 |
| Orders N | 15,000 | 1,500,000 |
| Lines L | 60,175 | 6,001,215 |
| Zero-line orders Z | 0 | 0 |
| S1 header occurrences | 60,175 | 6,001,215 |
| S1 excess header facts | 45,175 | 4,501,215 |
| S1 excess nonkey values | 361,400 | 36,009,720 |
| Header bytes copied on W | 5,776,469 | 588,198,619 |
| Participating original nonkey header payload | 1,436,929 | 146,729,951 |
| S1 estimated logical redundant bytes | 4,339,540 | 441,468,668 |
| S1 total original-fact occurrences | 131,980 | 13,162,460 |

The copied-header totals are the Gate 3A streamed width sums using
line count as a weight. The single-header totals come from this
stage's scan of ORDERS fields excluding O. At SF 1, 588,198,619 minus
146,729,951 gives 441,468,668 bytes. The equivalent A full-anchor
excess at SF 1 would be 6,001,215 header copies and 588,198,619
bytes. These figures do not predict physical allocation.

## Cardinality and logical width

Shared relation counts from the accepted [inventory](cardinality_and_resource_analysis.md#observed-populations-and-logical-widths)
apply to each schema: REGION 5/5, NATION 25/25, CUSTOMER
1,500/150,000, SUPPLIER 100/10,000, PART 2,000/200,000 and PARTSUPP
8,000/800,000, ordered SF 0.01/SF 1.

| Stage | Remaining relation rows SF 0.01 / SF 1 | Tables | Total top-level rows SF 0.01 / SF 1 | Total logical payload proxy SF 0.01 / SF 1 |
| --- | --- | ---: | ---: | ---: |
| S0 | J 15,000 / 1,500,000, with 60,175 / 6,001,215 nested lines | 7 | 26,630 / 2,660,030 | 12,058,178 / 1,236,106,104 bytes |
| S1 | W 60,175 / 6,001,215, Z 0 / 0 | 8 | 71,805 / 7,161,245 | 13,591,536 / 1,406,688,788 bytes |
| S2 | ORDERS 15,000 / 1,500,000, LINEITEM 60,175 / 6,001,215 | 8 | 86,805 / 8,661,245 | 9,324,204 / 975,442,330 bytes |

S0 raw-field estimate adjusts the Gate 3A ASCII JSON proxy by three
bytes per line for formatting integer quantity with two decimal
places. The average array is approximately 598/612 bytes, and the
mean lines per order are 4.012/4.001 with observed maximum seven.
Including the header, mean J payload is about 699/717 bytes. Mean W
payload is 199.7/207.6 bytes with observed maxima 260/270. S1 excludes
the entire participating ORDERS payload and adds W's nonkey header
copies. The table uses raw DBGEN spelling as the relational-width
proxy, as in Gate 3A. A later exact logical-byte measurement should apply
one canonical scalar spelling across stages. If scale-two quantity is
also used for relational payload, add 3L bytes to S1 and S2 in this
specific dataset. No residual-row width can be measured from these
populations. Its type bounds are the original header projection.

## SF 10 capacity and staging

For sensitivity only, multiplying the SF 1 payload proxies by ten
gives approximately 12.36 GB S0, 14.07 GB S1 and 9.75 GB S2. Raw
source files would be roughly 11.1 GB at the same multiplier. For
an illustrative physical scenario, scaling the accepted 1.61 GB
SF 1 table-and-index estimate by ten suggests about 16 GB for S2.
Applying the observed S2 allocation/payload ratio to S0 and S1
suggests roughly 20 and 23 GB. These assumptions do not account
for JSON off-page storage, extra row width, fewer line indexes in
S0, reconstructed-header work or distinct page fill. They are neither
forecasts nor upper bounds.

The accepted SF 1 load peaked at about 1.36 GB SQLite scratch.
A tenfold scenario alone suggests around 14 GB for one comparison.
Stage C should measure external ordering, emitted files, comparison
scratch, undo/redo, bulk staging, temporary query allocation and
minimum free disk separately. Streaming J by one order at a time and W
by a bounded merge of headers and lines can limit transformation
memory to active groups and batches. If the files need ordering, budget
external sort and merge runs proportional to the transformed stream.
On-disk emitted copies may require another full logical representation.
Completed allocations, source and scratch should be budgeted together.

Keeping three physical variants concurrently might use roughly 59 GB
for table/index estimates alone in the illustrative scenario. A
sequential design can retain one verified reference and one active
variant and export its evidence, reducing concurrent allocation.
Any reuse or deletion of an experimental schema needs explicit
approval, an evidence manifest and a restoration plan. Load order and
cache conditioning must be controlled regardless of coexistence.

Before SF 10, run an authorized **SF 1 capacity trial** for S0 and S1.
Record actual serialized maximum and allocation, index footprint,
stage-wise wall time, client/server memory, scratch peaks, log or
tablespace growth where observable, and free-disk minimum. Reconstruct
all facts, measure expansion and header-grouping intermediates, and
validate rollback/restart. Confirm stop floors and whether sequential
operation, larger scratch volumes, or a separate load strategy are
needed before choosing the SF 10 plan. Gate 3A's historical free-disk
reading is evidence of that time, with no guarantee of future capacity.
