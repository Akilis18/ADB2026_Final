# Formal workload measurement proposal

This proposal records the protocol's development. M5 closed with formal
two-scale latency and one-client equal-work throughput. SF 10, concurrent
throughput and optimizer sensitivity are deferred. See the
[final experimental results](final_experimental_results.md) for the frozen scope.

The [D1 recovery protocol](formal_latency_recovery.md) governs
primary two-scale latency. It supersedes earlier execution
guidance for pausing and resuming that workload.

## Latency

Use all 22 query identities, three schemas, one established client,
one warm-up per query and schema, and three measured repetitions.
Replay identical parameter SQL and captured optimizer/session values.
Use a matched block per query with seed 271828 to permute query order
and a seeded three-way rotation to balance schema position. Before
the first measured attempt, run the warm-up for that query/schema.
Record warm-up outcomes as separate rows. Use a naturally warm
buffer pool, with no cache flush or server restart between attempts.
Log run order, previous operation and background activity. Warm-up
can reduce startup effects but cannot ensure identical cache contents.

Use a monotonic nanosecond clock. Start query latency immediately
before sending the prebuilt SELECT. Stop when the result iterator
is exhausted. Include server execution, transfer and complete
consumption. Exclude connection creation, client-side comparison,
plan capture and preparation. Also record end-to-end operation
duration from dispatch through cleanup. For Q15, record lock wait,
view creation, SELECT fetch, and cleanup separately. Successful
completion requires cleanup in addition to completed consumption.
Exclude result validation from both durations and perform it in the
qualification stage. Preserve raw outcomes and result integrity
identities. If cleanup fails, classify the operation as failed even
if the SELECT completed.

Propose 900 seconds server SELECT timeout and 30 seconds metadata
and Q15 lock waits as initial common bounds. Apply identical bounds
to every schema in a run identity. Preserve timeout, operational
error, cleanup failure and aborted categories. Record elapsed
attempt time separately and leave completed latency unset on a
timeout. Abort a block on resource or integrity precondition
failure, preserve every attempt, and record any unattempted rows.
Three measured passes would produce 198 scheduled attempts and
66 warm-ups. The worst-case budget can exceed two days at the
proposed timeout. Approve a staged feasibility check and final
time budget before booking the full run. Do not selectively drop
slow queries or change paired bounds after seeing outcomes.

## Throughput

Propose 1, 4 and 8 closed-loop clients with one connection per
worker, one active schema per run, fresh common configuration,
five minutes of warm-up and a 30-minute measurement window,
three repetitions. Confirm window length and levels after a
separately approved feasibility check. The machine has 12 cores
and 20 logical processors, but the small buffer pool and expensive
SF 1 JSON queries make concurrency feasibility uncertain. Escalate
1 then 4 then 8 only after resource and cleanup review.

Each worker repeats the same seeded 22-query permutation with a
distinct balanced starting offset; reuse the exact worker schedule
across paired schemas. Admission is closed-loop. A worker requests
its next item after finishing the previous lifecycle, so offered
count is the actual number started, with no external target arrival
rate. Use a common barrier and monotonic phase boundaries. For each
worker, label work by admission phase. At measurement start do not
count warm-up admissions that finish in the measurement window.
Stop admitting at the measurement deadline. Record outstanding
work and allow per-statement bounded drain. Late completions are
recorded separately. If a worker connection fails, retain its
attempt status and stop or mark the run incomplete under the
predeclared common rule, without silently replacing the worker.

The numerator is successful start-and-finish-within-window
operations, including Q15 cleanup, and the denominator is actual
scheduled window length. Report admitted mix, completed mix, per
identity successes, timeouts, errors, incomplete boundary work,
worker participation, drain times, and resource traces.
Closed-loop completion mix can diverge when queries are expensive.
Compare throughput alongside the realized mix and failures. List
all three repetitions and report median and range as descriptive
summaries. Do not give official QphH or TPC-H throughput scores.

## Optimizer, interruption and offline tooling

Use a common captured default optimizer for primary experiments.
Retain M4's original S0 Q17/Q20 default timeouts and separate
qualification-only successes. The proposed sensitivity experiment
uses Q17 and Q20, the same seed 1729 SF 10 SQL, one worker, one warm-up
and three matched attempts with session derived_merge=off across all
schemas. Capture default and adjusted EXPLAIN separately. Restore
the captured session setting even on failure and close the connection
if restoration cannot be confirmed. Report primary and sensitivity
results, failures, resource observations and plans in distinct
run namespaces.

Record source/SQL/parameter hashes, schedule and optimizer
fingerprints, platform/session identity, phase and worker, resource
samples, operation and fetch timings, rows, errors, timeouts and
cleanup. File creation should be exclusive with immutable incident
records. A watchdog checks source snapshot, available memory and disk,
and interrupts only its own operation under a preapproved policy.
Use server timeout first. A blocked operation or lost client must
leave a reconciliation record and stop admissions if Q15 ownership
cannot be verified.

The offline planner validates exact targets, manifest identity when
provided, and schedule settings. Its synthetic harness exercises
complete result consumption, monotonic timing, error classification,
barrier coordination and cleanup. Stage A2 added the separate guarded
MySQL cursor and worker adapters. Live verification of timeout,
watchdog cancellation and Q15 recovery is pending isolated tests
under separate approval. Run SF 10 result qualification before timing.

```powershell
& .venv/Scripts/python.exe scripts/tpch_experiment_plan.py --scale-factor 10 --stage s2 --schema tpch_original_sf10 --kind latency
& .venv/Scripts/python.exe scripts/tpch_experiment_plan.py --scale-factor 10 --stage s2 --schema tpch_original_sf10 --kind throughput --workers 4
& .venv/Scripts/python.exe scripts/tpch_experiment_plan.py --scale-factor 10 --stage s2 --schema tpch_original_sf10 --kind sensitivity
```

Each command emits a three-schema schedule in ignored build/m5.
The target arguments confirm an approved mapping, with the selected
schedule still paired across all three schemas. After generation,
include --manifest and --manifest-sha256. A missing digest means
the schedule is a draft, not a run authorization.

## Stage A2 adapters and implementation bounds

The adapters use server session max_execution_time of 900 seconds,
30-second metadata and Q15 lock waits, and a 960-second connector read
timeout. MySQL timeouts are classified separately from SQL errors and
incorrect results. The watchdog samples during query execution and
requests KILL QUERY only for its registered SELECT and the exact
target and loader account, through a separate connection. It does not
kill a worker's cleanup or DDL. A disconnect, failed cancellation
or unconfirmed cleanup requires read-only reconciliation. A forced
read stop can leave a transient view and is an incident, not permission
to drop an unfamiliar object. These interruption paths require live
isolated verification.

The worker uses a barrier, monotonic admission/deadline timestamps,
complete result consumption and a common query order per worker offset.
Window summaries use the half-open interval starting at measurement
start and ending immediately before its deadline. A measured attempt
must both enter and complete in that interval to count as a success.
Warm-up and late drain keep their separate phase identities. A failed
worker stops new admissions and leaves the retained events. Concurrency
at four requires its own escalation approval. Eight requires both
escalation approvals. The code schedules one concurrency level at
a time. A 30-minute window can admit very few queries if multiple
attempts reach 900 seconds, so results require coverage review before
offering comparisons. If the feasibility run has poor query coverage,
propose a longer common matched window or report throughput for a
separately approved narrower mix. Do not drop timeouts from the
original all-22 design retroactively.

Client canonical comparison and result fingerprinting are logged
separately from fetch time. This common client overhead still delays
closed-loop admission. The connector timeout bounds individual reads
and is not an absolute transport deadline. Rehearse server timeout,
cancellation races and connection cleanup on an isolated target
before enabling a formal run.

The qualification adapter requires a pinned canonical profile,
independent verification for all three schemas, selected default
session configuration, and the validated seeded SF 10 input artifact
manifest. It runs all direct comparisons with full ordered LIMIT
candidates under a row ceiling, with 250,000 buffered rows per
query/candidate scan and 750,000 retained rows across qualification.
If a limit is exceeded, stop and review a disk-backed comparator.
SF 1 supplied answers remain a separate contract. A separately
approved S0 Q17/Q20 timeout retry records unchanged SQL under a
distinct qualification-only condition and restores the default.
Formal sensitivity adjusts all three schemas and writes separate
reports. Timed runs bind to the pinned successful qualification and
recheck exact typed values outside the SELECT fetch boundary.

### Future CLI

Prepare a JSON array of the approved session sql_mode,
transaction_isolation, div_precision_increment and complete
optimizer_switch string in that order. Pin its SHA-256. All
commands below remain disabled pending the appropriate execution gate.

```powershell
$binding = @('--scale-factor','10','--stage','s2','--schema','tpch_original_sf10',
  '--implementation','<reviewed-implementation-id>',
  '--manifest','build/tpch/queries/sf10/artifact-manifest.json','--manifest-sha256','<manifest-sha256>',
  '--data-directory','data/sf10','--profile','<profile-report>','--profile-sha256','<profile-sha256>',
  '--defaults','<default-session-json>','--defaults-sha256','<default-session-sha256>',
  '--verified','s2','<S2-report>','<S2-sha256>','--verified','s0','<S0-report>','<S0-sha256>',
  '--verified','s1','<S1-report>','<S1-sha256>')
& .venv/Scripts/python.exe scripts/tpch_sf10_workload.py --kind qualification --approve qualification @binding
$qualified = @('--qualification','<qualification-report>','--qualification-sha256','<qualification-sha256>')
& .venv/Scripts/python.exe scripts/tpch_sf10_workload.py --kind latency --approve latency @binding @qualified
& .venv/Scripts/python.exe scripts/tpch_sf10_workload.py --kind throughput --approve throughput --workers 1 @binding @qualified
& .venv/Scripts/python.exe scripts/tpch_sf10_workload.py --kind throughput --approve throughput --approve workers-4 --workers 4 @binding @qualified
& .venv/Scripts/python.exe scripts/tpch_sf10_workload.py --kind throughput --approve throughput --approve workers-4 --approve workers-8 --workers 8 @binding @qualified
& .venv/Scripts/python.exe scripts/tpch_sf10_workload.py --kind sensitivity --approve sensitivity @binding @qualified
```

If separately approved, the qualification command may use
--approve qualification-retry with --retry-query 17 or
--retry-query 20. The adapter applies it only after a matching
default S0 timeout. The resulting qualification evidence remains
distinct from primary and formal optimizer-sensitivity outcomes.
## A4 isolated live-safety runbook

This runbook is prepared for separate approval. Execute the SQL in
MySQL Workbench, with separate loader connections A and B and an
administrator observer when visibility is insufficient. Use only
`tpch_m5_live_safety`; provision and later clean it with the exact SQL
in the [Q15 safety fixture](concurrent_q15_design.md#a4-isolated-q15-safety-fixture).
The two loader sessions require schema SELECT. The Q15 steps also
require exact-object CREATE VIEW, DROP and SHOW VIEW. No global
privileges are needed if same-account control is available.

Before every attempt, capture the UTC time, target, authenticated
account and connection IDs. Require the expected empty inventory
outside fixtures, and free disk of at least 30 GiB and available
RAM of at least 8 GiB. Stop further attempts below 30 GiB disk or
4 GiB RAM. Allow at most one sleeping SELECT and one control action
at a time. Capture actual error codes, processlist observations and
cleanup results in a new ignored `build/m5` run directory. Retain
failed attempts. Use the 15-second SELECT below as the server-side
test bound and treat any unresolved state at 30 seconds as uncertain.

On A and B, check `SELECT DATABASE(),CURRENT_USER(),CONNECTION_ID();`
after `USE tpch_m5_live_safety;`. On B, inspect the exact numeric
A connection ID before acting and afterward to see whether it is
idle or gone. Replace `<A_ID>` only with the freshly recorded ID.

```sql
SELECT ID, USER, DB, COMMAND, INFO
FROM performance_schema.processlist WHERE ID = <A_ID>;
```

1. **Server timeout.** On A, save and set the session variables below.
   Expect error 3024 before the two-second SELECT finishes. Continue
   with restoration even if Workbench stops processing after the error.
   B checks A is idle within five seconds. A verifies exact restoration
   and a usable session. An unexpected result or error is FAIL. An
   unobserved server state is UNCERTAIN.

   ```sql
   SET @saved_timeout=@@SESSION.max_execution_time;
   SET @saved_optimizer=@@SESSION.optimizer_switch;
   SET SESSION optimizer_switch='derived_merge=off';
   SET SESSION max_execution_time=200;
   SELECT IF(SLEEP(2)=0,1,0) AS m5_timeout_probe;
   -- Run the remaining commands even if the previous statement raised an error.
   SET SESSION max_execution_time=@saved_timeout;
   SET SESSION optimizer_switch=@saved_optimizer;
   SELECT @@SESSION.max_execution_time=@saved_timeout AS timeout_restored,
          BINARY @@SESSION.optimizer_switch=BINARY @saved_optimizer AS optimizer_restored;
   SELECT 1;
   ```

2. **Query cancellation.** Set A's max execution time to zero for
   this attempt and save its prior value. Start
   `SELECT IF(SLEEP(15)=0,1,0) AS m5_cancel_probe;` on A. On B,
   confirm the ID, exact schema and account, `COMMAND='Query'`,
   and the marker `m5_cancel_probe` in INFO. Then issue
   `KILL QUERY <A_ID>;`. Expect MySQL error 1317 on A or record
   the actual result, B observing A idle within five seconds,
   and `SELECT 1` working on A after restoring its prior timeout.
   Natural completion is FAIL for cancellation. Client-side
   timeout without server evidence is UNCERTAIN. If the same-account
   cancellation is denied, record the code and use the already
   provisioned administrator for exactly one verified ID only after
   approval. No loader privilege expansion is proposed.
3. **Worker disconnect.** On a fresh A, set max execution time to zero
   and start `SELECT IF(SLEEP(15)=0,1,0) AS m5_disconnect_probe;`.
   Confirm A's server state from B, then disconnect A's Workbench
   connection. If Workbench cannot close a busy session, use a
   disposable MySQL CLI connection and close that client only. If the
   installed client is on PATH, start it with
   `mysql --host=127.0.0.1 --port=3306 --user=tpch_m2_loader --password --database=tpch_m5_live_safety`
   and enter the password at its prompt. B must
   observe A disappear within 30 seconds and a replacement A must get
   a new ID and run `SELECT 1`. A surviving session at the bound is
   UNCERTAIN and requires administrator inspection. Preserve the
   observation of natural server completion if the SELECT outlives
   the client. This tests connection cleanup and does not establish
   immediate cancellation.
4. **Optimizer restoration after success.** On a fresh A, capture
   the original optimizer, set `derived_merge=off`, run `SELECT 1`,
   restore and compare the whole value with the SQL in step 1.
   Repeat the connection and equality check after the timeout case.
   Require both comparisons to return 1 within five seconds of the
   prior statement ending. On failure, close A and check the new
   session's optimizer against the captured original before proceeding.
5. **Q15 ownership, contention, and stale-object handling.** Follow the
   [Q15 safety fixture](concurrent_q15_design.md#a4-isolated-q15-safety-fixture).
6. **Final cleanup.** Close both loader sessions. An observer confirms
   neither connection ID survives, the Q15 lock is free and the
   disposable schema has no tables, views, triggers, routines or
   events. A surviving object, session or lock leaves the suite
   unresolved. Preserve evidence and use only the separately approved
   exact-name cleanup. The formal workload is outside this runbook.

### A4.1 observed response mismatch

The approved scalar IF/SLEEP timeout probe returned 0 at 0.211
seconds with the 200 ms session timer. KILL QUERY against the
verified active 15-second scalar probe also returned 0 immediately.
Independent inspection saw both sessions idle afterward. These
observations establish interruption of the probes but leave the
required error 3024 and error 1317 paths unverified. The suite is
held at those checks.

### Corrected timeout and cancellation probes

Use these statements in place of the scalar timeout and cancellation
probes above. Keep the disposable schema, exact connection identity
checks, optimizer and timeout restoration, and the original
error-code criteria. The connection-interruption test retains
its original probe.

```sql
-- Worker timeout probe, with SESSION max_execution_time = 200.
SELECT SCHEMA_NAME AS m5_timeout_probe
FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME='tpch_m5_live_safety' AND SLEEP(2)=0;

-- Worker cancellation probe, with SESSION max_execution_time = 0.
SELECT SCHEMA_NAME AS m5_cancel_probe
FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME='tpch_m5_live_safety' AND SLEEP(15)=0;
```

The user confirmed Workbench observed 3024 and 1317 respectively,
both operations ended, both workers remained usable, and the
original settings were restored. Direct execution through the
benchmark adapter classified the server errors as TIMEOUT and
INTERRUPTED. The independent observer verified both operations
ended, both workers remained usable, and the active statement
registry emptied. The adapter connections closed. Final target
cleanup still requires all other sessions using the safety
schema to close or switch away.

Final reinspection after Workbench exited confirmed sessions
306–309 had closed, no active safety operations remained, the
object inventory was empty, and the safety advisory locks were
free. A4.1 passed before the late rehearsal was launched.
