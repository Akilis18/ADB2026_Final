# M5 Stage A protocol and engineering checkpoint

**Ready for Gate 5A protocol review. Live execution remains blocked.**
The user authorized preparation, offline implementation and bounded
read-only inspection. The branch is feat/m5-formal-experiments,
based on the accepted M4 commit d9f022534e5e9faf0c6bcb07405bd0a958d58a48
from workspace/akilis. The working tree was clean before branching.

## Accepted baseline and deliverables

Verified M4's 44 SF 0.01 direct matches, 16 SF 1 canonical matches,
66 SF 1 workload results, 44 strict comparisons, 66 supplied-answer
passes and 66 default EXPLAIN plans. Q15 completed all three SF 1
lifecycles. Of the 66 SF 1 executions, 64 completed with the default
optimizer; S0 Q17 and Q20 timed out at 900 s and passed separately
under the authorized qualification-only session setting.
The default failures, retry evidence and plans remain unchanged.

| Deliverable | Contents |
| --- | --- |
| [Experimental protocol](../design/m5/experimental_protocol.md) | RQ1–RQ5, matched workloads, measurement variables, controls, storage and redundancy boundaries, complexity and interpretation |
| [Capacity and recovery](../design/m5/sf10_capacity_and_recovery.md) | Current environment, three disk scenarios, exact future generator commands, coexisting target and verification strategy, transaction decision |
| [Workload measurement](../design/m5/workload_measurement_protocol.md) | Latency, closed-loop throughput, scheduling, timeouts, cleanup, separate optimizer sensitivity and raw reports |
| [Concurrent Q15 and provisioning](../design/m5/concurrent_q15_design.md) | Option review, proposed serialized lifecycle, exact administrator SQL and inventory checks |
| [Offline planner](../../scripts/tpch_experiment_plan.py) | Target and manifest guards, deterministic schedules, synthetic timing and worker/lifecycle tests, exclusive report outputs |

## Engineering findings

The shared C: volume had 171.68 GiB free, with about 29.92 GiB
available physical memory at sampling. The 107 / 150 / 199 GiB
capacity scenarios are planning allowances. The middle scenario
fits the snapshot by about 21.7 GiB and the conservative scenario
does not fit. Recommend sequential construction while retaining all
three completed schemas for matched correctness and measurements.
Recommend the established atomic-per-schema policy conditionally,
with rollback rehearsal and fresh resource approval before ongoing
construction. The alternative of durable range commits requires
separate design approval and verification.

Proposed latency uses one client, one warm-up per schema-query,
three measured repetitions, and identical QGEN seed 1729 and
scheduled seed 271828 across schemas. Throughput starts at one
client and may escalate to 4 and 8 under separate feasibility review.
The proposed measurement uses successful completions inside a
fixed window and publishes mix, timeouts, errors and boundary work.
Keep a captured common default optimizer for primary runs and use
derived_merge=off across all schemas only in the separately named
Q17/Q20 sensitivity. Preserve the same INVOKER lifecycle with one
schema-specific advisory lock for concurrent Q15. Provisioning and
measurement remain gated.

## Offline implementation and verification

The SF 10 generator now rejects invocation without the separate
approval switch. Its prior scale forwarding test uses only mocked
subprocesses and was updated to exercise the authorized path.
The planner has no live SQL adapter, validates exact target and
manifest identity and rehashes existing data/query/log artifacts
when explicitly supplied. It writes ignored schedule manifests
without overwriting evidence. The synthetic path exercises
complete result consumption, timeout classification, worker
coordination, Q15 ownership cleanup and optimizer restoration.
SF 10 load, verify and workload adapters remain execution
dependencies. Existing SF 0.01 and SF 1 CLI scope is preserved.

The complete offline suite passed with 82 tests, preserving the
accepted 74. Dependency consistency, authenticated M0 smoke,
M1 repeat integrity, all 126 original vendor file hashes,
accepted executable fingerprints, original M2 hashes, M3 canonical
evidence, pinned M4 reports and
read-only inventories and free advisory locks for all six pilot
schemas were verified. Offline latency, throughput and sensitivity schedules
were emitted under ignored build/m5. No SF 10 table, query artifact,
account grant or workload execution was produced.

## Gate 5A preparation checklist

- [x] Accepted M4 baseline and evidence checked.
- [x] RQ1–RQ5, experimental controls and storage, redundancy and complexity measurements specified.
- [x] Hardware, MySQL settings, current allocation and resource availability measured read-only.
- [x] SF 10 capacity, coexistence, bounded loader and verification strategy specified.
- [x] Future generator and validation commands and exact provisioning SQL prepared.
- [x] Atomic and restartable transaction options compared and recovery decision identified.
- [x] Exact correctness, timeout, result provenance and optimizer sensitivity contracts specified.
- [x] Latency, throughput and concurrent Q15 policies proposed.
- [x] Offline benchmark safeguards and tests passed. Existing reports and schemas preserved.
- [ ] User review of the experiment protocol and decisions below.
- [ ] Separate authorization and engineering readiness before live scale-specific execution.

Review the 150 GiB screen and selected volumes, rollback rehearsal,
atomic policy, serialized Q15 privilege and cleanup policy,
concurrency escalation, cache and repetition regime, common timeout
and session settings, and SF 10 correctness before performance work.
Approve generation separately from construction and benchmarking.
Even after protocol acceptance, implement and review live adapters,
disk/undo and watchdog instrumentation, and qualification readiness.
Unmeasured query temporary-space and rollback peaks remain blockers
to a confirmed safe execution envelope.

## Stage A2 engineering checkpoint

The user conditionally accepted the Stage A protocol and authorized
Stage A2 offline implementation and limited read-only inspection.
The branch remains feat/m5-formal-experiments at the accepted M4
commit. Gate 5A remains open.

### Implemented adapters

| Component | Stage A2 implementation |
| --- | --- |
| [Construction](../../scripts/tpch_sf10_construction.py) | Exact S2/S0/S1 and separate isolated S1 rehearsal targets. Pinned manifest, exact file and source profile checks, schema, FK and strict-mode checks, empty target and advisory lock, required predecessor evidence, bounded loading and explicit verify/reconcile operations. |
| [Bounded canonical verifier](../../scripts/tpch_capacity_trial.py) | Reused packet-aware batches, per-relation SQLite comparison, ordered key hashes, S0 typed JSON windows, S1 copied-header and residual disjointness, and parameterized S2 and customer counts. Source profile separately hashes bounded flat-file reads and computes customer participation. |
| Transaction handling | One data transaction with full precommit verification, fsynced source-bound commit intent and postcommit independent verification. Failure rolls back or marks disconnect uncertainty. Reconcile reports exact observed state without applying writes, deleting DDL or retrying automatically. |
| [Query qualification and benchmarks](../../scripts/tpch_sf10_workload.py) | Exact pinned SF 10 workload plus strict S2 equivalence, ordered LIMIT companions, complete bounded consumption, independent worker connections, individual latency attempts, and closed-loop windows with warm-up, errors and in-flight accounting. |
| Q15 and optimizer | Exact same-session INVOKER lifecycle lock and ownership, phase timings and bounded waits. Default and sensitivity reports remain separate. An independently approved Q17/Q20 qualification-only retry requires an original default timeout, unchanged SQL and setting restoration. |
| Safety | Actual executable generation, construction and workload gates remain closed. Phase, concurrency escalation and administrator truth need later explicit approval in addition to CLI flags. Construction and workload preserve witnessed config, manifest/hash identities and immutable failure reports. |

The [rollback rehearsal](../design/m5/rollback_rehearsal.md) gives
the exact future Workbench SQL and command. A bounded read-only
source prefix check confirmed 250,000 accepted SF 1 orders ending at
key 1,000,000 and 1,000,049 lines. The isolated S1 rehearsal would
insert 2,160,079 rows including the six common tables, then
intentionally roll back, leaving eight empty tables for independent
inspection. There is no automatic cleanup or commit path for the
rehearsal. Exact undo growth remains uncertain. The future test must
record observed rollback, free-space and memory behavior, and cannot
establish full-scale rollback capacity.

The refreshed host sample found 184,312,504,320 bytes free and
32,644,640,768 available physical memory. The [resource and loading
plan](../design/m5/sf10_capacity_and_recovery.md) separates the
overall 150 GiB generation screen from phase start floors and
already retained allocations. SF 10 uses a proposed 16 GiB scratch
ceiling with a 30 GiB disk stop and 4 GiB memory stop. The
[workload protocol](../design/m5/workload_measurement_protocol.md)
records exact guarded commands, 900-second server SELECT timeout
and per-connection cleanup and interruption handling. No execution
changes the global configuration.

### Stage A2 readiness checklist

- [x] S2, S0 and S1 loaders and complete bounded verifier implemented behind the closed gate.
- [x] Atomic rollback, retained DDL, uncertain commit and read-only reconciliation paths prepared and offline tested.
- [x] SF 10 qualification, latency, throughput, concurrent Q15 and distinct sensitivity adapters implemented.
- [x] Isolated rehearsal population, provisioning, monitoring, stop and cleanup rules specified.
- [x] Phase resource floors, timeouts, exact future commands and escalation approvals recorded.
- [x] All 94 offline tests passed, including the prior 82. Dependency,
  M0 authentication, M1 repeat, all 126 vendor hashes, accepted binary
  and report fingerprints, six read-only pilot inventories and lock
  checks, and Git hygiene passed.
- [x] Live execution remains guarded. No generated SF 10 inputs, live rehearsal objects or formal benchmark outputs exist.
- [ ] Obtain live rehearsal approval and verify actual MySQL rollback, cancellation and cleanup behavior.
- [ ] Review measured atomic feasibility and target-specific resource budgets before live SF 10 or formal workload authorization.

Mocked tests cover guards, exact typed and canonical checks,
manifest mismatch, packet boundaries, transaction and recovery
states, concurrent ownership and cleanup, result outcome
classification, timeout and optimizer restoration, and timing
window membership. They do not establish live SF 10 correctness,
timeout enforcement across server/client versions, server-side undo
or temporary-space peaks, maximum rollback duration, or
throughput coverage on the proposed 30-minute windows.

## Stage A3 live rollback checkpoint

The user accepted Stage A2 and authorized the isolated S1 rollback
rehearsal conditional on manual provisioning and preflight.
The initial preflight stopped with no visible rehearsal target or
grant. The user subsequently confirmed that the administrator created
the exact target, granted schema-scoped SELECT, INSERT, CREATE and
REFERENCES, and found zero tables, views, triggers, routines or events.
Direct loader checks confirmed identity, target collation, strict SQL
mode, FK enforcement, the exact grant, empty visible inventory and the
expected existing grant inventory. The manual SQL is in the
[rehearsal specification](../design/m5/rollback_rehearsal.md).

The accepted SF 1 manifest and retained reports were rechecked.
The approved prefix again contained 250,000 orders ending at
key 1,000,000 and 1,000,049 lines. Expected stored rows are
REGION 5, NATION 25, SUPPLIER 10,000, CUSTOMER 150,000, PART
200,000, PARTSUPP 800,000, WIDE_LINEITEM 1,000,049 and
RESIDUAL_ORDERS 0, totaling 2,160,079.

The [independent monitor](../../scripts/tpch_rehearsal_monitor.py)
is prepared to sample before starting the exact documented
command and through at least 60 seconds after it exits. It records
free bytes, available RAM, process working sets when accessible,
global redo/status counters, visible sessions, locks, table
allocation and observable global file sizes. A working-set probe
could inspect Python but returned unavailable sizes for mysqld
under the current OS identity. Direct INNODB_TRX visibility was
denied with MySQL 1227. Retain indirect global counters and mark
unavailable process/undo observations; no permission elevation is
needed to start the proposed rehearsal.

The rehearsal path now records exact uncommitted per-table counts,
UTC phase timestamps, rollback duration, separate independent
zero-row checks and post-rollback allocation. A lost rollback
acknowledgment is recorded as uncertain and is not retried. The
executable gate was opened only for the authorized isolated
rehearsal. SF 10 generation and all other live execution gates
remain closed.

The independent monitor launched the exact documented construction
command on 2026-12-06. The accepted SF 1 manifest SHA-256 is
`a648ec6c15220f922b778ca27b5466414787e63ad2ae3e78b606efce1a93c969`.
Target was `tpch_s1_rollback_rehearsal` with the approved S1 DDL.

| Relation | Inserted and verified within transaction | Committed after rollback |
| --- | ---: | ---: |
| REGION | 5 | 0 |
| NATION | 25 | 0 |
| SUPPLIER | 10,000 | 0 |
| CUSTOMER | 150,000 | 0 |
| PART | 200,000 | 0 |
| PARTSUPP | 800,000 | 0 |
| WIDE_LINEITEM | 1,000,049 | 0 |
| RESIDUAL_ORDERS | 0 | 0 |
| Total | 2,160,079 | 0 |

All batches had zero insertion warnings. The maximum batch was
500 rows and the largest estimated statement was 263,650 bytes,
within the 4,194,304-byte statement budget. Cumulative insert-call
time was 129.169 seconds. The data transaction started at
14:11:11.488 UTC, insertion finished at 14:13:47.840 UTC, and all
eight count checks finished before the rollback request at
14:13:48.269 UTC. MySQL acknowledged rollback at 14:14:07.022 UTC
after 18.753 seconds. Transaction time was 175.534 seconds and
runner wall time was 177.006 seconds. There was no data commit
request or commit-intent file. Timings are engineering diagnostics.

The runner's separate read-only connection verified the approved
columns, keys and FKs, eight InnoDB base tables and zero rows.
Both advisory-lock releases were acknowledged. An additional
read-only connection repeated the exact counts and verified no
other visible rehearsal sessions, free advisory lock and no views,
triggers, routines or events. The six accepted schemas passed
read-only structural and object checks. The pinned M2 SF 1
verification and qualification hashes matched, and 484 retained
M2–M4 JSON artifacts matched the fingerprints taken during the run.

Raw evidence is ignored under `build/m5/`:
`20261206T141110081136Z-rehearse/report.json`,
`20261206T141109883150Z-rehearsal-independent.jsonl`, and
`20261206T141109883150Z-retained-evidence-sha256.json`.
The runner report SHA-256 is
`d0556b94d6a176596e77a65e8fb630d6829f2093b91004fb6a365fc04bc7ddf1`.
The independent monitor log SHA-256 is
`8667bf8b7f80a1a14093370d0679fa74bf0c7eb97084af422565a53a81ac0741`.
See the [capacity assessment](../design/m5/sf10_capacity_and_recovery.md#stage-a3-rehearsal-observations-and-conditional-assessment)
for resource samples, retained allocation and the transaction recommendation.

- [x] Accepted source, prefix, loader identity, start-floor snapshot, instrumentation and rehearsal-specific safeguards checked.
- [x] 94 offline tests, pip check, M0 authentication, M1 repeat, vendor and binary checks, retained evidence, six database inventories and Git hygiene passed.
- [x] Units reconciled and additional isolated live-safety procedures prepared.
- [x] Administrator-confirmed empty schema, exact grants, live advisory lock and complete preflight.
- [x] Exact uncommitted population, zero warnings, acknowledged rollback, eight retained tables and independent zero-row verification.
- [x] Resource floors, both lock releases, connection cleanup and bounded post-rollback allocation observations verified.
- [x] SF 10 capacity and transaction recommendation updated, with measurement limitations and separate live-safety procedures recorded.

Stage A3 is ready for acceptance review. Gate 5A remains open.

## Stage A4 engineering checkpoint

The user accepted A3. Its runner and independent monitor hashes
still match the recorded SHA-256 fingerprints. The A3 disposable
database still has eight approved empty base tables, no unexpected
objects and a free advisory lock. The M2 SF 1 canonical and
qualification evidence matched the pinned hashes, and all 484
retained M2–M4 diagnostic JSON files matched their A3 fingerprints.

A4 adds an offline-tested late mode to the existing S1 loader and
independent observer. It requires a separate closed execution gate
and the exact fresh target `tpch_s1_late_rollback_rehearsal`.
It reuses the pinned SF 1 data directly and reaches the actual
commit boundary only after 7,161,245 physical rows, 8,661,245
canonically reconstructed rows, copied-header and residual
verification, and 50,004 customers without orders. At that
boundary it requests rollback. A separate read-only connection
must verify eight empty approved tables and confirmed release of
both lock acquisitions. Missing acknowledgment remains uncertain.
No data commit intent is generated.

The recommended clean starting condition preserves the A3 target
and its approximately 607.88 MB retained clustered and secondary
allocation. The proposed cancellation and Q15 safety fixture uses
a second isolated schema, `tpch_m5_live_safety`. Neither target
has been provisioned or used in A4. The specifications contain
exact commands, cleanup SQL, outcomes and failure handling.

- [Full rehearsal and exact administrator SQL](../design/m5/rollback_rehearsal.md#a4-full-sf-1-late-failure-rehearsal-pending-approval)
- [Resource budget and transaction decision](../design/m5/sf10_capacity_and_recovery.md#a4-full-sf-1-rehearsal-budget-and-gate-5a-decision)
- [Timeout, cancellation, interruption and optimizer restoration](../design/m5/workload_measurement_protocol.md#a4-isolated-live-safety-runbook)
- [Q15 exact-object grant, ownership, contention and stale-view checks](../design/m5/concurrent_q15_design.md#a4-isolated-q15-safety-fixture)

Offline regression passed with 100 tests, preserving all 94 accepted
tests. Dependency consistency, M0 authenticated smoke, M1 repeat,
accepted source, all 126 vendor fingerprints, both executable
fingerprints, retained evidence and Git hygiene passed. The late
monitor command refused execution before establishing a connection,
as required. Stage A4 did not run either live procedure.

- [x] A3 acceptance and artifacts preserved.
- [x] Full SF 1 construction, canonical verification and intentional late rollback path prepared and offline-tested.
- [x] Exact disposable scoping, monitoring, provisioning, cleanup and safety procedures documented.
- [x] Resource floors and final transaction criteria recorded.
- [ ] Separate scope approval, manual provisioning, run execution and direct evidence for both new procedures.

Gate 5A remains open. No Stage B work is authorized by this checkpoint.

### A4 live execution preflight

The user accepted the A4 preparation and authorized the isolated
safety suite followed by the late rehearsal, conditional on
provisioning and successful safety checks. The authenticated loader
`tpch_m2_loader@127.0.0.1` saw neither disposable target in its
schema inventory and had no grants naming either target.
`partial_revokes` was 0. Administrator existence and empty-object
checks are pending. A4.1 is blocked on provisioning and A4.2 is
also blocked on A4.1 acceptance. Neither procedure ran and the
late-rehearsal execution gate remains closed.

The read-only shared C: snapshot measured 182,450,319,360 free
bytes (169.92 GiB) and 32,112,742,400 available physical memory
bytes (29.91 GiB). This clears the rehearsal start floors and
leaves a 29.08 GiB shortfall against the conservative 199 GiB
SF 10 screen. Retain the 107 / 150 / 199 GiB screens, the 30 GiB
reserve and provisional 16 GiB scratch ceiling. An evidence-based
final transaction-policy recommendation awaits A4 live results.

All 100 offline tests, dependency consistency, M0 authentication,
M1 repeat verification, the accepted SF 1 source and pinned M2
evidence, both executable hashes, the 126 vendor file hashes,
484 retained JSON fingerprints, A3 report and monitor hashes,
and the six experimental schema inventories passed. A3 still
has eight approved empty base tables and a free advisory lock.
No database writes or privilege changes were made.

### A4 live-safety results and late-rehearsal hold

The user confirmed provisioning, collation and empty administrator
inventories for both targets. Direct inspection authenticated
`tpch_m2_loader@127.0.0.1`, matched the complete expected grant
inventory, and confirmed both targets' `utf8mb4_0900_bin` collation,
strict mode, FK checking, empty visible inventories and free locks.

| Required A4.1 check | Outcome |
| --- | --- |
| Server timeout | **FAIL against the approved response contract.** At 200 ms, the two-second probe returned 0 with no SQL error after 0.211 seconds. The independent observer saw connection 277 idle. Error 3024 was required. |
| Query cancellation | **FAIL against the approved response contract.** Observer 278 confirmed connection 279's exact active disposable SELECT before issuing KILL QUERY. The server accepted KILL QUERY, the probe returned 0 with no SQL error after about 0.0006 seconds, and the observer then saw A idle. A ran SELECT 1. Error 1317 was required. |
| Client connection interruption | **PASS.** The observer saw connection 280 disappear 5.060 seconds after the disposable client exited. Replacement session 281 ran SELECT 1. |
| Optimizer restoration | **PASS.** The full prior optimizer state and statement timeout matched after normal and interrupted probes. |
| Q15 same-session ownership and contention | **PASS on the recorded Q15 rerun.** Owner 284 got the lock, verified INVOKER and got (1, 1). Contender 283 got 0 after 1.012 seconds. The owner released and the contender subsequently acquired and released. EXPLAIN returned informational Note 1003. |
| Stale Q15 fixture | **PASS.** After creator 285 disconnected, the observer acquired the lock, detected the existing view, and released without altering it. Exact fixture provenance was checked before authorized fixture cleanup. |
| Final object, session and lock cleanup | **PASS.** An independent observer saw empty inventories, no other visible sessions and free locks on both disposable schemas. The schemas remain provisioned. |

The initial Q15 driver stopped on EXPLAIN Note 1003. Its exact
owned fixture was verified and removed before the Q15-only rerun.
The timeout and cancellation mismatch reports were retained. No
error-path pass was awarded based on timing or processlist alone.
Raw logs under ignored `build/m5/` include
`20261206T151854429030Z-a4-live-safety.jsonl`,
`20261206T151927931002Z-a4-live-safety.jsonl`,
`20261206T151927931002Z-a4-owned-fixture-cleanup.jsonl` and
`20261206T152001591857Z-a4-live-safety.jsonl`.

**A4.2 BLOCKED.** The gate remains closed. Full SF 1 insertion,
eight canonical hashes, rollback, post-rollback row checks and the
A3/A4 timing and allocation comparison are **NOT RUN**. The late
target remains empty. A separate approval is needed to amend the
probe SQL while retaining the required error-code checks.

- [x] Provisioning and exact grants checked.
- [x] A3 evidence, six experimental inventories and artifact fingerprints preserved.
- [x] All 100 offline tests, pip check, M0 smoke, M1 repeat and Git hygiene passed.
- [x] Independent final cleanup confirmed.
- [ ] Timeout and cancellation meet the approved SQL error contract.
- [ ] Complete A4.2 canonical verification, rollback and independent empty-table evidence.
- [ ] A3/A4 resource comparison and final Gate 5A acceptance.

Keep atomic SF 10 execution on hold. Current capacity supports
recommending additional available disk before atomic construction
under the conservative model. That recommendation remains subject
to the full A4 evidence and does not authorize execution.

### A4 corrected interruption results and final cleanup hold

The user confirmed manual Workbench error 3024 for the timeout
and 1317 for explicit cancellation, observer confirmation that
both operations ended, usable workers, and restored settings.
The corrected row-source predicates also passed direct tests
through the actual benchmark adapter. Worker 311 reported
TIMEOUT with MySQL 3024 in 0.209 seconds, and worker 312
reported INTERRUPTED with MySQL 1317 in 0.045 seconds. Observer
310 confirmed the exact active cancellation target before the
adapter issued KILL QUERY, then observed both workers idle.
Both workers executed SELECT 1, restored their original
settings and cleared their active registrations. The prior
scalar failures and the Q15 and interruption evidence remain
in place. New raw evidence is
`build/m5/20261206T161015536700Z-a4-adapter-interruption.jsonl`.

Final cleanup remains **BLOCKED**. The safety schema had no
objects and its Q15 lock was free, but read-only inspection
found four idle loader sessions still selecting the safety
schema (306–309). These were outside the adapter run. The late
target was empty, had its exact expected grant, no other
visible session and a free advisory lock. No sessions were
terminated. A4.2 did not start, so full SF 1 rollback and the
A3/A4 comparison remain pending.

### A4.1 closure and A4.2 launch

After the user fully exited MySQL Workbench, direct inspection
confirmed sessions 306–309 had gone. The safety target had zero
objects, no other visible sessions or active test operations and
free advisory locks. The corrected adapter log SHA-256 matched
`83d89c5f037d7844004764a151bfcef1974341f49638ceca08967f81a6a97493`.
A4.1 passed, preserving both the original scalar outcomes and
the earlier Q15, client-interruption and optimizer evidence.

The fresh late target passed direct identity, collation, strict
mode, FK enforcement, exact grant, empty inventory, lock and
session checks. The accepted source manifest and its pinned
reference hashes matched. Shared C: free disk and available
memory before launch were 181,730,816,000 and 31,961,153,536
bytes, above the 40 GiB and 8 GiB start floors.
The documented command launched the authorized late run, and
the gate was closed again after the monitor recorded the runner
holding the target lock and inserting. The running process
retained its approved configuration.

```powershell
& .venv/Scripts/python.exe scripts/tpch_rehearsal_monitor.py --late --admin-confirmed-empty
```

### A4.2 completed late rollback

The 2026-12-07 Taipei rehearsal passed. The accepted SF 1 source
manifest was `a648ec6c15220f922b778ca27b5466414787e63ad2ae3e78b606efce1a93c969`.
The owning transaction verified all inserted counts with zero
insertion warnings. The largest batch was 500 rows and the largest
estimated SQL statement was 267,358 bytes against 4,194,304 bytes.

| S1 relation | Uncommitted rows | Committed rows after rollback |
| --- | ---: | ---: |
| REGION | 5 | 0 |
| NATION | 25 | 0 |
| SUPPLIER | 10,000 | 0 |
| CUSTOMER | 150,000 | 0 |
| PART | 200,000 | 0 |
| PARTSUPP | 800,000 | 0 |
| WIDE_LINEITEM | 6,001,215 | 0 |
| RESIDUAL_ORDERS | 0 | 0 |
| **Total** | **7,161,245** | **0** |

The verifier checked exact canonical values and keys for all
8,661,245 reconstructed rows, including copied-header consistency,
residual disjointness and supplier-part pairings. It confirmed
50,004 customers without orders. All hashes below independently
matched the pinned SF 1 verification report.

| Original relation | Rows | Ordered canonical SHA-256 |
| --- | ---: | --- |
| REGION | 5 | `6bdf964235aa1f647f64b9c8b957e45f38178bb08880560943501ec3e36b3b26` |
| NATION | 25 | `888533fb0e22d227d5f1beb45fb692e1a10b2788335d9760eaaae0c6931d1a41` |
| SUPPLIER | 10,000 | `a8537e7b5b08b1095c59854e94d63c8010a0ae849673d5da184b7cdd6a89c1e4` |
| CUSTOMER | 150,000 | `cf8544dd4bdcd3787faf51cd728441f8dc7652beae0b7acca6a6c9c62eecc9e0` |
| PART | 200,000 | `346c406634e9272a666345679148c75df8dbde119b3354234836f4e34093485d` |
| PARTSUPP | 800,000 | `0747cfa840e2b87bb2ddc72d4d90e8a6918b994003a2adb3a0aa02aade7cb090` |
| ORDERS | 1,500,000 | `ffe2006c0bf0935001ea02a665c4aec227e03c13e6162a4aca4047be16eaf2f1` |
| LINEITEM | 6,001,215 | `f7adaabceedbddef2c178fc494d878ffb1031682bba10b66eb445b3a35c4b18f` |

The transaction began at 00:22:04.201 Taipei time. Insertion
finished at 00:50:10.897. Verification ran from 00:50:12.938
to 00:57:31.527, taking 438.589 seconds. The final resource
check passed at 00:57:31.527, immediately before explicit
rollback. MySQL acknowledged at 01:02:28.841, after 297.313
seconds. The transaction lasted 2,424.640 seconds. There was no data
commit request or commit-intent file. Both advisory-lock releases
were confirmed. The runner's separate read-only transaction
and a second post-monitor check independently found zero rows
and exactly eight approved base tables, with no unexpected objects
or residual sessions. The A3 target remained empty and the
safety fixture schema remained clean. All disposable schemas
were retained.

The runner, monitor and independent review are under ignored
`build/m5/`: `20261206T162203278427Z-rehearse-late/report.json`,
`20261206T162203074182Z-rehearsal-independent.jsonl`, and
`20261206T162203278427Z-rehearse-late/checkpoint-review.json`.
Raw artifact names and timestamps use UTC. Runner SHA-256 was
`638eec46e39dde8cfd8e8f980abc469a1a5b3e95e950515eb45b3d3817612ff8`.
Independent monitor SHA-256 was
`999bed97dbbbde6ef9c9830e1b6e0a1883a5ba287bd921620a33065a03ee8b3e`.

### Final Gate 5A checklist

- [x] A4.1 corrected interruption classifications, cleanup and preserved initial evidence.
- [x] A4.2 exact authorized target, bounded insertion, eight full canonical matches and 50,004 customer participation check.
- [x] Acknowledged rollback, independent zero counts, approved retained tables, no residual sessions and both lock releases.
- [x] 498 monitor samples, 60.187 seconds post-exit, and documented limits.
- [x] A3/A4 comparison and recommendation to require additional available disk before atomic SF 10 construction.
- [x] All 100 offline tests, pip consistency, M0, M1, toolkit and executable fingerprints, 484 retained JSON hashes, six accepted schema inventories and Git hygiene.
- [ ] Owner review and Gate 5A acceptance.

See the [capacity and transaction recommendation](../design/m5/sf10_capacity_and_recovery.md#final-a3-and-a4-comparison-and-sf-10-recommendation).
The late gate is closed and SF 10 execution remains unauthorized.

## Stage A engineering acceptance and capacity hold

The operator accepted Stage A1–A4, the isolated safety suite, the
bounded A3 rollback and the full SF 1 A4 late rollback. Gate 5A
remains open solely for construction capacity and resource
approval. The decision is to retain the atomic transaction
architecture, conditional on conservative capacity and refreshed
preflight. No further progressively larger rollback rehearsal is
required. Restartable bounded transactions remain a contingency
requiring separate approval. The two rehearsals establish no
SF 10 rollback bound or scaling law. SF 10 execution remains
unauthorized.

### Evidence preservation and cleanup readiness

The four A3/A4 runner and monitor SHA-256 fingerprints and the
corrected adapter SHA-256 above were reverified. The monitor files
contain all 50 and 498 samples, respectively. Both reports record
acknowledged rollback, independent zero counts and both lock
releases, with no commit-intent files. The accepted source, 484
retained JSON fingerprints, 126 original vendor files and both
accepted executables matched. Preserve the original failed attempts,
Q15 and cleanup records, the post-monitor review and all raw
rehearsal reports under ignored `build/m5/`.

| Additional retained record under build/m5 | SHA-256 |
| --- | --- |
| `20261206T141109883150Z-retained-evidence-sha256.json` | `617d8aab3a5cbde17bea465c534020e8383985980392eb1925edf80200b93bb4` |
| `20261206T151854429030Z-a4-live-safety.jsonl` | `41f9d1626d24dd4b59459624b29ad51aa229f1e1a1afbd8a419f8a3a779aea22` |
| `20261206T151927931002Z-a4-live-safety.jsonl` | `4da72760c90b91f3a8d9460fbf4dda8b6a69a17c76836ecbe2c18165e567add8` |
| `20261206T151927931002Z-a4-owned-fixture-cleanup.jsonl` | `03a2f85e2eba6aaaed11d34157edb2404c23490754894d39c1ac49139387ebba` |
| `20261206T152001591857Z-a4-live-safety.jsonl` | `5006556edb1b71bd2f0c336444a38109f32db9179c99fc9427c0453642eb8059` |
| `20261206T162203278427Z-rehearse-late/checkpoint-review.json` | `30b85360792f27022be7e24d5a0ff66afe1dbc2649d0d04fe00149b7e6b18af4` |

At closure, the exact loader grant inventory matched, including
all six accepted schema grants and Q15 object grants.
`partial_revokes` was 0. Both disposable rehearsal schemas
had exactly eight approved base tables and zero rows. The safety
schema had no objects. All three disposable schemas had free
locks and no remaining sessions. The acknowledged rollbacks and
independent zero counts leave no unresolved transaction outcome.

| Disposable schema | Clustered/data bytes | Secondary-index bytes | Internal free bytes |
| --- | ---: | ---: | ---: |
| `tpch_m5_live_safety` | 0 | 0 | 0 |
| `tpch_s1_rollback_rehearsal` | 511,918,080 | 95,961,088 | 658,505,728 |
| `tpch_s1_late_rollback_rehearsal` | 1,721,155,584 | 419,414,016 | 2,334,130,176 |

The two rehearsal schemas report 2,748,448,768 combined data
and secondary-index bytes. These are allocation estimates.
Internal free bytes do not measure volume space that DROP will
recover. The [exact administrator inspection, revoke, drop and
postcheck SQL](../design/m5/rollback_rehearsal.md#administrator-cleanup-for-the-three-disposable-schemas)
is prepared for separate operator execution. No cleanup ran.

### Resource hold

The accepted A4 final sample was 166.65 GiB free, 32.35 GiB
below the conservative screen. The closure snapshot on the shared
C: volume showed 952.86 GiB total, 786.22 GiB used, 166.64 GiB
free, and 29.10 GiB available RAM. Workspace file lengths included
1,120,023,860 bytes of generated data and 53,199,088 bytes under
`build/`. Retain these reproducibility artifacts. The only
identified low-risk workspace opportunity is regenerable Python
bytecode, about 0.52 MiB. The disposable schemas may be removed
after separate approval and fresh verification. Recheck actual
volume space afterward. Additional volume capacity remains the
practical way to clear the screen.

Retain 107 / 150 / 199 GiB, the 30 GiB protected runtime reserve,
the provisional 16 GiB verifier scratch ceiling, the existing
phase floors, independent monitoring, and recovery safeguards.
Treat 210–220 GiB as the operator's proposed operating target.
Capacity authorization requires fresh shared-volume and memory
preflight and a defensible conservative budget.

### Proposed engineering commit inventory

Base and current HEAD are
`d9f022534e5e9faf0c6bcb07405bd0a958d58a48` on
`feat/m5-formal-experiments`. The 15 files below are the complete
proposed inventory. Runtime evidence, local review helpers and
toolkit files remain ignored. Reproducibility metadata needed in
Git is already recorded in the protocol, capacity and milestone
documents and the deterministic planner. No unrelated tracked
or untracked change requiring inclusion was found. The ignored
`debug.log` and local editor settings are outside the inventory.

- Implementation: `scripts/generate_tpch.py`, `scripts/tpch_capacity_trial.py`,
  `scripts/tpch_experiment_plan.py`, `scripts/tpch_rehearsal_monitor.py`,
  `scripts/tpch_sf10_construction.py`, `scripts/tpch_sf10_workload.py`.
- Tests: `tests/test_tpch_validation.py`, `tests/test_tpch_experiment_plan.py`,
  `tests/test_tpch_sf10_adapters.py`.
- Design: `docs/design/m5/concurrent_q15_design.md`,
  `docs/design/m5/experimental_protocol.md`, `docs/design/m5/rollback_rehearsal.md`,
  `docs/design/m5/sf10_capacity_and_recovery.md`, `docs/design/m5/workload_measurement_protocol.md`.
- Milestone and evidence fingerprints: `docs/milestones/M5_formal_experiments.md`.

Proposed message: `feat: qualify SF10 construction and workload recovery infrastructure`.
The index is empty and the changes are ready for operator review.

- [x] Stage A engineering and isolated live evidence accepted.
- [x] Preserve all accepted evidence and close the late and formal execution gates.
- [x] All 100 offline tests, pip consistency, M0 smoke, M1 repeat, tool and evidence fingerprints, and all six accepted inventories passed.
- [x] Exact disposable cleanup SQL and commit inventory prepared.
- [ ] Operator approval and execution of disposable-schema cleanup.
- [ ] Operator approval of the engineering commit.
- [ ] Additional available disk, refreshed preflight and explicit Gate 5A capacity approval.

## M5-B revised experiment readiness

The operator accepted A1–A4 and revised the formal experiment to
SF 0.01 and SF 1. The original SF 10 construction gate was never
passed. Its capacity hold is superseded only for the existing
two-scale study. SF 10 execution stays closed, with historical
construction, capacity and rollback evidence retained.

Stage A is recorded in commit
`1fc66057969120560351e4a8f4c5c7479b563190` with the accepted
15-file engineering inventory above and message
`feat: qualify SF10 construction and workload recovery infrastructure`.
All 100 offline tests and preservation checks passed before staging.
The working tree was clean after the commit and before B2.

The [final experiment matrix](../design/m5/two_scale_experiment_matrix.md)
defines RQ1–RQ6, the six existing targets, 528 planned latency
attempts, 36 primary throughput windows, and the 24-attempt
supplementary SF 1 optimizer arm. The original throughput budget
is 21 hours. A matched 10.2-hour proposal is subject to separately
approved feasibility. The new scope does not apply the 199 GiB
construction screen to these read-only workloads. The protected
30 GiB runtime reserve and all guard mechanisms remain.

| Scale | Source-manifest SHA-256 | Canonical rows | S0 stored | S1 stored | S2 stored |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.01 | `bd5e455aae52e0443f15725896309835e58db6e20956dc78582aca484443bf49` | 86,805 | 26,630 | 71,805 | 86,805 |
| 1 | `a648ec6c15220f922b778ca27b5466414787e63ad2ae3e78b606efce1a93c969` | 8,661,245 | 2,660,030 | 7,161,245 | 8,661,245 |

The direct engineering inspection checked exact live counts,
approved DDL, indexes, constraints, grants, free locks, lack of
unexpected objects and a common current server/session baseline.
Retained complete canonical verification supplied the content
evidence. No populations were reloaded and no fresh full
canonical pass was required. The successful evidence report is
`build/m5/two-scale-inspect-20261206T174004461491Z/readiness.json`.
The observed engineering allocation totals in S0, S1 and S2
order were 18,087,936 / 25,247,744 / 19,169,280 bytes at SF 0.01,
and 1,660,239,872 / 2,235,138,048 / 1,608,531,968 bytes at SF 1.
Formal storage and native JSON measurement remain pending.

The runner verified all 132 typed result oracles including LIMIT
companions against pinned M4 evidence. Pilot direct equivalence,
SF 1 direct equivalence and SF 1 supplied-answer comparisons
remain distinct. SF 1 S0 Q17 and Q20 retain their default timeout
labels and use the separate qualification-only successful results
as equality oracles if a formal default attempt completes.
Physical plans cover all 66 SF 1 entries and 63 of 66 pilot
entries. Only the three SF 0.01 Q15 EXPLAIN plans are missing.
The matrix contains exact SHOW VIEW administrator SQL for review.
Existing Q15 runtime privileges suffice for the unchanged lifecycle.

- [x] Stage A engineering commit and preservation verified.
- [x] Two-scale scope, six target mappings and exact read-only inventory checks.
- [x] Scale-specific manifests, SQL, parameter and result binding.
- [x] Allocation, redundancy, complexity and physical-plan preparation.
- [x] Guarded latency and throughput adapters and separate SF 1 sensitivity.
- [x] Resource policy, feasibility plan, result contracts and final experiment matrix.
- [x] 107 offline tests passed, preserving the accepted 100.
- [ ] Gate 5B owner review, exact-object plan grant approval, and separately approved M5-C measurement.

All formal measurements remain disabled.

## M5-C formal storage, redundancy, and complexity evaluation

The operator accepted Gate 5B and authorized M5-C on
`feat/m5-formal-experiments` at M5-B commit
`aff7c5d02fcc71852b69efc18b804c590104d4a6`, following Stage A
commit `1fc66057969120560351e4a8f4c5c7479b563190`.
The [M5-C results and reproduction record](../design/m5/storage_redundancy_complexity_results.md)
contains collection timestamps, commands, per-artifact
fingerprints, accepted target mappings, plan coverage,
relative metrics, and the bounded performance feasibility
proposal. Raw results remain in ignored `build/m5/`.

All six formal allocation snapshots matched the historical
totals. S1 was largest at both scales. S0 was 5.64% smaller
than S2 at SF 0.01 and 3.21% larger at SF 1, using S2 as the
denominator. S1-to-S2 reductions were 24.08% and 28.03%.
The measured S1 redundancy consisted of 45,175 and 4,501,215
excess headers. S0 native JSON exceeded the accepted serialized
representation by 14.08% and 13.72%, respectively.

All 66 structural vectors agreed across scales. The plan
inventory binds 129 retained plans and three newly captured
nonexecuting pilot Q15 plans, covering all 132 default entries.
All three exact SHOW VIEW grants were independently confirmed.
Each capture recorded Note 1003, verified lock ownership,
removed its INVOKER view and released the lock. Independent
rechecks confirmed the six accepted populations, no residual
Q15 views and free locks. The original SF 1 Q17/Q20 default
timeouts and separate adjusted plans remain preserved.

The initial JSON collector attempt encountered a reserved-word
syntax error before creating any Q15 view. It was retained;
the corrected attempt completed. The standalone collector now
has its execution gate closed. No formal timings, feasibility
runs, optimizer sensitivity, schema maintenance or SF 10 work
were performed.

- [x] Six formal allocation and exact stored-count snapshots, historical comparison and relative metrics.
- [x] Logical redundancy and native JSON measurements verified at both scales.
- [x] 66 logical combinations and 132 default plans, including all three pilot Q15 captures.
- [x] Independent Q15 cleanup, exact preserved inventories, and lock checks.
- [x] Cross-scale interpretation, machine-readable and plot-ready outputs, and matched feasibility proposal.
- [x] 112 offline tests, dependency consistency, M0 smoke, M1 repeat, 126 vendor files, two executables, 484 retained fingerprints, 132 typed oracles and accepted A3/A4 evidence verified.
- [x] Storage, latency, throughput, sensitivity and SF 10 execution gates closed.
- [ ] Gate 5C owner review and separate performance authorization.

## M5-D0 bounded latency feasibility

The operator accepted Gate 5C and authorized D0 only, from
`d910894b7032c930c4f8123d3d930707d69f0fc0` on
`feat/m5-formal-experiments`. The [D0 protocol and results](../design/m5/performance_feasibility.md)
records all 24 attempts in order, source and workload binding,
resource samples, Q15 stage timings and raw evidence hashes.
Both scales and all three designs used the common default and
a 900-second server SELECT limit. No warm-ups or formal timing
repetitions were collected.

All 24 attempts were accounted for. Twenty-two completed and
matched their exact typed oracles. SF 1 S0 Q17 and Q20
returned MySQL 3024 after approximately 900 seconds each,
confirming the prior default-timeout exposure. Both operations
ended and the workers disconnected. All six Q15 lifecycles
and the independent final object and lock checks passed.
One concurrent watchdog recorded 371 resource samples with
no floor breach. Full runner wall time was 1,871.495 seconds.

Keep the common 900-second policy, balanced order and full
528-attempt formal design pending review. Use the D0 runtime
scenarios for staffing. Retain the original 21-hour versus
proposed 10.2-hour throughput alternatives. A matched 5 + 30
minute one-worker feasibility window in each of the six
groups is proposed first. The shorter design has not been
adopted. Neither throughput feasibility nor formal performance
was executed. The D0 gate was closed after the launch.

- [x] Exact implementation, six inventories, M5-C results and typed oracle preflight.
- [x] All 24 attempt outcomes, timeout classification, Q15 cleanup and independent final audits.
- [x] Runtime scenarios and matched throughput feasibility proposal.
- [x] 115 offline tests, pip consistency, M0 smoke, M1 repeat, 132 result oracles and plans, 484 retained fingerprints, 126 vendor hashes, two executable fingerprints, A3/A4 and Git hygiene.
- [ ] Gate 5D0 owner review and separate authorization before D1 or throughput.

## M5-D1a execution reliability engineering

The operator accepted the original D1 preflight hold. The
one-scale route, shared execution gate, unverified server-end
handling and lack of durable pause/resume blocked formal
execution. Zero D1 attempts were admitted.

The [execution and recovery protocol](../design/m5/formal_latency_recovery.md)
records the dedicated closed gate, exact future commands,
SQLite commit and crash boundaries, independent timeout
reconciliation, and segment provenance. The original
preflight SHA-256 remains
`801012f589f183097904c2d4c416932a08412e01c6cbaa577df99b98a83d15b1`.
All 528 D1 entries exactly match its positions and original
fields. The augmented canonical schedule digest is
`ea4b037d3d73407fd650a9c1d2c712995c82cbab138b43706c36cf594762c219`.
There are 132 matched checkpoints across one experiment.

Read-only readiness report
`build/m5/d1a-readiness-20261207T021714296918Z.json` has SHA-256
`f59e3ecba640b0ef0445ab04d196a78a42ca44dcb3abe047ffa2fc736a8db544`.
It records six exact inventory and grant checks, approved
settings, all scale and oracle bindings, and free locks.
Free disk was 178,606,276,608 bytes and available RAM was
29,428,707,328 bytes. The D1 gate was closed.

- [x] Immutable schedule, two-scale identity, and durable dispatch, observation, and terminal records.
- [x] Independent timeout reconciliation, Q15 checks and unresolved-operation hold.
- [x] Matched pause, exact journal and manifest resume binding, duplicate rejection, and segment provenance.
- [x] 125 offline tests, all 115 accepted tests preserved, and six read-only inventories.
- [x] Accepted A3/A4, M5-C, D0, 484 retained JSON, 126 vendor and two executable fingerprints preserved.
- [x] Zero formal attempts and closed performance gates.
- [ ] Gate 5D1a owner review before any gate opening.

## D1b completed formal latency

The original gate-opening identity
`ad391969a543cc0461a9b00d850d16973e41f436` admitted three
attempts and stopped on unresolved worker disappearance.
The immutable aborted journal and later independent audit
remain in the [incident archive](../design/m5/formal_latency_recovery.md#d1b-worker-teardown-incident-and-correction).
No aborted or engineering verification observations were used
as final formal attempts. All 12 authorized Q6/Q15 cleanup
probes passed before the corrective execution commit
`22ad8852f6928b12ef29fb399fdec5f655ad5d76`.

The fresh run completed all 528 attempts and all 132 matched
blocks in one segment. The 132 warm-ups produced 130 correct
completions and two timeouts. The 396 measured attempts
produced 390 correct completions and six timeouts, all in
SF 1 S0 Q17 and Q20. Every timeout was independently
reconciled. All 24 Q15 lifecycles and independent final
schema and lock checks passed. The dedicated D1 gate is closed.

The [formal latency results](../design/m5/formal_latency_results.md)
records the command, execution hash, exact evidence hashes,
relative and cross-scale methods, result and timeout counts,
Q15 medians, resource and segment evidence, RQ4/RQ6 findings,
and the proposed throughput coverage review. The raw journal,
machine-readable results and plot-ready export remain ignored.
The tracked read-only exporter reproduced both outputs exactly.

- [x] Original schedule, 528 admitted and terminal attempts, no unresolved or unattempted entries.
- [x] Correctness, confirmed timeout classification, Q15 cleanup, and all six inventories verified.
- [x] Per-query, Q15, relative, and cross-scale exports and preliminary findings prepared.
- [x] 130 offline tests and accepted fingerprint preservation verified.
- [x] D1 gate closed and other execution boundaries preserved.
- [ ] Gate 5D1 owner review before any throughput work.

## D2a matched one-client throughput feasibility

Gate 5D1 was accepted. The operator authorized only the six
bounded feasibility windows from D1 results baseline
`8e7d52536481c042439522ad0105fb87ee124541`. The preparation
commit `ac5fdc7dc98a77cbfb4c64644a572c9f6a4a2326` introduced
the dedicated coordinator, its tests, and the
[D2a protocol and complete results](../design/m5/throughput_feasibility.md).
It reused the result adapter, persistent workers, journal, and
independent reconciliation. Seed 1729 and the immutable six
window definitions preserved the same 22-query permutation.

All six windows reached clean terminal records. The journal
accounts for 114,516 attempts, with 114,514 validated passes
and two confirmed timeouts. There were 99,075 correct
in-window measured completions. Five groups met the coverage
diagnostic. SF 1 S0 admitted eight distinct identities and
completed six correctly within the window. Q20 timed out
inside measurement, and Q17 was outstanding at the deadline
and timed out in the drain. The coverage finding is retained.

Every window closed its only worker and confirmed a clean
Q15 state. Final six-target audits passed and no resources
breached their floors. The watched journal and all six sample
logs remain ignored with byte-reproducible report exports.
The operator accepted all six D2a windows and the coverage
failure. Neither fixed-time design was selected for execution.

- [x] Six authorized windows and all attempts reconciled.
- [x] Measured/warm-up boundaries, coverage, late drain, and cleanup verified.
- [x] D1 journals and exports preserved, final database and Q15 checks passed.
- [x] 134 offline tests, dependency, M0, M1, and accepted fingerprint preservation checks passed.
- [x] Dedicated feasibility gate closed, with all other performance gates closed.
- [x] Gate 5D2a owner review complete at `5ea9293edc05784cfaaa1e9adf6661ce09acb015`.

## D2b-P equal-work throughput preparation

The [equal-work protocol](../design/m5/equal_work_throughput.md)
defines successful analytical operations per elapsed time for a
predefined complete offered workload. The proposed schedule uses
20 measured cycles per worker at SF 0.01 and one at SF 1, with
natural cache state and no dedicated warm-up. Three matched
repetitions give 18 runs per client arm, with 4,158 one-client
and 16,632 four-client offered operations. Cycle counts and the
warm-up policy await approval. Timeout durations remain part of
the makespan, with the outcomes counted separately.

The coordinator binds exact schedules and inputs to a clean
implementation commit. It records a shared barrier, durable
operation facts, resource observations, independent cleanup and
safe run boundaries. Both execution gates are closed.

- [x] 142 offline tests, dependency consistency, M0 smoke test and M1 repeat comparison passed.
- [x] Read-only audit of all six schema inventories, DDL, indexes, grants, settings, objects, locks, 132 typed oracles and 132 physical plans passed.
- [x] D1 and D2a exporters reproduced four outputs byte for byte. D1 archive, D2a results, A3/A4, 484 retained JSON fingerprints, 126 vendor files and both executables verified.
- [x] Read-only resource preflight passed with 167.43 GiB disk free and 26.06 GiB available memory at the sampled point.
- [ ] Owner approval of proposed protocol and exact one-client manifest, followed by a separately authorized gate opening and refreshed preflight.
- [ ] Separate four-client authorization after one-client review and resolution of the proposed targeted concurrent Q15 safety check.

## D2b-1 one-client authorization

The operator accepted D2b-P at
`5b45ca15f298b0b5986dce31b1775649eb7d56fd` and approved 20 pilot
cycles, one SF 1 cycle, three repetitions, natural cache state
without dedicated warm-up, the default optimizer and 900-second
SELECT timeout. Only the one-client gate opens. The original
manifest remains pinned at
`d19dc7e8576e49139144232cecd6e3bc6341fb7afd035357991d14e8dfe38630`.
The documented prepare command binds a second manifest to the
gate-opening commit. Its schedule, source, parameters, oracles,
server conditions and policy must equal the approved original
before the run can start.

### D2b-1 completion

All 18 one-client runs finished in a single segment under execution
commit `58558b882321e2e9940002b2caf4942142af6f85`. The journal
reconciled all 4,158 offered operations. There were 4,151 exact
successes and seven confirmed SF 1 S0 timeouts. Q17 and Q20 timed
out in every repetition, and Q9 timed out in repetition three.
All other operations passed. The segment took 10,208.430 seconds
including teardown. All 189 Q15 lifecycles and 18 worker closure
checks passed. The one-client gate is closed.

The [one-client results](../design/m5/equal_work_one_client_results.md)
records all run outcomes, both manifest hashes, resource and cleanup
evidence, plot-ready exports, comparisons and the proposed targeted
Q15 overlap check. The four-client gate remains closed.

- [x] Exact schedule and all offered operations reconciled.
- [x] Independent six-target audit, Q15 cleanup and worker disappearance passed.
- [x] 142 offline tests, M0, M1, dependency, preservation and reproducible export checks passed.
- [x] Both equal-work execution gates closed.
- [ ] Owner review before any multi-client operation.

## Final experimental closure

The operator accepted D2b-1 at
`f58686fcabfaa9192f4e259984f5e80b6584db9b` and concluded formal
experimentation. Final scope is SF 0.01 and SF 1 across S0, S1 and
S2, covering allocation, targeted redundancy, native JSON,
logical structure, default physical plans, single-client latency,
and single-client equal-work throughput. SF 10, four-client
throughput, the Q15 overlap check and optimizer sensitivity are
deferred. Eight-client throughput, writes, energy and additional
designs are outside scope. All execution gates, including the
historical isolated rehearsal gate, are closed.

- [x] Final experiment scope, accepted runs, feasibility and incidents documented.
- [x] Storage, redundancy, JSON, complexity, latency and throughput consolidated.
- [x] Evidence registry, metric dictionary, research questions and limitations linked.
- [x] Report tables and 13 figure datasets reproduced byte for byte.
- [x] 144 tests, dependencies, M0, M1, six inventories and retained fingerprints verified.
- [x] Historical exporters verified, with raw journals and generated outputs kept outside Git.
- [x] M6 handoff prepared for owner review.

The [final results](../design/m5/final_experimental_results.md)
record the artifact fingerprints and reproducibility checks.
The [M6 handoff](../design/m5/m6_handoff.md) identifies the
reference sources and proposed tables and figures. M6 remains
pending final M5 review.
