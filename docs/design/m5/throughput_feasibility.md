# D2a one-client throughput feasibility

Gate 5D1 is accepted at
`8e7d52536481c042439522ad0105fb87ee124541`. D2a authorizes
six fixed feasibility windows only. Formal throughput,
additional clients, optimizer sensitivity and SF 10 remain
outside this gate.

The shared prototype had the intended closed-loop scheduler,
but only appended outcomes after execution and left timeout
reconciliation and final worker closure implicit. The D2a
coordinator reuses the query adapter, exact bound oracles,
Q15 view lifecycle, resource watchdog, D1 SQLite journal,
and D0/D1 observer checks while maintaining a persistent
worker for each window. The independent observer verifies
server termination on failures and applicable Q15 cleanup.
At window closure it checks exact worker disappearance at
250 ms intervals, for up to 10 seconds.

| Window | Scale | Design | Exact schema |
| --- | --- | --- | --- |
| w01 | 0.01 | S0 | tpch_s0_sf001 |
| w02 | 0.01 | S1 | tpch_s1_sf001 |
| w03 | 0.01 | S2 | tpch_original_sf001 |
| w04 | 1 | S0 | tpch_s0_sf1 |
| w05 | 1 | S1 | tpch_s1_sf1 |
| w06 | 1 | S2 | tpch_original_sf1 |

Each window has one persistent worker, offset zero, one
repetition, five minutes of warm-up, 30 minutes measured,
and the common 900-second SELECT timeout. All windows repeat
the same QGEN-bound query identity permutation in closed loop.
The approved seed is 1729. The permutation is
Q8, Q16, Q1, Q12, Q10, Q11, Q7, Q18, Q4, Q13, Q19, Q9,
Q5, Q20, Q3, Q22, Q6, Q15, Q17, Q14, Q2, Q21.
The canonical ordered window digest is
`d5147e89ca86c3f0ea0fb5a56aac7b94153b92c586860138c39d2692cab959f2`.
The nominal duration is 210 minutes plus setup, drain and
cleanup. The operator sequence stays fixed.

```powershell
& .venv/Scripts/python.exe scripts/tpch_throughput_feasibility.py prepare
$d2aExecutionCommit = git rev-parse HEAD
& .venv/Scripts/python.exe scripts/tpch_throughput_feasibility.py start --approved-d2a --implementation-commit $d2aExecutionCommit --run-dir build/m5/d2a-feasibility
```

Run `pause --run-dir build/m5/d2a-feasibility` in a separate
shell to stop after the current complete window. Resume with
the same arguments as start, replacing `start` with `resume`.
The same clean execution commit, journal path, immutable
window sequence, source and workload bindings, server startup
and settings are required. An unfinished window or incident
requires review. The journal does not replace a window or
repeat a completed one.

SQLite commits dispatch, adapter observation, and reconciled
terminal facts in an append-only journal with synchronous FULL.
The primary numerator contains only correct outcomes admitted
and completed inside the half-open measured interval with
cleanup passed. Completion includes correctness and lifecycle
handling. Dispatch durability, result validation, observer
work and terminal durability can affect how many requests
are admitted. They are distinct from SELECT/fetch timings.
Warm-up continues naturally into measurement, and a deadline
admits no new operation. Outstanding work can drain under the
common statement timeout, and late success stays outside the
numerator. An idle connection is retained during a window.
An unresolved result, active operation or cleanup stops
admissions. Prior D1 activity and the observable startup,
settings and resource state are preserved.

Apply the 60 GiB throughput start floor, 30 GiB protected
runtime reserve, 8 GiB available RAM to start, 4 GiB at
runtime, and five-second watchdog sampling. The run is
limited to one active analytical worker and one schema per
window. All 134 offline tests passed, including the accepted
130 tests and new targeted gate, durability, boundary and
worker-lifecycle checks. The D1 and all unrelated gates
remain closed.

## Completed feasibility results

The run used approved preparation commit
`ac5fdc7dc98a77cbfb4c64644a572c9f6a4a2326`, directly on
accepted D1. The exact command above used that value for
`$d2aExecutionCommit`. Run ID was
`dd159c8cd117424e82332fd68f49dda4` and the single segment
was `a01fd48635a840758d8c739af8d3bc13`. The refreshed audit
`build/m5/d2a-readiness-ae0f6d9b.json` has SHA-256
`53399354e922176f8ec88c0fa50874378bcaed24ef97bacab87c499876bf8d26`.
It confirmed six exact inventories, common MySQL/session
settings, required Q15 grants, source/query bindings, all
132 oracles and default plans, and free locks. The server
had been up for 1,431,762 seconds and the initial snapshot
had 181,659,136,000 free bytes and 28,623,486,976 available
RAM bytes. Prior D1 and normal host/cache activity were
retained. No cache reset, pause or resume occurred.

The segment ran on 2026-12-07 from 16:00:18.944 to
19:35:14.879 Taipei time, including setup and drain.
Every measured interval was 1,800 seconds. The complete
journal accounts for 114,516 admissions, comprising 15,434
warm-ups and 99,082 measured admissions. There were 114,514
oracle-validated terminal passes and two reconciled timeouts.
No result mismatch, other SQL error, or unresolved operation
occurred. Correct measured completions inside the windows
totaled 99,075. Each window had one warm-up admission still
running at the measurement start. Those operations remain
warm-ups even though they completed during measurement.

| Window | Warm-up PASS / admitted | Measured admissions | Terminal inside | Correct inside | Correct QPS | Distinct admitted / correct | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| SF 0.01 S0 | 682/682 | 4,194 | 4,193 | 4,193 | 2.329444 | 22/22 | PASS |
| SF 0.01 S1 | 8,452/8,452 | 38,008 | 38,007 | 38,007 | 21.115000 | 22/22 | PASS |
| SF 0.01 S2 | 6,243/6,243 | 56,570 | 56,569 | 56,569 | 31.427222 | 22/22 | PASS |
| SF 1 S0 | 11/11 | 8 | 7 | 6 | 0.003333 | 8/6 | FAIL |
| SF 1 S1 | 34/34 | 194 | 193 | 193 | 0.107222 | 22/22 | PASS |
| SF 1 S2 | 12/12 | 108 | 107 | 107 | 0.059444 | 22/22 | PASS |

The primary rate divides correct cleaned-up completions
admitted and completed inside the measured half-open window
by 1,800 elapsed seconds. Completion rates divide terminal
inside, or correct inside when explicitly labeled, by
measured admissions. The latter rate for SF 1 S0 was 6/8
(75%); its terminal-inside rate was 7/8 (87.5%). In window
order the other correct completion rates were 99.9762%,
99.9974%, 99.9982%, 99.4845%, and 99.0741%. The JSON export
retains per-query admitted, terminal-inside and successful
mixes through its window metrics and raw journal. A feasibility
rate describes the realized mix of that single window. SF 1
S0's rate is especially unsuitable as a representative
all-22 comparison because of its coverage failure.

| Window | Worker | Q15 clean | Deadline-outstanding outcome | Drain s | Disappearance polls |
| --- | ---: | ---: | --- | ---: | ---: |
| w01 | 1143 | 221 | Q20 late PASS | 5.309 | 1 |
| w02 | 1147 | 2,112 | Q15 late PASS | 0.013 | 2 |
| w03 | 1151 | 2,855 | Q1 late PASS | 0.020 | 1 |
| w04 | 1155 | 1 | Q17 late TIMEOUT | 181.051 | 2 |
| w05 | 1159 | 10 | Q18 late PASS | 0.338 | 2 |
| w06 | 1163 | 5 | Q13 late PASS | 95.477 | 2 |

Exactly one measured operation was outstanding at every
deadline. The five late successes were excluded. In SF 1 S0,
Q20 reached MySQL error 3024 inside the measured interval,
and Q17 reached the same error during drain. Both operations
ended and the same worker was independently reconciled.
No operation was cancelled solely for crossing the deadline.
SF 1 S0 admitted Q9, Q5, Q20, Q3, Q22, Q6, Q15, and Q17.
Its six correct in-window identities are those other than
Q20 and Q17. The first 11 identities were admitted during
warm-up, and Q19 crossed into measurement. Warm-up carryover
and the seeded order visibly shaped the realized mix.

All 5,204 Q15 lifecycles were independently clean. Each window
used its one persistent worker throughout. All six workers
were independently observed absent after drain, and the
final audits verified six intact inventories, no unexpected
objects and free advisory locks. The six watchdogs recorded
2,570 samples with minima of 180,340,129,792 free bytes
(167.95 GiB) and 28,163,235,840 available RAM bytes (26.23 GiB).
No resource safeguard was triggered.

| Raw or derived artifact under `build/m5/d2a-feasibility/` | SHA-256 |
| --- | --- |
| `journal.sqlite3` | `080cb19375217a11a71a6ff9d31e87e729ad3c2f8bdfd5a9e623d4b0a94fef08` |
| `feasibility-results.json` | `8850a8d3170bfd518506d22bdc689caabd548318fa03e7843cd4d591308dca69` |
| `plot-ready.json` | `b6bece660c09b5bf2c7def0b501e8e7505e6d72c5b6eab9a8329b47357a89cfb` |
| `w01-resources.jsonl` | `1664f53a8f6c25e8308ba59fade2e870c14e19368bc496db328ae342b81ab83a` |
| `w02-resources.jsonl` | `ae1ab00862f50cfe44b0ed44a91582bd61a1a3695805efeb6c220cddca5812dd` |
| `w03-resources.jsonl` | `eb0db339fa87636d99f3f6ca5da1eca54e5aa64654320e04336057a300624189` |
| `w04-resources.jsonl` | `4e307ce95ecca8e6f435c8cdd4b2f9e92e520d9150f1b47b214c4f21a3b58ef2` |
| `w05-resources.jsonl` | `b41f283264e51b86a5bcb3bffb2c5079f65682b68129e1ad0cdda3f801032323` |
| `w06-resources.jsonl` | `000a3065b0a71ea244b1567805eb69d79e50ee34d6b69334d657517b15220bb0` |

The read-only exporter checks journal integrity, window
and attempt identities, dispatch/observation/terminal equality,
worker identity, exact query order and independently recomputed
metrics. It reproduced both exports byte-for-byte. Raw files
and derived machine-readable files remain Git-ignored.

## Throughput protocol recommendation

Keep the original 21-hour design (5 + 30 minutes) and the
10.2-hour proposal (2 + 15 minutes) in the decision record.
Neither currently supports a representative all-22 comparison
across all six groups. The original window lost coverage in
SF 1 S0 even though five other groups passed. The shorter
window can be consumed by one 900-second request. Placement
of Q17/Q20, operation carryover across warm-up, and the
realized mix can all materially change a fixed-time rate.
Changing window lengths or rotating order without addressing
mix does not establish comparability.

Recommend owner review of a **fixed-work, matched-cycle**
alternative. Begin by costing one complete 22-identity
cycle per group at one client, with a fixed, separately
declared warm-up and order policy. Keep each timeout as a
failed offered operation, preserve the full elapsed duration
from first measured admission through final terminal cleanup,
and report correct completions per elapsed second alongside
attempts, completion fraction, timeout duration and drain.
Every group must offer each identity the same number of times.
If four-client escalation is later approved, compare equal
total work using multiples of four cycles, distributed with
one persistent connection per worker and predeclared seeded
offsets. For four cycles, one worker performs all four and
four workers each perform one. Report participation and drain.
This measures makespan and successful throughput for an equal
offered mix, with variable run time. It differs from fixed-time
steady-state sampling and requires separate methodology review.
Four SF 1 S0 cycles would incur about two hours of serial
timeout time alone if D1's two 900-second outcomes persist.
Review the workload budget and replication before adopting
that design. No alternative, formal window, or concurrency
escalation was executed under D2a.
