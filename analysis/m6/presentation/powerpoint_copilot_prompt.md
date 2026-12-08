# Copy this entire prompt into PowerPoint Copilot

Create an English, widescreen 16:9 academic presentation for an Advanced Database final project. Use the exact 15 main slides in the order provided, followed by up to six optional backup slides labeled A1–A6. The main talk is approximately 13 minutes 20 seconds. Exclude the appendix from the timed talk. Use the supplied content directly. Do not summarize a manuscript or browse for substitute content.

Use a minimalist brown academic theme. Use #F8F5F0 for the off-white background, #3E2723 for titles and dark accents, #795548 for primary accents, #BCAAA4 for light rules or boxes, and a dark neutral body color. Use one sans-serif family such as Aptos. Aim for 34–40 pt titles and 20–24 pt body text, with consistent margins and slide numbers. Use small footer text only for source lines or section names. Prefer short statements, small tables, and large callouts. Keep slide bodies in English and keep speaker notes off the slides. Skip decorative illustrations, photos, gradients, 3D charts, ornamental icons, and complex animations.

Treat the “Main message” as the key takeaway. Use the listed bullets, rows, and captions on the slide. Use layout and interpretation instructions only to place and annotate content. Do not insert an extra “main message” label or duplicate a takeaway already expressed by the title or bullets. Preserve all project metadata placeholders. Keep dense figures wide and preserve original figure colors, legends, axes, labels, markers, and values. Fit the full image in the slide without cropping, stretching, recoloring, or overlaying text.

Use only the exact matching original figure if it is actually available in the provided materials. If it is unavailable, reserve a plain outlined rectangle at the specified width and native aspect ratio, labeled with the exact PNG filename. Repository paths are reference identifiers and might not be available to PowerPoint. Never redraw, approximate, substitute, or generate a research chart or schema illustration. Keep the provided caption separate from the placeholder. The presenter will insert the original PNG from build/m6/paper-figures/ manually when needed.

Do not invent measurements, graphs, research contributions, citations, statistical significance, author or course metadata, or completed experiments. Report observed min–max ranges rather than confidence intervals. Keep measured latency, formal equal-work throughput, and fixed-window feasibility separate. Keep timeout and missing-value labels. The workload is TPC-H-derived. Do not claim official TPC-H compliance, a novel normalization algorithm, a steady-state or concurrent rate, a confirmed timeout root cause, or a universal ranking. Use “deferred” for work that was not carried out.

# Slide inventory and exact English content

## Main slides

### 1 — The Impact of Database Normalization on Storage Efficiency and Data Redundancy

**Main message:** Three representations of the same order facts can have different storage and performance costs.

- Advanced Database final project
- [Author names in approved order] · [Affiliation or institution]
- [Course section] · [Presentation date]

**Layout and density:** Quiet title slide with the title on two or three lines, one subtitle, and two metadata lines. **Figure:** None. **Caption:** None.

### 2 — Why representation matters

**Main message:** Storing a fact once can affect both the storage footprint and the work needed to retrieve it.

- Flattening repeats order headers across line items.
- Decomposition stores one header per order and reconnects it to its lines when a query needs both.
- Nesting keeps the header once and retrieves lines through JSON expansion.
- Storage savings and analytical performance can favor different designs.

**Layout and density:** Four short statements grouped under “Stored facts” and “Query work.” **Figure:** None. **Caption:** None.

### 3 — From IMDb to TPC-H-derived workloads

**Main message:** We adapt Taipalus’s comparative method to another database engine, dataset, and timing protocol.

| Dimension | Taipalus (2025) | This study |
| --- | --- | --- |
| Data and engine | IMDb · PostgreSQL 16.1 | TPC-H-derived · MySQL 9.3.0 |
| Logical designs | Text-list baseline, 1NF, 2NF design satisfying BCNF, and 4NF | Nested S0, atomic flattened S1, decomposed S2 |
| Read workload | Seven queries, 48 clients, three fixed one-hour runs per design | 22 query identities, one client, three measured repetitions per condition |
| Throughput boundary | Fixed duration | Complete offered workload |

**Layout and density:** Four-row comparison table with short cells. **Figure:** None. **Caption/source line:** “Toni Taipalus, arXiv:2501.07449v1 (2025). TPC Benchmark H Standard Specification, rev. 3.0.1 (2022).” Link to https://arxiv.org/abs/2501.07449v1 and https://www.tpc.org/tpc_documents_current_versions/pdf/tpc-h_v3.0.1.pdf. **Interpretation:** Methodological adaptation. Absolute rates are specific to each study’s workload, environment, and client count.

### 4 — Six research questions

**Main message:** Storage and repeated facts are the primary questions. Query behavior supports the comparison.

- **Primary** · RQ1 Physical storage efficiency · RQ2 Targeted logical redundancy
- **Supporting** · RQ3 Logical complexity and default execution plans · RQ4 Single-client query latency
- **Supporting** · RQ5 Single-client complete-workload throughput · RQ6 Differences between SF 0.01 and SF 1

**Layout and density:** Two unequal columns. Give RQ1/RQ2 larger type and more space. **Figure:** None. **Caption:** None.

### 5 — Three equivalent representations

**Main message:** The order key determines eight non-key header fields, so S1 repeats one order fact across its line rows.

- **S0 nested:** One order row with a typed JSON line array.
- **S1 atomic flattened:** One row per line. A residual-order table preserves orders without lines.
- **S2 decomposed:** One header per order and a separate line relation.
- The order key is a proper subset of S1’s line key. S2 removes the measured partial-dependency duplication.

**Layout and density:** Full-width figure with a compact four-line strip below. **Figure:** `01-schema.png` or `01-schema.pdf`, 2208×784 (2.82:1), centered at approximately 90% slide width. **Caption:** “Equivalent order and line facts, including orders without lines.” Keep arrows, all three designs, shared tables, and residual-order handling visible. Discuss this particular nested representation without making a general claim about JSON and 1NF.

### 6 — Experimental setup

**Main message:** Six qualified databases compare the same underlying facts within each scale.

- Native Windows host · 20 logical CPUs · MySQL 9.3.0 / InnoDB · 128 MiB buffer pool.
- TPC-H package and specification rev. 3.0.1. The DBGEN/QGEN generator header identifies 3.0.0.0.
- Two scales × three designs: SF 0.01 and SF 1, each with S0, S1, S2.
- Canonical reconstruction: 86,805 rows at SF 0.01 and 8,661,245 at SF 1.
- Q01–Q22, one client. TPC-H-derived academic study.

**Layout and density:** Left “Environment” stack and right two-by-three textual inventory. **Figure:** None. **Caption/source line:** “TPC Benchmark H Standard Specification, rev. 3.0.1.”

### 7 — What we measured

**Main message:** Per-query latency and complete-workload throughput answer different timing questions.

- **Storage and redundancy:** Clustered/data plus secondary-index allocation. Count excess order headers, repeated non-key fields, and canonical payload bytes separately.
- **Complexity:** Unweighted logical categories and separate default physical-plan evidence.
- **Latency:** Successful SELECT + complete fetch. Warm-ups and timeouts stay outside the successful median.
- **Throughput:** Correct successful operations ÷ complete-workload makespan. Elapsed time includes validation, lifecycle work, and observed timeouts.
- **Controls:** Three measured repetitions, common 900 s SELECT timeout, one client, exact typed result checks, and naturally warmed execution. Throughput had no dedicated warm-up.

**Layout and density:** Two timing columns and a narrow control strip. **Figure:** None. **Caption:** None. Keep the rate formula large. Mention SF 1 supplied-answer qualification and canonical verification orally.

### 8 — Physical allocation declines from S1 to S2

**Main message:** S1 occupied the most space at both scales. The S0/S2 storage ranking reversed.

- **SF 0.01:** S0 18,087,936 B · S1 25,247,744 B · S2 19,169,280 B.
- **SF 1:** S0 1,660,239,872 B · S1 2,235,138,048 B · S2 1,608,531,968 B.
- **S1 → S2 savings:** 24.08% at SF 0.01 · 28.03% at SF 1, using S1 allocation as the denominator.
- S0 used fewer bytes than S2 at SF 0.01 and more at SF 1.

**Layout and density:** Full-width chart with two compact exact-byte rows and two percentage callouts. **Figure:** `02-storage.png` or `02-storage.pdf`, 2208×1024 (2.16:1), about 88% width. **Caption:** “InnoDB allocation in MiB, with clustered/data and secondary indexes shown separately. Panels use different vertical ranges.” Keep zero baselines, axes, and stacked components visible. 1 MiB = 1,048,576 B. Use decimal MB/GB only when explicitly labeled.

### 9 — Decomposition removes the measured header copies

**Main message:** The order-header dependency predicts the excess that S2 removes.

| Targeted S1 excess | SF 0.01 | SF 1 |
| --- | ---: | ---: |
| Order-header copies | 45,175 | 4,501,215 |
| Non-key occurrences | 361,400 | 36,009,720 |
| Repeated canonical payload | 4,339,540 B | 441,468,668 B |

**Closing line:** “S2 removes these measured excess copies. Canonical payload counts encoded fact bytes; allocation counts engine pages.”

**Layout and density:** Chart above a three-row table. **Figure:** `04-redundancy.png` or `04-redundancy.pdf`, 2208×1024 (2.16:1), about 82–86% width. **Caption:** “Targeted S1 order-header copies and their canonical payload.” Keep both units and scale labels visible.

### 10 — Complexity changes in composition

**Main message:** The representation changes the mix of joins, derived relations, subqueries, and JSON work.

- **S0 / S1 / S2:** Relational joins 42 / 42 / 51.
- **S0 / S1 / S2:** Derived relations 25 / 12 / 6. Nested SELECT blocks 27 / 22 / 19.
- S0 used 20 JSON expansions. S1 used four DISTINCT modifiers and three set operations.
- 66 logical query–design vectors and 132 default physical plans. Optimizer estimates describe planned access.

**Layout and density:** Full-width chart above a four-line comparison. **Figure:** `06-complexity.png` or `06-complexity.pdf`, 2208×1072 (2.06:1), about 86% width. **Caption:** “Selected unweighted structural counts across 22 identities.” Keep category labels and schema hatching visible. Do not combine categories into a weighted score.

### 11 — Query latency: S2 wins the most medians

**Main message:** S2 had the most fastest-query medians at both scales, with six measured SF 1 S0 timeouts.

- 396 measured attempts · 390 correct successes · 6 timeouts.
- **Fastest medians, S0 / S1 / S2:** 1 / 6 / 15 at SF 0.01 and 5 / 8 / 9 at SF 1.
- **Correct measured attempts:** 66/66 for each pilot design. At SF 1: 60/66 for S0 and 66/66 for S1 and S2.
- **Unavailable cells:** SF 1 S0 Q17 and Q20 each timed out in all three measured repetitions.

**Layout and density:** Full-width heatmap above a compact four-line summary. **Figure:** `08-latency-sf1.png` or `08-latency-sf1.pdf`, 2208×656 (3.37:1), 92–94% width. **Caption:** “Successful SF 1 SELECT/fetch medians in ms. × marks no successful median.” Keep Q17/Q20 markers, log colorbar, design labels and all query IDs visible. Never plot timeout limits as successful latency.

### 12 — Equal-work throughput: S1 leads at SF 1

**Main message:** At SF 1, S1’s median successful rate was 1.981× S2’s by ratio of group medians.

- **Offered work per run:** 440 operations at SF 0.01 (20 cycles) and 22 at SF 1 (one cycle). Three repetitions per schema–scale condition.
- **18 runs:** 4,158 offered and admitted · 4,151 correct successes · 7 timeouts.
- **Median correct ops/s, S0 / S1 / S2:** SF 0.01: 2.10242 / 31.70339 / 32.04581. SF 1: 0.008784 / 0.106808 / 0.053903.
- Pilot S1 and S2 ranges overlap. The SF 1 S0 timeouts were Q17 and Q20 in each repetition, plus Q9 in repetition three.

**Layout and density:** Chart above concise accounting and a two-row median strip. **Figure:** `11-throughput.png` or `11-throughput.pdf`, 2208×1024 (2.16:1), about 84–88% width. **Caption:** “Correct operations per second for complete one-client workloads. Error bars show observed minimum–maximum ranges across three repetitions. Dots show individual runs.” Preserve both log axes and markers. The median of matched repetition ratios is 1.985× and is a distinct statistic.

### 13 — Storage and throughput favor different designs

**Main message:** At observed SF 1 group medians, S1 and S2 are nondominated and S2 dominates S0.

- **S2:** Lowest SF 1 allocation, 1,608,531,968 B. Median 0.053903 correct ops/s.
- **S1:** Highest SF 1 median rate, 0.106808 correct ops/s. Allocation 2,235,138,048 B.
- **S0:** 1,660,239,872 B and 0.008784 correct ops/s. S2 uses fewer bytes and completes more correct operations per second.
- At SF 1, S2 won 9 fastest query medians and S1 won 8. Makespan reflects the magnitude of time differences, overhead, and timeout exposure.

**Layout and density:** Two-panel chart above four short findings. **Figure:** `13-tradeoff.png` or `13-tradeoff.pdf`, 2208×1024 (2.16:1), about 86–90% width. **Caption:** “Observed allocation versus successful one-client throughput medians. Pareto comparison applies only to these two metrics at SF 1.” Preserve the SF labels, log throughput axes and design markers.

### 14 — Limits and future work

**Main message:** The evidence describes two scales, one engine and host, and one client.

- Two tested scales, MySQL 9.3.0, three repetitions, and naturally warmed caches.
- A 900 s timeout censors successful latency. Throughput includes elapsed timeout time.
- Equal-work throughput uses different cycle counts by scale. Background verification activity was not isolated.
- Deferred: SF 10, concurrent throughput, controlled optimizer sensitivity, and broader environments or workloads.

**Layout and density:** Two columns for measured scope and future work. **Figure:** None. **Caption:** None. Keep limitations visible during oral explanation.

### 15 — Conclusion: choose the representation for the objective

**Main message:** The best observed design depends on whether the priority is avoiding repeated facts, minimizing storage, or completing more analytical work per second.

- Decomposition removed the measured order-header duplication and reduced allocation from S1 at both scales.
- Logical complexity shifted among joins, nested operations, and JSON work.
- Performance depended on the representation, query, and tested scale.

**Layout and density:** One large takeaway and three restrained supporting lines. **Figure:** None. **Caption:** None.

## Optional appendix slides · outside the timed talk

### A1 — Native JSON and serialized UTF-8

**Main message:** Native document storage and canonical serialized bytes describe representation overhead.

- SF 0.01: 8,975,249 B serialized and 10,238,749 B native (+14.08%).
- SF 1: 918,506,406 B serialized and 1,044,530,706 B native (+13.72%).
- Overhead = (native − serialized) ÷ serialized. Page allocation remains a separate metric.

**Layout and density:** Full-width chart and three lines. **Figure:** `05-native-json.png` or `05-native-json.pdf`, 2208×1024 (2.16:1), about 87% width. **Caption:** “S0 JSON representation size in MiB.” Keep headers and both bars per scale visible.

### A2 — Pilot latency by query

**Main message:** All pilot measured queries completed correctly, with 66 successes per design.

- Show successful SELECT/fetch medians for all three designs and 22 identities.
- Fastest pilot medians: 1 / 6 / 15 for S0 / S1 / S2.

**Layout and density:** Full-width heatmap and two short lines. **Figure:** `07-latency-sf001.png` or `07-latency-sf001.pdf`, 2208×656 (3.37:1), 92–94% width. **Caption:** “SF 0.01 successful median latency in ms.” Keep all query IDs and the log colorbar.

### A3 — Relative latency against S2

**Main message:** The ratio compares the same query and scale using successful medians.

- Positive log₂(design / S2) means slower than S2. Negative means faster. Zero means equal.
- × marks an unavailable relative value. SF 1 S0 Q17 and Q20 had no successful medians.

**Layout and density:** Full-width two-scale chart and two short lines. **Figure:** `09-relative-latency.png` or `09-relative-latency.pdf`, 2208×1216 (1.82:1), approximately 76–80% width. **Caption:** “Log-ratio of successful medians to matched S2.” Preserve the signed colorbar, query IDs, and missing markers.

### A4 — Correctness and representative queries

**Main message:** Canonical and typed comparisons support semantic equivalence. Timing differences remain query-specific.

- SF 1 reference qualification used supplied answers. All designs reconstructed the verified canonical facts.
- **Q6 SF 1 medians, S0 / S1 / S2:** 6.872 / 2.314 / 1.793 s, with zero relational joins in all designs.
- **Q15 SF 1 medians:** 13.403 / 4.965 / 3.956 s. All 189 throughput Q15 lifecycles passed independent absence and ownership checks.
- Default access plans suggest mechanisms to investigate; timeout occurrence alone cannot establish a cause.

**Layout and density:** Verification on the left, two query cases on the right. **Figure:** None. **Caption:** None.

### A5 — Why the fixed window remained feasibility evidence

**Main message:** The SF 1 S0 window did not cover the complete workload.

- 8 distinct identities admitted and 6 completed correctly inside measurement.
- Q20 timed out inside the window. Q17 timed out during drain.
- The formal design offered each query in each prescribed cycle. Keep the two measurement regimes separate.

**Layout and density:** Two large coverage numbers above three short lines. **Figure:** None. **Caption:** None.

### A6 — Complete-workload makespan

**Main message:** Runtime accounts for all offered operations and confirmed timeout exposure.

- SF 0.01: 440 operations per run across 20 cycles. SF 1: 22 operations per run across one cycle.
- SF 1 S0: 2,273.88–3,072.73 s. S1: 204.32–206.47 s. S2: 398.03–408.83 s.
- Each point corresponds to a formal repetition or its group median. Error bars represent the observed range.

**Layout and density:** Full-width chart and three short lines. **Figure:** `12-makespan.png` or `12-makespan.pdf`, 2208×1024 (2.16:1), about 88% width. **Caption:** “Measured makespan in seconds on log axes. The offered counts differ across the two scales.” Preserve repetition points and median markers.
