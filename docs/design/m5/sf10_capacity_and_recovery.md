# SF 10 capacity and recovery proposal

## Current environment and retained evidence

The bounded read-only snapshot on 2026-12-06 found an Intel Core
i7-12700K, 12 physical cores, 20 logical processors, Windows NT
10.0 build 26300, and 68,470,730,752 bytes of physical memory,
32,124,207,104 available. MySQL is 9.3.0. Workspace, data directory
and MySQL temporary directory all resolve to C:, with 184,338,415,616
bytes free (171.68 GiB). Data is under the MySQL 9.3 Data directory
in ProgramData. MySQL tmpdir is under the Windows NetworkService
profile and InnoDB temp data uses ibtmp1:12M:autoextend.

The InnoDB buffer pool is 128 MiB, redo capacity 100 MiB, packet
64 MiB, page size 16 KiB, tmp_table_size 434,110,464 bytes, and
temptable_max_ram 1 GiB. max_connections is 151. The loader session
uses REPEATABLE READ, enabled FK checks, div_precision_increment 4,
and ONLY_FULL_GROUP_BY, STRICT_TRANS_TABLES, NO_ZERO_IN_DATE,
NO_ZERO_DATE, ERROR_FOR_DIVISION_BY_ZERO and NO_ENGINE_SUBSTITUTION.
The observed default optimizer has derived_merge and materialization
enabled and subquery_to_derived disabled. Capture the full optimizer
string again in every formal configuration manifest. Experimental
tables use utf8mb4_0900_bin. The global server default collation
observation is utf8mb4_0900_ai_ci.

Existing SF 1 clustered-plus-secondary allocations for S0/S1/S2
were 1,660,239,872 / 2,235,138,048 / 1,608,531,968 bytes. The three
SF 0.01 allocations total 62,504,960 bytes. The local data directory
contained 1,120,023,860 bytes of project data files and the build tree
52,443,781 bytes at sampling. Existing usage is already reflected in
the free-space observation. The SF 1 raw source is 1,109,354,375 bytes.
SF 1 scratch peaked at a sampled 1,130,250,240 bytes on both variants,
and the largest sampled runner working set was about 121 MB.
S0/S1 load-window global redo deltas were roughly 1.76/2.81 GB.
Use Windows volume, available-memory and process counters, MySQL
session sort/temp counters, InnoDB status, and independent sampling.
Server temp and undo peaks were not directly measured.
[M4 SF 1 evidence](../../milestones/M4_query_equivalence.md#gate-4c-final-closure)

## Additional free-space model

The lower column is a planning scenario, without a guarantee.
The expected column preserves the 150 GiB shared-volume screen.
Every entry is additional GiB. Disk-backed source validation and
reconstruction run in separate phases and share one scratch reserve.
The transient transaction allowance and untouched reserve have
different purposes.

| Component | Lower | Expected | Conservative |
| --- | ---: | ---: | ---: |
| Raw source plus generated queries and logs | 11 | 13 | 16 |
| S0 persistent | 16 | 20 | 24 |
| S1 persistent | 21 | 27 | 33 |
| S2 persistent | 16 | 20 | 24 |
| Max of source-validation and full-reconstruction scratch | 11 | 16 | 22 |
| SQL temporary-space allowance | 4 | 8 | 16 |
| Undo and other transient transaction growth | 8 | 16 | 24 |
| Untouched free and rollback reserve | 20 | 30 | 40 |
| **Total** | **107** | **150** | **199** |

Simple tenfold SF 1 screens give 11.09 GB raw and 16.60 / 22.35 /
16.09 GB persistent for S0/S1/S2 before allowance. Reserve up to
256 MiB within the raw/artifact line for query files, plans and logs;
disallow a second full SF 10 copy under this budget. Scratch includes
SQLite indices and journals with a bounded cache. Inspect source-key
index and full-row reconstruction growth separately before accepting
the shared allocation. Monitor any materialization spills outside
SQLite. Global redo deltas extrapolate to write-volume observations
around 17.6 / 28.1 GB, not new occupied log space. Sustained pressure
on the recycled 100 MiB log can still delay writes and rollback.

Target 1 GiB for the transformation or verification client and
at least 8 GiB available host memory before a trial. The current
batch cap is 500 rows and the smaller of 4 MiB and half the packet
limit. Client memory is bounded by one order, a batch, and the cache.
Reserve at least 8 GiB free host memory before concurrency escalation,
track per-worker client memory, shared server temp memory and spill,
and stop escalation if the floor cannot be maintained. The initial
disk stop floor is 30 GiB for SF 10, with earlier stopping if trends
threaten the rollback reserve. Recommend a 4 GiB available-memory
runtime floor and a 16 GiB shared verifier scratch ceiling before
an approved monitor rehearsal. Floors and peak assertions require
live validation.

The sampled volume meets the expected screen by about 21.7 GiB,
and falls short of the conservative scenario. Construct one schema
at a time, retaining S2, then S0, then S1. Reassess measured headroom
after every phase. Retaining all three after sequential construction
enables direct live comparison and consistent cache protocols, and
avoids reload-based timing confounds. If retention fails the space
review, stop and seek separate volume or strategy approval. Preserve
all existing datasets and databases and materialize no benchmark
results from incomplete schema populations.

## Future generation and validation

The accepted immutable vendor inventory and copied executable hashes
were checked. DBGEN SHA-256 is
1ef139a20f6c0e44caae241c96460210863aa1fc498a473a7867a610e10ce37c.
QGEN SHA-256 is
5a9c645b352cf6cdd182cfd37135aa99f4fd2750c611fb8a78500ae7360a334a.
Preserve the original toolkit and distribution/template fingerprints.
Run these commands only after separate permission and fresh capacity
checks:

```powershell
& .venv/Scripts/python.exe scripts/generate_tpch.py --scale-factor 10 --approved-sf10-generation
& .venv/Scripts/python.exe scripts/validate_tpch.py --scale-factor 10
```

The generator invokes DBGEN with -b pointing to copied dists.dss
and -s 10. For each Q1–Q22 it invokes QGEN with -b, -s 10,
-r 1729, -l qNN.parameters.tsv and the query number. The wrapper
sets DSS_PATH and DSS_QUERY, uses LC_ALL=C, and refuses nonempty
output destinations. Do not reuse the SF 1 default substitutions.
The validator streams records into disk-backed PK/FK checks and
verifies part-supplier counts, contiguous 1–7 lines per order,
Q11 threshold 0.0000100000 and all substitution logs. Pin the
resulting manifest SHA-256 plus all bound file hashes before loading.
The standalone generator's 30 GiB floor is an additional guard;
apply the stricter project capacity screen before invocation.

Expected REGION/NATION 5/25, SUPPLIER 100,000, CUSTOMER 1,500,000,
PART 2,000,000, PARTSUPP 8,000,000 and ORDERS 15,000,000.
LINEITEM is approximately 60 million and total about 86.6 million.
Use the validated exact LINEITEM count and original key ranges
from future output. Derive S0 and S1 physical counts from that
manifest and original participation. Verify every file hash
again before accepting a database load.

## Loading, verification and recovery decision

Prepare exact mappings S2 tpch_original_sf10, S0 tpch_s0_sf10 and
S1 tpch_s1_sf10. Existing pilot and SF 1 database commands reject
these targets. Stage A2 implemented a separate construction adapter.
It verifies the pinned source manifest and files, builds canonical
expected rows in disk-backed order, and requires their separately
pinned profile for loading and verification. The adapter exposes
profile, load, verify and reconcile commands. Its live gate remains
closed, including when a confirmation flag is present.

For S2 reuse the accepted schema, reader, typed conversion, FK and
strict-mode checks. Replace row-only INSERT batching with the
SF 1 packet-aware generator, pin manifest/files and compare ordered
canonical bytes from disk-backed expected rows. Count customers
without orders using a disk-backed source identity set or accepted
canonical participation scans. No acceptance based on counts alone.
For S0 and S1 reuse the bounded grouping, approved exact JSON encoding,
2,048-order typed windows, and incremental canonical hashes.
Stream S1 distinct wide headers and residuals into a single-use keyed
comparison to enforce disjointness and consistent copies. Parameterize
the accepted SF 1 count and participation assumptions with validated
SF 10 inputs. Keep memory and statement sizing bounded.

The future command sequence is provision and verify exact empty
target, acquire advisory lock, inspect frozen source and resource
manifest, load S2, complete precommit and independent postcommit
verification, then repeat separately for S0 and S1. Recheck headroom
between targets. Every variant must reconstruct all eight original
relations against the same accepted source and S2 hashes before use.

Prefer one atomic data transaction per schema only after a reviewed
SF 10 rollback rehearsal demonstrates sufficient headroom and bounded
time. DDL may durably precede the data transaction. Acquire a
cooperating lock and maintain source pin, FK enforcement, exact empty
target and resource checks. Verify all rows before commit and persist
a manifest-bound fsynced commit intent. On interruption or lost
acknowledgment, preserve DDL and reports, reconcile live state
read-only, and avoid automatic drop, truncate, resume or reload.
Independently verify after confirmed commit.

A separately approved fallback would transact deterministic bounded
primary-key ranges in dependency order, with a checkpoint for each
range in the same transaction as its data. Durable progress would bind
schema fingerprint, manifest, relation, range, exact counts and hashes.
Resume only a continuous verified prefix; verify ambiguous ranges
read-only and fail on disagreement. Primary keys and exact range
ownership prevent duplicates. A distinct completion marker would
require final full verification before any query qualification.
This fallback changes atomicity and needs a design review, a durable
progress store and dedicated failure tests before adoption.

## Stage A2 resource gates and exact command sequence

The refreshed shared-volume snapshot found 184,312,504,320 bytes free
and 32,644,640,768 bytes of available physical memory. Retain the
107 / 150 / 199 GiB planning scenarios. The 150 GiB overall screen
applies before generation. After each write phase recheck available
space, accounting for the source and prior databases already on
disk. Apply these proposed phase floors as additional *current*
free disk at that point, not as cumulative footprints.

| Phase | Minimum free disk at start | Basis |
| --- | ---: | --- |
| Generate and retain SF 10 source | 150 GiB | Whole-project screen including later reserves |
| Validate source/profile | 54 GiB | 16 GiB scratch, 8 GiB phase margin, 30 GiB recovery reserve |
| Construct S2, including precommit verification | 137 GiB | 67 GiB remaining persistent allocations, 16 scratch, 8 temporary, 16 transaction growth, 30 reserve |
| Construct S0, including precommit verification | 117 GiB | Subtract previously allocated S2 allowance |
| Construct S1, including precommit verification | 97 GiB | Subtract previously allocated S2 and S0 allowances |
| Independent verify or reconcile | 54 GiB | Same scratch and reserves as profiling |
| Rollback | 30 GiB untouched during SF 10 loads | Protect rollback rather than allocate/release it for new work |
| Query qualification / sensitivity | 50 GiB | Query temp and result margin plus reserve |
| Single-client latency | 45 GiB | One active query plus reserve |
| Concurrent throughput | 60 GiB | Larger shared query and spill margin plus reserve |

Start with 8 GiB available memory, stop below 4 GiB, and stop
construction below 30 GiB free or above 16 GiB verifier scratch.
These thresholds are provisional. Internal samples are spaced
about five seconds during active streaming and selected
checkpoints. A blocking SQL command or rollback can delay client
sampling; use an independent observer. The adapter rejects a moved
data or temporary volume because the shared-volume budget would
no longer apply. Rehearsal-specific floors are in the
[rehearsal specification](rollback_rehearsal.md).

After separately approved generation and validation, pin the
approved manifest and run this source-derived profile. Keep the
profile's path and SHA-256 from its immutable report. Bracketed
values below are placeholders for actual accepted evidence.

```powershell
$source = @('--manifest','build/tpch/queries/sf10/artifact-manifest.json','--manifest-sha256','<accepted-manifest-sha256>','--data-directory','data/sf10')
& .venv/Scripts/python.exe scripts/tpch_sf10_construction.py profile --scale-factor 10 --stage s2 --schema tpch_original_sf10 @source
$profile = @('--profile','<profile-report-path>','--profile-sha256','<profile-sha256>')
$approved = @('--approved-live-phase','--admin-confirmed-empty')
& .venv/Scripts/python.exe scripts/tpch_sf10_construction.py load --scale-factor 10 --stage s2 --schema tpch_original_sf10 @source @profile @approved
& .venv/Scripts/python.exe scripts/tpch_sf10_construction.py verify --scale-factor 10 --stage s2 --schema tpch_original_sf10 @source @profile --approved-live-phase
$s2 = @('--predecessor','s2','<S2-verify-report-path>','<S2-verify-sha256>')
& .venv/Scripts/python.exe scripts/tpch_sf10_construction.py load --scale-factor 10 --stage s0 --schema tpch_s0_sf10 @source @profile @approved @s2
& .venv/Scripts/python.exe scripts/tpch_sf10_construction.py verify --scale-factor 10 --stage s0 --schema tpch_s0_sf10 @source @profile --approved-live-phase
$s0 = @('--predecessor','s0','<S0-verify-report-path>','<S0-verify-sha256>')
& .venv/Scripts/python.exe scripts/tpch_sf10_construction.py load --scale-factor 10 --stage s1 --schema tpch_s1_sf10 @source @profile @approved @s2 @s0
& .venv/Scripts/python.exe scripts/tpch_sf10_construction.py verify --scale-factor 10 --stage s1 --schema tpch_s1_sf10 @source @profile --approved-live-phase
```

Stop if any phase fails or its outcome is uncertain. After separate
approval, use the same target and pinned inputs with the reconcile
operation to classify empty, partially created, verified complete or
inconsistent states. Reconcile performs no data writes or retries.
Physical counts, canonical row matching, source profile, commit intent
and independent verification remain separate evidence. A read-only
classification of empty retained tables is compatible with rollback
and does not establish when or how rollback completed.

## Stage A3 rehearsal observations and conditional assessment

Monitoring emits byte counts. Divide by 1,000,000,000 for decimal GB
or by 1,073,741,824 for GiB. The earlier Stage A2 sample was
184,312,504,320 bytes free (184.31 GB, 171.65 GiB) and
32,644,640,768 available physical memory (32.64 GB, 30.40 GiB).
The preceding 171.68 GiB sample was a comparable measurement.
The fresh Stage A3 snapshot was 183,941,279,744 bytes free
(183.94 GB, 171.31 GiB) and 32,697,651,200 bytes available
(32.70 GB, 30.45 GiB). Figures use the same shared C: volume.

The rehearsal uses its own 30 GiB disk and 8 GiB memory start floors
and 15 GiB disk and 4 GiB memory stop floors. All observed samples
cleared the applicable floors. The independent observer wrote
50 samples at approximately five-second intervals, including
13 samples in the 60.18-second post-exit window. No monitor samples
reported errors. UTC observations span 14:11:09.938 to 14:15:10.609.

| Observation | Bytes | GiB |
| --- | ---: | ---: |
| Free C: disk before launch | 183,674,785,792 | 171.06 |
| Lowest sampled free C: disk, during rollback | 182,053,302,272 | 169.55 |
| Free C: disk at final sample | 182,735,962,112 | 170.19 |
| Available RAM before launch | 31,525,777,408 | 29.36 |
| Lowest independently sampled available RAM | 31,246,602,240 | 29.10 |
| Peak sampled Python worker working set | 46,170,112 | 0.043 |
| Retained clustered/data allocation estimate | 511,918,080 | 0.477 |
| Retained secondary-index allocation estimate | 95,961,088 | 0.089 |
| Sum of reported internal free space across tables | 658,505,728 | 0.613 |

The owning session also sampled 31,217,991,680 available RAM
before insertion. The first post-exit sample and final sample had
identical allocation estimates. The independent SQL check immediately
after rollback returned the same estimates. Internal free space is
InnoDB metadata and is not free volume space. Do not treat the sum
as an exact tablespace size or add it to free disk. C: recovered
682,659,840 bytes between its sampled low and the last sample,
with 938,823,680 fewer free bytes than the pre-launch sample.
This shared-volume change includes transient staging-file cleanup
and any unrelated host activity. Keep failed-load retained allocation
in the capacity model.

Global redo bytes written increased by 1,037,108,224. This is
server-wide write volume. The sampled global disk temporary-table
counter stayed at four. The loader session recorded zero disk
temporary tables and zero sort merge passes. The filesystem probe
returned no observable undo or InnoDB temporary files and could
not observe the MySQL temporary directory. Exact undo allocation,
purge progress, temporary-file peaks and server working sets are
unavailable. The monitor saw the owning session and held lock
during the rollback window, and saw no rehearsal sessions and a
free lock after exit. Direct INNODB_TRX visibility was unavailable.

The 16 GiB SF 10 verification ceiling is provisional. Ten times the
SF 1 internal scratch samples is about 10.53 GiB for variants and
12.67 GiB for the original. Those arithmetic screens leave about
5.47 GiB and 3.33 GiB respectively before the ceiling. Compare
actual profiles, SQLite journal and temporary SQL demand against
the allowance. Scratch evidence is separate from raw source,
persistent/retained table allocation, space still occupied after a failed
load, undo, query spills and reserved rollback headroom.

The planned rehearsal is 2,160,079 rows. Expected full SF 10
transactions are approximately 26.6 million S0 physical rows,
71.6 million S1 rows, and 86.6 million S2 rows. These are roughly
12×, 33×, and 40× as many stored rows as the rehearsal. Neither
these ratios nor disk-scaled estimates determine rollback time.
The rehearsal exercises S1 widths and FK indexes but has no full
precommit canonical scan. Full loads hold the transaction during
that scan and thus carry different late-failure and rollback risk.
The measured 18.753-second rollback and 175.534-second transaction
establish a bounded S1 recovery result. They do not predict an
SF 10 rollback duration or its disk peak. Keep single-transaction
construction conditional and retain the per-schema precommit
canonical verification requirement. Before approving SF 10 atomic
construction, review a separately authorized larger rehearsal or
equivalent evidence for late verification failure, retained
allocation and longer rollback under measured volume pressure.
If the conservative screen cannot be met or recovery remains
uncertain, add storage or seek approval for a restartable loader
with explicit durable progress, integrity checks and recovery
procedures. This rehearsal authorizes neither change.

Keep the 107 / 150 / 199 GiB scenarios and existing phase-specific
start floors. Final free disk clears the expected 150 GiB screen
by 20.19 GiB and falls short of 199 GiB by 28.81 GiB. Retain the
30 GiB runtime disk reserve, 8 GiB memory start and 4 GiB memory
stop floors, and provisional 16 GiB verifier scratch ceiling.
The bounded run used no comparison scratch and supplies no direct
evidence for lowering the full-scale scratch, temp, transaction or
rollback provisions.
## A4 full SF 1 rehearsal budget and Gate 5A decision

The A4 read-only C: snapshot showed 182,737,674,240 bytes free
(170.19 GiB) and 31,309,037,568 bytes of available memory
(29.16 GiB). The proposed targets were absent from the loader's
visible schema inventory. Administrator checks remain pending.

| Incremental budget | GiB | Basis |
| --- | ---: | --- |
| S1 data and indexes, including allocation retained after rollback | 3 | Accepted S1 allocated 2,235,138,048 bytes. A3 retained about 0.57 GiB with zero rows. |
| Full canonical verification scratch | 4 | Accepted SF 1 comparison peaked at 1,130,250,240 sampled bytes. The ceiling allows for journal and phase variation. |
| Transient transaction and temporary allocation | 2 | Planning allowance. Undo and temporary peaks remain unmeasured. Global redo written was 2,810,093,568 bytes in the accepted S1 load and 1,037,108,224 in A3. Those counters describe traffic. |
| Diagnostics and contingency | 1 | Monitor reports, sampling gaps and minor host activity. The verified SF 1 source is read in place. |
| Untouched rollback reserve | 30 | Protect until the transaction is resolved. |
| **Minimum starting disk** | **40** | Recheck immediately before DDL. |

Require 8 GiB available RAM at start. Stop further work and request
rollback at a checkpoint below 30 GiB disk, below 4 GiB available RAM,
or above 4 GiB verifier scratch. The 30 GiB reserve is the rollback
safety margin. Observe from before launch, approximately every five
seconds, and for at least 60 seconds after exit. If trends threaten
the reserve, stop after the next safe checkpoint. A checkpoint
cannot interrupt an in-flight SQL call. Keep monitoring while
rollback runs. Missing acknowledgment, unresolved session or lock,
or nonzero committed rows requires read-only reconciliation.
Preserve partial DDL and all diagnostic reports.

After the separately authorized full SF 1 run, make one Gate 5A
policy recommendation using these criteria. Keep the SF 10
107 / 150 / 199 GiB scenarios, provisional 16 GiB verifier
scratch ceiling and existing phase floors during review.

| Option | Decision criteria |
| --- | --- |
| Single atomic SF 10 transactions | Require full SF 1 canonical success, acknowledged late rollback, zero committed rows, clean resources and resolved live-safety checks. Require a defensible conservative SF 10 budget including scratch, temp, transaction growth, retained allocation after a failure and the protected recovery reserve. SF 1 timing does not bound SF 10 rollback. |
| Restartable bounded transactions | Consider if late failure or rollback is unaffordable even with adequate disk. Require separately approved durable progress, canonical checks, deduplication, last-commit reconciliation and isolation from readers until the complete final verification passes. |
| Additional disk capacity | Choose if disk falls short of conservative needs and evidence cannot narrow the uncertainty, retained allocation or scratch exceeds allowance, or the rollback reserve cannot be protected under credible failure conditions. Reassess all affected volumes and floors. |

The current snapshot clears 150 GiB by 20.19 GiB and falls short of
199 GiB by 28.81 GiB. Keep atomicity provisional and require capacity
or evidence that supports the conservative budget. A clean full SF 1
result alone does not authorize SF 10 construction.

### A4.1 live checkpoint and current recommendation

After disposable fixture cleanup the shared C: volume had
182,440,710,144 free bytes (169.91 GiB) and 31,662,231,552
available memory bytes (29.49 GiB). This leaves about 29.09 GiB
below the conservative 199 GiB screen. The safety response mismatch
blocked the full late rollback, so verification scratch and
retained allocation have no new full-rehearsal observations.
Preserve the 107 / 150 / 199 GiB screens, 30 GiB untouched
runtime disk reserve, and provisional 16 GiB scratch ceiling.
On present evidence, require additional available disk before
atomic SF 10 construction under the conservative model, with
final review after the authorized full rehearsal passes.

## Final A3 and A4 comparison and SF 10 recommendation

Both rollback rehearsals passed independent exact zero-row checks.
A3 used a bounded prefix and checked uncommitted counts. A4 kept
the complete SF 1 S1 transaction open through exact verification
of all eight reconstructed source relations. Measurements are
engineering diagnostics for these two runs.

| Observation | A3 | A4 |
| --- | ---: | ---: |
| Uncommitted stored rows | 2,160,079 | 7,161,245 |
| Wide-line rows | 1,000,049 | 6,001,215 |
| Cumulative insert-call time | 129.169 s | 1,534.394 s |
| Insertion elapsed time | 156.352 s | 1,686.697 s |
| Full canonical verification | Not run | 438.589 s |
| Transaction time before rollback | 156.781 s | 2,127.327 s |
| Rollback acknowledgment | 18.753 s | 297.313 s |
| Total transaction time | 175.534 s | 2,424.640 s |
| Initial free disk | 183,674,785,792 B | 181,731,090,432 B |
| Minimum free disk | 182,053,302,272 B | 176,400,764,928 B |
| Final free disk | 182,735,962,112 B | 178,934,341,632 B |
| Maximum sampled disk decrease | 1,621,483,520 B | 5,330,325,504 B |
| Free disk recovery from sampled low | 682,659,840 B | 2,533,576,704 B |
| Retained clustered/data allocation estimate | 511,918,080 B | 1,721,155,584 B |
| Retained secondary allocation estimate | 95,961,088 B | 419,414,016 B |
| Minimum sampled available RAM across available observations | 31,246,602,240 B | 29,836,333,056 B |
| Peak sampled verifier scratch | 0 B | 1,130,250,240 B |
| Global redo written counter increase | 1,037,108,224 B | 3,947,592,192 B |

A4 had 3.32 times the stored rows and 6.00 times the wide-line
population. Insert-call time was 11.88 times A3, rollback
acknowledgment took 15.85 times as long, and the full transaction
lasted 13.81 times as long. The longer lifetime and complete
canonical verification changed the workload. The two timings
give no linear scaling rule or worst-case SF 10 bound.

The 498 A4 samples include 13 post-exit samples across 60.187
seconds, with no monitor errors. Sampled free disk moved from
169.25 GiB to a low of 164.29 GiB and ended at 166.65 GiB.
The estimated 1.99 GiB clustered and secondary allocation
remained after rollback. Internal InnoDB free allocation estimates
totaled 2,334,130,176 bytes and are distinct from available volume
space. The shared volume recovered 2.36 GiB from its sampled
low and ended 2.60 GiB below its start. These differences include
shared host activity and scratch cleanup. The monitor reported no
accessible MySQL working sets or exact temporary-file peaks.
Exact undo, INNODB_TRX and purge progress remain unavailable.
The redo delta is global write traffic.

**Gate 5A recommendation: require additional available disk before
atomic SF 10 construction.** At the final A4 sample, the C: volume
cleared the expected 150 GiB screen by 16.65 GiB and was 32.35 GiB
short of the conservative 199 GiB screen. Require at least 199 GiB
available on the shared volume at an updated preflight, plus a
review of recovery headroom if a failed load retains allocation.
Keep the 107 / 150 / 199 GiB planning model, phase-specific start
floors, 30 GiB protected runtime reserve, and provisional 16 GiB
verifier ceiling. A4 sampled 1.05 GiB scratch at SF 1. A tenfold
arithmetic screen is about 10.53 GiB before additional journal,
temporary, and measurement uncertainty. The capacity model still
includes raw source, all three persistent schemas, shared
source-validation and full-reconstruction scratch, undo and query
temporary space, and free rollback headroom. A4's retained allocation
shows why a failed attempt must trigger fresh capacity assessment.
Retain the atomic policy subject to those guards. If storage cannot
be supplied, a restartable bounded loader requires separate
methodology and integrity review. SF 10 execution remains unauthorized.

### Operator-approved capacity hold

Stage A and both rehearsals are accepted. Retain the atomic
transaction architecture conditional on the conservative budget
and refreshed phase preflight. Further progressively larger
rollback rehearsals are outside the approved plan. Restartable
bounded transactions remain a contingency.

The accepted A4 final sample is 32.35 GiB below the 199 GiB
conservative screen. The closure recheck found 166.64 GiB free
on the shared C: volume. The operator's 210–220 GiB proposed
operating target is a planning intention. The existing
107 / 150 / 199 GiB screens, 30 GiB protected reserve,
provisional 16 GiB scratch ceiling and phase floors stand.
Gate 5A remains open for construction-capacity and resource
approval. No SF 10 execution is authorized.
