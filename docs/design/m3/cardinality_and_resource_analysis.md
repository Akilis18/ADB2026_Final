# Cardinality and resource feasibility

This document preserves Gate 3A measurements and rejected designs.
The [Stage B capacity model](capacity_and_redundancy.md) recalculates
counts and payloads for the residual-header S1 design.

An offline Python scan verified the accepted manifests and file hashes
with `scripts.tpch_pilot.artifacts`. It scanned the eight `.tbl` inputs
at each scale, grouped adjacent lines by order, accumulated per-country
memberships separately, and compared packed offer keys with line
references. It did not materialize a Cartesian product.

## Observed populations and logical widths

Widths are means and maxima of the sum of ASCII field bytes per row,
excluding pipes and line endings. These logical proxies exclude
InnoDB metadata, binary types, CHAR padding, and indexes.

| Relation | SF .01 rows | SF 1 rows | SF .01 mean / max bytes | SF 1 mean / max bytes |
| --- | ---: | ---: | ---: | ---: |
| REGION | 5 | 5 | 73.8 / 122 | 73.8 / 122 |
| NATION | 25 | 25 | 84.0 / 126 | 84.0 / 126 |
| SUPPLIER | 100 | 10,000 | 130.0 / 180 | 132.9 / 185 |
| CUSTOMER | 1,500 | 150,000 | 151.7 / 210 | 153.3 / 214 |
| PART | 2,000 | 200,000 | 108.6 / 128 | 110.7 / 138 |
| PARTSUPP | 8,000 | 800,000 | 139.2 / 214 | 142.7 / 218 |
| ORDERS | 15,000 | 1,500,000 | 100.6 / 138 | 104.6 / 142 |
| LINEITEM | 60,175 | 6,001,215 | 103.7 / 129 | 109.6 / 136 |
| Total | 86,805 | 8,661,245 | 9,324,204 total bytes | 975,442,330 total bytes |

At SF .01/SF 1, respectively: orders without lines 0/0, customers
without orders 500/50,004, parts without offers 0/0, suppliers without
offers 0/0, and offers without sales 4/459. These are observations.
Maximum orders per customer were 32/41. Orders averaged
4.012/4.001 lines and the maximum was seven in both. Line-count
histograms by line count 1–7 were `2100,2183,2091,2188,2117,2148,2173`
and `214172,214434,214379,213728,214217,214449,214621`.

## Candidate estimates

All omitted per-relation counts follow the preceding inventory. A0
and B0 have unchanged ORDERS header counts and no top-level LINEITEM.
Line members still number 60,175/6,001,215. A1 and B1 have the
original count for every table. R is the single conditional normal-form
endpoint.

| Representation | Tables | Top-level rows SF .01 / SF 1 | Payload bytes SF .01 / SF 1 | Largest affected row proxy |
| --- | ---: | ---: | ---: | --- |
| R | 8 | 86,805 / 8,661,245 | 9,324,204 / 975,442,330 | See inventory |
| A0 order array | 7 | 26,630 / 2,660,030 | 11,877,653 / 1,218,102,459 | Header plus array no more than 1,256 / 1,304 bytes using observed individual maxima |
| A1 enriched LINEITEM | 8 | 86,805 / 8,661,245 | 15,100,673 / 1,563,640,949 | Mean 199.7 / 207.6, observed max 260 / 270 |
| B0 order array and enriched PARTSUPP | 7 | 26,630 / 2,660,030 | 12,718,617 / 1,302,287,379 | Same array and enriched offer as B1 |
| B1 enriched PARTSUPP | 8 | 86,805 / 8,661,245 | 10,165,168 / 1,059,627,250 | Mean 244.3 / 248.0, observed max 332 / 349 |
| Customer nesting, screened alternative | 6 | 11,630 / 1,160,030 | Codec-specific, adds a second wrapper and omits inherited keys | At most 32/41 observed order members, each up to seven lines |

The order payload proxy uses compact JSON nested arrays and quotes
each inner scalar from its ASCII spelling. An inner array of k scalars
costs `1 + 3k + sum(length + escape growth)` bytes. Escaping counts
backslash and double quote growth in the printable ASCII inputs.
Exclude the inherited order key. A nonempty outer array costs one byte
plus the summed inner array lengths plus one byte per member. An empty
array costs two bytes. Quoting integers is a size assumption. The
observed arrays total **8,794,724 / 900,502,761** bytes, mean
**586.3 / 600.3** per order and max **1,118 / 1,162**. Add these to R after
subtracting LINEITEM payload. Identical JSON in TEXT has the same
textual bytes. Binary JSON and named objects need distinct measurement.
For customer nesting, the per-order payload/array bound × observed
maximum orders per customer gives roughly 41 / 54 KB maximum scenarios
plus the customer header and separators. Actual document widths and
physical allocations are unmeasured.

A1 adds **5,776,469 / 588,198,619** bytes by summing the eight nonkey
header widths once per line. With ORDERS retained, this means
60,175 / 6,001,215 extra header fact copies and
481,400 / 48,009,720 extra scalar occurrences. B1 adds
**840,964 / 84,184,920** bytes by summing the part descriptors once
per offer, or **64,000 / 6,400,000** extra scalar occurrences.
Arrays inherit the order key and create no additional line facts.

## Bounded MVD screening estimates

| Constructed relation | Formula | SF .01 rows | SF 1 rows | SF 10 scenario |
| --- | --- | ---: | ---: | ---: |
| Nation customers × suppliers | Sum per nation of customer count × supplier count | 5,929 | 60,000,414 | About 6 billion if both populations scale 10× and proportions hold |
| Part offers × same-part sales | Sum per part of offer count × line count. Four offers per part in these inputs | 240,700 | 24,004,860 | About 240 million with four offers and roughly 60 million lines |
| Order-line self-grid | Sum per order of line count squared, including self-pairs | 301,389 | 30,012,985 | About 300 million with similar line proportions |

The largest nation accounts for 434 / 2,611,794 hypothetical pairs.
The self-grid would add its listed rows to A0, A1 and S2 when original
fact anchors are retained. Three INTs per nation pair suggest about
**72 GB** at SF 10 before row and index overhead. The order grid is
roughly **3.6 GB**, and the offer grid at least **3.8 GB**, for key-only
numeric payload. All three amplify joins and can multiply aggregates.
These are estimates for rejected designs.

## SF 10 feasibility

The workspace volume had **190,773,080,064 free bytes (177.7 GiB)** at
the scan. M2 SF 1 clustered and secondary allocations were
1,344,372,736 and 264,159,232 bytes, about **1.61 GB combined**. The
measured SF 1 load sampled about 1.36 GB peak SQLite scratch.

For budget screening, scaling SF 1 payloads by ten yields about
**9.75 GB R, 12.18 GB A0, 15.64 GB A1, 13.02 GB B0, and 10.60 GB B1**
logical proxies. Raw reference data would be around **11 GB** in this
scenario. Applying the reference's observed allocation-to-proxy ratio
(about 1.65) gives a sensitivity scenario of roughly 16–26 GB per
viable schema, or roughly 50–62 GB for an endpoint and two stages.
This ratio is unmeasured for the variants. Off-page storage, index
strategy, fill and width distribution may change allocation materially.
These figures are neither physical measurements nor upper bounds.

Stream by order or part key. A can group adjacent source lines or use
disk-backed key ordering. B can use a part lookup or bounded external
merge. Reserve room for transformed artifacts, exact comparison scratch,
undo/redo, temp files and coexisting schemas. At the tenfold row
scenario, tens of GB of temporary headroom is a planning allowance
based on measured SF 1 scratch plus uncertainty, with actual
requirements unverified. JSON expansion and correlated scans can
raise memory and temporary allocation. Both A and B appear plausible
for staged pilots. SF 10 coexistence, loading and query runtime remain
conditional on measured pilots and approved resource controls.
