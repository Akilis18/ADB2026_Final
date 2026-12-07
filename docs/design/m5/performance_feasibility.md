# D0 bounded performance feasibility

The operator accepted Gate 5C and authorized the matched latency
feasibility block at accepted M5-C commit
`d910894b7032c930c4f8123d3d930707d69f0fc0`. D0 covers only
Q6, Q15, Q17 and Q20. Each is attempted once, under the default
optimizer, on S0, S1 and S2 at each of SF 0.01 and SF 1.
There is one active SELECT at a time and no explicit warm-up
or formal measured repetition. The natural buffer state carries
over under the existing protocol. The fixed seed shuffles the
four query identities, alternates scale order by query, and
rotates the three schema positions across scale/query blocks.

```powershell
& .venv/Scripts/python.exe scripts/tpch_latency_feasibility.py --approved-d0
```

The independent five-second resource watchdog uses the
existing verified cancellation mechanism. The latency start
floors remain 45 GiB free disk and 8 GiB available physical
memory. Runtime floors are 30 GiB free disk and 4 GiB available
RAM. The common server-side SELECT timeout is 900 seconds.
The nominal full-bound SELECT budget is 6 hours across the
24 attempts, excluding setup, validation and cleanup. Passes
require complete typed result consumption and validation
against the bound scale-specific oracle. The observer checks
the operation ended and the worker disconnected. Q15 timings
include lock wait, view creation, SELECT/fetch, cleanup, and
overall lifecycle. Errors and timeouts retain status and
elapsed operation time without a completed fetch latency.
The output is isolated under ignored `build/m5/d0-*/`.

## Formal latency planning

The primary design remains 132 warm-ups and 396 measured
attempts, 528 total. Use one active client with balanced
seeded order, all 22 queries, common default optimizer and
the same common timeout across all matched groups. Use only
successful fetch latencies for completed-latency summaries.
Report timeout, cleanup, SQL error, and incorrect-result
counts and completion rates for each query and group.
If a resource or time budget forces a pause, preserve the
completed block and require M5-D1 review before resumption.

The 130 successful retained M4 diagnostic observations
sum to about 20.18 minutes across the two scales. Historically
expensive SF 1 cases include Q13, Q9, Q8 and Q3, in addition
to the S0 Q17/Q20 default timeouts. Applying that successful
diagnostic sum to four passes gives an illustrative 1.35 hours
of completed-query time. Adding two 900-second timeouts in
each pass yields an illustrative 3.35 hours. Budgeting two
additional timeout-length slots per pass yields 5.35 hours
before setup, result checks and cleanup. The all-at-timeout
SELECT-only ceiling is 132 hours. These scenarios combine
historical diagnostic observations and explicit assumptions.
They are neither formal timings nor wall-time predictions.

## Throughput design comparison and separate proposal

| Design | Warm-up | Measurement | Repetitions | Matched windows | Nominal hours |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 5 min | 30 min | 3 | 36 | 21 |
| Shorter proposal | 2 min | 15 min | 3 | 36 | 10.2 |

Both cover all 22 identities, all six schema-scale groups and
one and four workers. A 900-second SELECT can occupy an entire
shorter measurement window, compared with half the original
window. In closed-loop one-client operation, a long request
can suppress admission of later queries. Do not adopt the
shorter design before measuring matched coverage independently.

For separately approved throughput feasibility, first run
one 5-minute warm-up and one 30-minute measured window for
each group at exactly one client, for six windows and 210
nominal minutes before setup and bounded drain. Use schedule
seed 1729 and the same first-repetition Q1–Q22 permutation in
every group. Each worker has its own connection. Cycle the
permutation without removing expensive identities, and log
the permutation separately from admitted and completed mix.
Use only correct attempts admitted and completed in the half-open
measurement window for the primary numerator. Log warm-up,
in-flight work at both boundaries, late completions, timeouts,
errors, and per-worker counts separately. Do not carry an
in-flight operation into a new target. Bound drain by the
900-second statement policy, then verify server completion
and reconcile the exact owned operation and Q15 object.

Predeclare adequate coverage as all 22 identities admitted
in every measured group, at least 20 different correct identities
completed within every window, and each remaining identity
accounted for by timeout, error or late drain. Require correct
successful results, no unexpected conditions or cleanup failures,
free Q15 locks, and no remaining operations. Record coverage
failures as such. A second matched one-worker block at 2 + 15
minutes is an optional comparison after review. Escalate to
four workers only after the one-worker checks pass and separate
authorization is granted. Keep the 60 GiB throughput start
floor, 30 GiB runtime reserve, 8/4 GiB memory floors and
five-second monitoring. No throughput run is part of D0.

## Observed D0 results

The live block ran on 2026-12-07 from 08:29:57.648 to 09:00:58.293
Taipei time, with final independent audit afterward. Full
runner wall time was 1,871.495 seconds, including preflight and
cleanup. The 22 successful fetches totaled 59.923 seconds.
Both timeouts returned server error 3024. Every operation ended,
every worker disconnected, and all six Q15 lifecycles and final
independent inventory and lock checks passed. Result-oracle
checks passed for every completed attempt. The timeout cases
have no result hash or completed fetch latency.

| Order | SF | Design | Query | Outcome | SELECT/fetch s | Operation s |
| ---: | --- | --- | --- | --- | ---: | ---: |
| 1 | 0.01 | S1 | Q17 | PASS | 0.012 | 0.012 |
| 2 | 0.01 | S2 | Q17 | PASS | 0.011 | 0.011 |
| 3 | 0.01 | S0 | Q17 | PASS | 2.387 | 2.387 |
| 4 | 1 | S2 | Q17 | PASS | 1.029 | 1.029 |
| 5 | 1 | S0 | Q17 | TIMEOUT 3024 | — | 900.003 |
| 6 | 1 | S1 | Q17 | PASS | 1.065 | 1.065 |
| 7 | 1 | S2 | Q20 | PASS | 7.961 | 7.961 |
| 8 | 1 | S0 | Q20 | TIMEOUT 3024 | — | 900.001 |
| 9 | 1 | S1 | Q20 | PASS | 8.204 | 8.204 |
| 10 | 0.01 | S0 | Q20 | PASS | 5.881 | 5.881 |
| 11 | 0.01 | S1 | Q20 | PASS | 0.095 | 0.095 |
| 12 | 0.01 | S2 | Q20 | PASS | 0.060 | 0.060 |
| 13 | 0.01 | S0 | Q06 | PASS | 0.062 | 0.062 |
| 14 | 0.01 | S1 | Q06 | PASS | 0.047 | 0.047 |
| 15 | 0.01 | S2 | Q06 | PASS | 0.023 | 0.023 |
| 16 | 1 | S1 | Q06 | PASS | 2.314 | 2.314 |
| 17 | 1 | S2 | Q06 | PASS | 1.746 | 1.746 |
| 18 | 1 | S0 | Q06 | PASS | 6.914 | 6.914 |
| 19 | 1 | S1 | Q15 | PASS | 4.965 | 4.979 |
| 20 | 1 | S2 | Q15 | PASS | 3.732 | 3.742 |
| 21 | 1 | S0 | Q15 | PASS | 13.233 | 13.248 |
| 22 | 0.01 | S2 | Q15 | PASS | 0.036 | 0.047 |
| 23 | 0.01 | S0 | Q15 | PASS | 0.108 | 0.119 |
| 24 | 0.01 | S1 | Q15 | PASS | 0.040 | 0.051 |

Operation time includes the Q15 lifecycle where applicable,
with connection setup and validation outside this timing.
The separately measured result-check and digest interval
totaled 4.078 ms across successful attempts and peaked at
1.453 ms. This sample contains only the four bounded identities.

| Q15 SF / design | Lock wait ms | View create ms | SELECT/fetch ms | View cleanup ms | Total operation ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 / S1 | 0.653 | 6.856 | 4,965.065 | 5.095 | 4,979.074 |
| 1 / S2 | 0.265 | 4.083 | 3,731.743 | 5.245 | 3,742.159 |
| 1 / S0 | 0.431 | 4.670 | 13,233.361 | 8.707 | 13,248.255 |
| 0.01 / S2 | 0.434 | 5.075 | 35.610 | 4.806 | 46.785 |
| 0.01 / S0 | 0.390 | 5.413 | 107.604 | 4.774 | 119.005 |
| 0.01 / S1 | 0.305 | 4.644 | 40.499 | 4.398 | 50.599 |

The start sample had 178,348,822,528 free bytes and 28,519,272,448
available RAM bytes. The 371 independent watchdog samples
had minima of 178,316,165,120 free bytes and 28,144,443,392
available memory bytes. Final samples were 178,338,988,032
and 29,355,188,224 bytes, respectively. No resource stop or
cancellation was needed in D0. Actual server timeout and
post-timeout release passed for Q17 and Q20. Owned query
cancellation remains covered by the accepted A4 evidence.

Retain the common 900-second timeout and four matched passes
for the formal design, subject to separate authorization.
The repeated S0 tail behavior implies two timeout-length slots
per pass if it persists. Schedule a 4–6 hour initial operator
window with checkpoint review at matched block boundaries and
retain the stress scenario and absolute ceiling above.
Preserve the same limit across all scales and schemas if the
protocol is revised. D0 establishes bounded operational
feasibility and a known timeout exposure, with no exact
formal runtime or general latency ordering.

At SF 1 S0, the two observed timeout-duration operations alone
consume about 30 minutes if both fall in the same closed-loop
window. Even the original window can miss the coverage
target. Test one-worker coverage under the original window
first. A failed threshold must trigger design review rather
than selective omission or adoption of the shorter design.

| Raw artifact under `build/m5/d0-20261207T002949258532Z/` | SHA-256 |
| --- | --- |
| `run.json` | `ed30de5819494b3f8ff66cc98f96ae072fa10cb2586ebeae1c81f47cf0730aef` |
| `attempts.jsonl` | `4943f52a47708da88775aa669fbc51a5ede41914c9e162a81dcbbe2393555487` |
| `summary.json` | `3de7150238d47743e1de3d910062a4225cc5a1751f0afb4b9c33d568f1b1390d` |

The execution-time launcher SHA-256 was
`f3b9aadc9340164f4a4eed64a763c1ec8725c9ff231cb2e8fd8af2c8939d538a`.
The committed launcher differs by closing the D0 execution gate
after the authorized launch.
