# D1 formal latency execution and recovery

D1a corrects the preflight hold at accepted D0 commit
`153090ee4dd0ab640a6a1c3aeb4352c3116ebf70`. The former
entry point ran one scale at a time under a shared gate, did
not independently reconcile a 3024, and had no durable
attempt identities or resumable matched checkpoint. No
formal D1 attempts were dispatched during the original hold
or during D1a.

## Exact schedule and gate

`build/m5/d1-preflight-20261207T015003764465Z.json` remains
unchanged. SHA-256
`801012f589f183097904c2d4c416932a08412e01c6cbaa577df99b98a83d15b1`
fingerprints the **entire original file**, including the
read-only preflight, both scale designs, bindings and ordered
attempts. It is distinct from the SHA-256 of the canonical
JSON serialization of the 528 D1 entries, now
`ea4b037d3d73407fd650a9c1d2c712995c82cbab138b43706c36cf594762c219`.
That second digest covers the ordered array with sorted JSON
keys, compact separators, ASCII encoding, and the added
block and attempt IDs. The coordinator reconstructs the
planner output and compares every original field at every
position before adding the two new IDs.

The original SF 0.01-then-SF 1 ordering, seed 271828,
Q1–Q22, schema rotations S1/S0/S2, S0/S2/S1, S2/S1/S0,
132 warm-ups and 396 measured attempts are unchanged.
The identifier `005/0.01/r1/qNN/s2/warmup` illustrates the
position/scale/repetition/query/schema/phase format. It is
unique within the immutable schedule, and raw records also
include the run and segment UUIDs. Compatible checkpoints
occur after a query-scale-repetition group across all three
designs. Verified before D1b, there are **132 checkpoint
blocks**. The 44 first-repetition blocks have three warm-up
and three measured attempts each. The 88 later-repetition
blocks have three measured attempts each. Thus the schedule
has 132 measured triplets and 44 warm-up triplets, with the
warm-up triplets embedded in their respective first-repetition
checkpoint blocks. All 528 attempts belong to these blocks.
A query-wide group spanning both scales and all repetitions
would require reordering and was not selected.

The dedicated entry point only runs primary latency, on the
six approved targets, with one active analytical worker
and the common default optimizer and 900-second server
SELECT timeout. The shared revised workload entry point
rejects formal latency and retains its existing independent
gates for other workloads. The D1 gate is closed. A future
approved clean implementation checkout must explicitly
open only `D1_GATE_OPEN`, and the operator must supply that
reviewed commit hash, equal to HEAD, and `--approved-d1`.
The same commit must remain available and clean for resume.
No performance gate is opened by the commands in D1a.

## Journal, timeout handling, and pause

The original run manifest is an immutable SQLite row. It
records a unique run and journal identity, canonical ordered
schedule, exact target mapping, pinned scale manifests,
canonical content and 132 typed-oracle digests, SQL and
parameter fingerprints, common server/session and optimizer
settings, implementation commit, absolute journal path and
resource policy. Live execution starts only after fresh
preflight and acquisition of approved target locks.

The journal uses SQLite rollback-journal transactions with
`synchronous=FULL`. Each committed fact survives an ordinary
application exit or connection failure subject to SQLite,
the filesystem and hardware honoring flushes. Immutable
tables and uniqueness constraints prevent ordinary mutation
and duplicate records through the API. There is no claim
of physical power-loss testing, cryptographic tamper-proofing
or exactly-once execution across MySQL and SQLite.

| State | Meaning |
| --- | --- |
| Unattempted | The manifest lists the entry and there is no durable dispatch. |
| Dispatched | The attempt ID and verified worker ID were committed before the analytical operation began. A crash can occur before or after actual MySQL admission. |
| Observed | The adapter outcome, error code and elapsed durations were committed before the independent cleanup probes. |
| Terminal | The observation, independent server termination evidence, worker closure and applicable Q15 cleanup were committed. |
| Unresolved | A dispatch has no verified terminal outcome or a segment stopped without a clean checkpoint. Preserve the journal and seek manual reconciliation. |

The runner reuses D0's independent process-list observation
of the exact worker ID and schema, then safely closes the
worker and verifies that its connection ID disappears.
3024 stays `TIMEOUT` and 1317 stays `INTERRUPTED`, both
without a completed fetch latency. For Q15, the existing
same-session GET_LOCK, INVOKER view and release path supplies
lifecycle evidence. The observer independently checks the
object is absent and its lock is free after worker closure.
An observer failure or ambiguous cleanup stops admission.
Clean 3024 outcomes may continue. Unexpected interruption,
incorrect result, SQL error, resource failure and uncertain
cleanup stop the segment with preserved evidence.

The existing independent five-second resource watchdog
retains the 45 GiB latency disk start floor, 30 GiB disk
runtime reserve and 8/4 GiB memory floors. It cancels only
verified registered SELECTs if required. The operator
window remains a 4–6 hour planning allowance. A graceful
pause requests the next safe matched boundary. A segment
also pauses at the next boundary after six hours or the
approved maximum block count, if supplied. Before writing
the checkpoint the coordinator closes workers, closes the
watchdog, releases operation locks and repeats the six
read-only audits. The checkpoint stores exact remaining
entries, completed count and a hash of all preceding journal
facts. An unsafe interrupt leaves an incident rather than a
resumable checkpoint. Crashing between closing MySQL and
committing a terminal fact or checkpoint still requires review.

## Future commands

The read-only readiness command can run with the D1 gate
closed. It did not dispatch any analytical attempts.

```powershell
& .venv/Scripts/python.exe scripts/tpch_formal_latency.py prepare
```

After separate approval of the opened, clean implementation,
set `$d1ApprovedCommit` to its reviewed full commit hash.
Use a fresh ignored run directory for the first segment.
Optionally pass `--max-blocks N` for a planned pause.

```powershell
& .venv/Scripts/python.exe scripts/tpch_formal_latency.py start --approved-d1 --implementation-commit $d1ApprovedCommit --run-dir build/m5/formal-d1
& .venv/Scripts/python.exe scripts/tpch_formal_latency.py pause --run-dir build/m5/formal-d1
```

Run pause from a separate shell while a segment is active.
Preserve the run ID, journal ID, and manifest SHA-256 printed
by start and wait for the durable checkpoint. Set the three
variables below to those exact values before resuming on the
same approved checkout. Never change the journal path.

```powershell
& .venv/Scripts/python.exe scripts/tpch_formal_latency.py resume --approved-d1 --implementation-commit $d1ApprovedCommit --run-dir build/m5/formal-d1 --run-id $d1RunId --journal-id $d1JournalId --manifest-sha256 $d1ManifestHash
```

The coordinator rejects duplicate or conflicting facts, stale
checkpoints, mismatched identities, changed implementation
or bindings, unresolved dispatches, and moved journal copies.
An atomic SQLite segment claim prevents two resumptions from
admitting the same next entry. An open segment with no durable
checkpoint requires review even if every observation appears
terminal. Do not edit the journal to bypass the condition.
An interrupted or failed result remains in the evidence.

Segments record UTC start and checkpoint, previous operation
and checkpoint, connection recreation, uptime and approximate
server start, server identity and configuration, host identity,
thread activity, and resource observations. An observed
configuration change or restart requires review. The uptime
comparison is approximate and clock movement can cause a
conservative hold. Buffer contents are naturally warmed and
can differ after a pause. Preserve segment labels for analysis.

## Verification and limitations

125 offline tests passed, preserving all 115 accepted tests.
Mocked cases covered strict schedule mapping, closed scope,
reopened journal state, duplicate facts, confirmed timeout,
failed observer, interrupted cleanup, Q15 cleanup, resource
stop, safe checkpoint and manifest-bound continuation.
These checks validate application behavior, not actual
power-loss durability or a new live recovery run. D0 and
A4 supplied the existing timeout, cancellation, termination
and Q15 safety mechanisms. No new live-safety run is required
by D1a. Full D1 measurement and analytical summaries remain
future authorized work.

## D1b worker-teardown incident and correction

The first execution at `ad391969a543cc0461a9b00d850d16973e41f436`
stopped after two terminal PASS records when attempt
`003/0.01/r1/q12/s0/warmup` passed its oracle and the observer
confirmed the operation ended, but worker 511 was still visible
at the immediate disconnect check. A later read-only audit
found all three worker IDs absent, six intact inventories
and no held locks or Q15 views. The original unresolved
journal outcome is preserved. This is consistent with delayed
server teardown. The exact delay was not measured.

The aborted run remains in its original namespace, with a
verified byte-for-byte archive under
`build/m5/formal-d1-incident-a09a3fea/`. The archive manifest
SHA-256 is
`c0a44d1a657cdae3ad4d0fa18dcc5aac0f425550df3e7e769c9c5249944e8d2a`.
The intact SQLite journal SHA-256 is
`1057d140f9ed7c8ef764760b1013eb5af916ef91939c095af5bdcf8fc512e049`.
SQLite integrity and the complete archive inventory were
verified while the original was quiescent and had no sidecars.
Both terminal outcomes and the unresolved third observation
are excluded from the fresh experiment. No replay was attempted.

After normal client closure the corrected observer checks the
exact ID, loader account and target schema every 250 milliseconds
until the worker disappears or a monotonic 10-second deadline
expires. An idle server row is still present. Observer errors,
identity mismatch, deadline expiry or missing Q15 cleanup evidence
stop the segment. Poll count, elapsed time, final observation,
and outcome are stored outside both the SELECT/fetch and the
accepted operation boundaries. The worker idle check, 3024/1317
classification, and independent Q15 checks are retained. No
administrative connection termination is added.

```powershell
& .venv/Scripts/python.exe scripts/tpch_formal_latency.py verify-cleanup --approved-d1
```

The fixed engineering verification ran only Q6 and Q15 once
per approved group. All 12 passed the bound oracles, independent
termination and disappearance, Q15 cleanup, and final six
audits. Its journal SHA-256 is
`561af22858b0447352ca24686dfa028c3f059fc9a1d9e1c6e59ba4ad9d075b59`,
run ID `c728cded7bc14dfcb9b691575ac3b4da`. Those operations
are excluded from formal results. They precede the naturally
warmed fresh run. The new manifest binds the verification
identity and current observable server and resource state.
All 129 tests passed under each D1 gate state. Offline timing
and teardown fault injection does not establish a physical
durability guarantee.

Use a fresh formal directory such as `build/m5/formal-d1-fresh`
with the corrected approved commit. Resume, if required, uses
the same new directory and clean execution checkout.
