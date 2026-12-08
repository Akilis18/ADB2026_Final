# Proposed equal-work analytical throughput protocol

The operator approved and completed the one-client arm. Both gates are
closed. The four-client arm and two-worker Q15 overlap check are deferred.
See the [accepted one-client results](equal_work_one_client_results.md).

Gate 5D2a is accepted at `5ea9293edc05784cfaaa1e9adf6661ce09acb015`.
All six feasibility windows remain historical observations.
SF 1 S0 admitted eight query identities and completed six
correctly in measurement. Q20 timed out inside measurement
and Q17 timed out during drain. The 21-hour and 10.2-hour
fixed-duration proposals were not selected.

This proposal estimates correct analytical operations per
elapsed workload time for a complete predefined offered mix.
Timeouts consume actual time and remain unsuccessful offered
operations. The reference method samples a fixed-duration
closed-loop workload, so this is a methodological adaptation.
Rates are project-specific and do not represent official TPC-H
throughput or QphH.

## Proposed cycles, warm-up, and budget

The planning review summed the accepted measured observations
for all 22 identities, per repetition. Completed operation
times and recorded timeout operation times were summed
separately. Neither warm-ups nor D0 observations entered the
ranges. Values below are the minimum and maximum of three sums.

| Group | Successful operation sum, s | Timeout operation sum, s | Recommended cycles per worker |
| --- | ---: | ---: | ---: |
| SF 0.01 S0 | 9.561–9.999 | 0 | 20 |
| SF 0.01 S1 | 0.404–0.428 | 0 | 20 |
| SF 0.01 S2 | 0.422–0.438 | 0 | 20 |
| SF 1 S0 | 498.526–517.869 | 1,800.010–1,800.024 | 1 |
| SF 1 S1 | 203.664–207.679 | 0 | 1 |
| SF 1 S2 | 398.413–400.989 | 0 | 1 |

The pilot's fastest complete cycles would last under half a
second on the serial evidence. Twenty cycles put those groups
near eight seconds of useful work before accounting overhead,
using the same cycle count for every pilot schema and
repetition. This limits the prominence of one-time setup
effects. Per-operation journal, validation and Q15 overhead
remain part of the measured workload. At SF 1, a single cycle
already provides minutes of work. The SF 1 S0 Q17/Q20 timeout
exposure alone is approximately 30 minutes per cycle.
Variation is uneven: Q3, Q8, Q9 and Q13 can dominate the
successful portion, whereas many pilot operations are
millisecond-scale. Keep cycle counts fixed within scale.
Cross-scale throughput comparisons describe different run
lengths and repetition of work, alongside the different
scale-specific parameters. They are not equal total-work
comparisons across scales.

| Scale | Runs per client condition | Operations per 1-client run | Operations per 4-client run | Total offered, 1 client | Total offered, 4 clients |
| --- | ---: | ---: | ---: | ---: | ---: |
| SF 0.01 | 9 | 440 | 1,760 | 3,960 | 15,840 |
| SF 1 | 9 | 22 | 88 | 198 | 792 |
| Total | 18 | — | — | 4,158 | 16,632 |

Across both client conditions this is 36 runs and 20,790
offered operations. The initial one-cycle-at-both-scales
proposal would have 396 and 1,584 operations respectively
(1,980 total). Additional pilot cycles and the warm-up choice
are proposals for review. Both gates remain closed.

The one-client serial diagnostic budget is about 156.2 minutes
of operation time across the proposed runs, including 90
minutes of observed timeout-duration exposure at SF 1 S0.
Allow roughly three operator hours initially, with review
at completed-run boundaries. Durability, validation, session
establishment and recovery add time. Serial D1 cannot predict
four-client throughput. If all four workers retained the
serial pace, a scenario would be about 2.6 hours of operation
time. Fully serialized equivalent work would be about 10.4
hours. These are planning scenarios, not lower or upper
bounds. Contention, cache state, timeouts and different
execution plans or queuing can change both.

Recommend naturally warmed execution **without a dedicated
warm-up**, subject to approval. This adds zero prescribed
warm-up operations and preserves prior workload activity.
Fixed-time warm-up permits unequal exposure and requires a
full drain before release. Complete-cycle warm-up equalizes
offered work but duplicates substantial SF 1 S0 timeout
exposure, about 90 additional serial minutes for its three
runs alone. A short common query subset changes the working
set and leaves other queries without matched preparation.
The no-additional-work proposal keeps the starting cache
state observable through prior activity and segment metadata.
It does not guarantee equal buffer contents. No warm-up
operation may overlap the measured barrier.

## Immutable schedule and measurement

For each client condition, execute SF 0.01 before SF 1.
Within each scale use repetitions 1–3 and schema rotations
S1/S0/S2, S0/S2/S1, S2/S1/S0. Query identities use the accepted
seeded shuffle with base seed 1729 and one increment per
repetition. Repetition 1 starts Q8, Q16, Q1, Q12, Q10, Q11,
Q7, Q18, Q4, Q13, Q19, Q9, Q5, Q20, Q3, Q22, Q6, Q15, Q17,
Q14, Q2, Q21. Each worker repeats its complete permutation
exactly. One client has offset zero. Four offsets are
0, 5, 11, 16. Query orders and offered mixes are matched
across schemas. The complete proposed one-client schedule
digest is
`93f1441d1fe1c7f34651de7c95fe2424806bfd70d4e2577921f95b32c2481b26`.
The proposed four-client schedule digest is
`7ab1392a4dfe215a508f7adae3ca85da7b6d2b21dd76c2e83038f654b97db016`.
The ordered schedule digest uses compact sorted-key JSON.
Separate authorization manifests additionally bind the exact
implementation, source and parameter hashes, SQL, oracle and
canonical digests, settings, resource observations and policy.
The run binds one manifest to its own journal and exact path.

Each worker establishes one approved persistent connection,
checks the common default settings, and records readiness
before the common monotonic release barrier. The release
timestamp starts workload time, including release journaling.
Makespan ends at the latest worker completion after its last
terminal commit, including timeout time, validation, Q15
lifecycle, and inter-operation and journal overhead.
Independent worker disappearance, lock release and final
six-target reconciliation remain outside makespan and inside
total operational duration. Results retain per-operation
SELECT/fetch and operation time, separate comparison time,
Q15 timings, error codes, worker identity and cleanup.
A confirmed timeout has no successful latency. Report
successful and offered-work rates using makespan, plus
completion/timeout rates using offered counts, worker counts
and participation, and the median and range across repetitions.
Concurrency gain is the four-client median successful QPS
divided by the one-client median. Efficiency divides that
ratio by four. Also report completion deltas, makespan
ratios and matched per-query completed latency ratios.
Four clients offer four times as many operations, so the
rate ratio is distinct from fixed-total-work parallel speedup.

## Safety, recovery and authorization

Retain the 60 GiB start disk floor, 30 GiB runtime reserve,
8/4 GiB start/runtime RAM floors, five-second watchdog,
900-second SELECT limit and accepted connector settings.
Timeouts require independent server-operation reconciliation.
The Q15 INVOKER and 30-second metadata/advisory lock behavior
is unchanged. The observer now verifies the exact owner
and post-DROP absence while that worker still holds the
schema Q15 lock. This avoids treating a subsequent worker's
legitimate view as residue. Final worker disappearance is
independent, sampled every 250 ms with a 10-second bound.
Final independent preflight checks object absence and all
locks. SF 1 S0 Q15 medians around 13 seconds make the current
30-second lock wait a material contention risk with four
clients. An unresolved lock wait stops the affected run.
Review a separately authorized bounded overlap check before
four-client formal work: two approved SF 0.01 Q15 workers
with forced overlapping acquisition, one bound Q15 per
worker, independent ownership/absence and final closure
checks. No such live check was performed during preparation.

Use SQLite immutable dispatch, observation, terminal,
run and segment facts. Pause between clean completed runs
only. Resume validates the same clean implementation,
manifest, journal path and prior durable prefix hash. It
skips completed runs. An interruption or unsafe cleanup
preserves unresolved and unattempted identities and blocks
automatic resume. Durability is an application-level
contract, subject to the filesystem and SQLite. It gives no
exactly-once execution or physical power-loss guarantee.

Read-only preparation with both execution gates closed:

```powershell
& .venv/Scripts/python.exe scripts/tpch_equal_work.py prepare --clients 1
& .venv/Scripts/python.exe scripts/tpch_equal_work.py prepare --clients 4
```

After separate approval, prepare the matching manifest from
the reviewed clean execution commit with only its intended
gate open. Use the exact printed path and file SHA-256.
The commands below illustrate the one-client condition.
Four-client execution additionally needs its independently
opened gate, its own manifest, `--clients 4` and explicit
`--approved-four-client`.

```powershell
& .venv/Scripts/python.exe scripts/tpch_equal_work.py start --clients 1 --approved-equal-work --implementation-commit $approvedCommit --manifest $approvedManifest --manifest-sha256 $approvedDigest --run-dir build/m5/equal-work-one
& .venv/Scripts/python.exe scripts/tpch_equal_work.py pause --run-dir build/m5/equal-work-one
& .venv/Scripts/python.exe scripts/tpch_equal_work.py resume --clients 1 --approved-equal-work --implementation-commit $approvedCommit --manifest $approvedManifest --manifest-sha256 $approvedDigest --run-dir build/m5/equal-work-one
```

Accept an execution only with complete offered-work coverage,
all terminal facts reconciled, exact oracle correctness for
successes, complete accounting for confirmed timeouts,
independent worker and Q15 cleanup, and resource safeguards
respected. No formal measurement or concurrency escalation
ran under D2b-P.
