# D1 formal matched query latency results

The fresh formal latency run completed all **528 scheduled
attempts** in a single segment. All six experimental database
inventories remained intact. The dedicated D1 gate was closed
after completion. Throughput, optimizer sensitivity, and SF 10
execution were outside this evaluation.

## Execution identity and evidence

The authorized opening commit `ad391969a543cc0461a9b00d850d16973e41f436`
contained the dedicated gate, gate-state-independent regression
fixture, and schedule clarification. Its three-file diff is
preserved with the [aborted-run archive](formal_latency_recovery.md#d1b-worker-teardown-incident-and-correction).
The fresh run used its corrective child
`22ad8852f6928b12ef29fb399fdec5f655ad5d76`
and the exact documented command.

```powershell
$d1ApprovedCommit = '22ad8852f6928b12ef29fb399fdec5f655ad5d76'
& .venv/Scripts/python.exe scripts/tpch_formal_latency.py start --approved-d1 --implementation-commit $d1ApprovedCommit --run-dir build/m5/formal-d1-fresh
```

One active client used common default optimizer settings,
a 900-second server SELECT timeout, all 22 identities, and
the accepted scale-specific parameters. Seed 271828,
132 checkpoints including 44 mixed blocks, 176 phase
triplets and the immutable ordered schedule were preserved.
The original full preflight artifact SHA-256 was
`801012f589f183097904c2d4c416932a08412e01c6cbaa577df99b98a83d15b1`.
The augmented schedule SHA-256 was
`ea4b037d3d73407fd650a9c1d2c712995c82cbab138b43706c36cf594762c219`.

The run ID was `714358a3f29d49a793efbde7da5179bb` and journal
ID was `9aceff37119e4e4fae0a3d64a3a14699`. Manifest SHA-256 was
`1b37bbff30c8e454d8ba04ae28884c6c670dc801901a645d7a3237dcf4a3e1ea`.
The single segment began at 11:03:14.523 and reached its
complete checkpoint at 14:18:52.156 Taipei time on 2026-12-07,
an elapsed 3 h 15 min 38 s. The preceding 12-operation
engineering check is bound in the manifest. No engineered
cache flushing, server restart, pause, or resume occurred.
The aborted first run and engineering verification remain
separate from all formal warm-ups and measured outcomes.

| Artifact under `build/m5/formal-d1-fresh/` | SHA-256 |
| --- | --- |
| `journal.sqlite3` | `17d6647be7ae65d21314e2ab9a01cefdd58ec62ed855fc085b59d2de86d5836e` |
| `8bfa4431ad2e431dbd70973047ae6ff6-resources.jsonl` | `5ebc70518cfa17a4a20c0455416a1d671152f120a06a16cfbba94dcc8f520d51` |
| `formal-results.json` | `69a5991fd1842b93c9bcb2530d6ee587eb7dd5122cc3a60198ab89dd025b4018` |
| `plot-ready.json` | `70c93f4d965adc17952a995313509f6ede3bab9fa0f7ea016a49cb62c8af6476` |
| `corrective-execution.diff` | `263a68fd5da2a0db8ac575eedc98277a610d6c11a5ce2b79d0a3a04265579211` |

The preflight `build/m5/d1a-readiness-20261207T030305538657Z.json`
has SHA-256 `72386ed88b74472f3f77c6974a32ce25c185a0c7d87d62e4429e63efdf8d4601`.
The post-run read-only audit is
`build/m5/d1a-readiness-20261207T061953964681Z.json`.
The tracked exporter, `scripts/tpch_latency_results.py`,
reproduced both derived artifacts byte-for-byte from copies
of the journal and resource log. It rejects an unresolved
run and never executes MySQL queries.

## Outcome accounting and resources

| Phase | Scheduled and terminal | Oracle-validated PASS | MySQL 3024 |
| --- | ---: | ---: | ---: |
| Warm-up | 132 | 130 | 2 |
| Measured | 396 | 390 | 6 |
| Total | 528 | 520 | 8 |

All timeouts occurred in SF 1 S0 Q17 and Q20, once per
query in warm-up and three times each during measurement.
Timeout durations were 900.002–900.016 s for the operation.
The successful fetch field is absent for each. No incorrect
results, other SQL errors, interruptions, unresolved dispatches,
or unattempted entries remained. All 24 Q15 lifecycles passed,
and independent six-target checks confirmed no residual objects
and free advisory locks. The bounded teardown check required
one poll for 426 attempts and two for 102, with maximum
elapsed polling of 0.254 s. Polling is outside latency and
operation timing. Result checking and hashing took 2.843 s
in total, also outside fetch timing.

The independent watchdog recorded 2,341 samples. Initial,
minimum sampled, and final free disk were 166.15, 165.46,
and 165.51 GiB. Available RAM at those corresponding
checkpoints was 28.95 GiB initially, 27.01 GiB at its independently
sampled minimum, and 27.41 GiB finally. Retain raw bytes in
the journal and resource file. No resource floor was crossed.

## RQ4 and RQ6 findings

Measured summaries use only correct completed fetches from
the three measured attempts in each cell. Warm-ups and D0
remain separate. Both relative latency and speedup of S2
over the alternative are `median_design / median_S2`.
Values above one mean the alternative took longer. Cross-scale
ratios are `median_SF1 / median_SF0.01` for the same schema
and query. A missing successful median leaves all dependent
ratios unavailable. Ranking includes only groups with successful
medians and keeps each group's completion count visible.

| Scale | Design | Successful measured | Fastest query medians | Median design/S2 ratio | Median matched SF 1 / SF 0.01 |
| --- | --- | ---: | ---: | ---: | ---: |
| 0.01 | S0 | 66/66 | 1/22 | 1.688 | — |
| 0.01 | S1 | 66/66 | 6/22 | 1.155 | — |
| 0.01 | S2 | 66/66 | 15/22 | 1.000 | — |
| 1 | S0 | 60/66 | 5/20 available | 1.030 across 20 | 205.36 across 20 |
| 1 | S1 | 66/66 | 8/22 | 1.009 | 423.89 across 22 |
| 1 | S2 | 66/66 | 9/22 | 1.000 | 753.63 across 22 |

The ratios are descriptive medians across query identities.
They are not pooled query latency or a scaling bound. SF 1
S0 excludes two censored cells from successful-only summaries.
The other cross-scale comparisons also reflect the two accepted
parameter sets.

Fewer logical joins alone did not consistently correspond
to faster execution. In Q3, S0 and S1 remove a relational
join compared with S2. Both were slower than S2 at SF 0.01
and faster at SF 1. Q9 and Q13 at SF 1 favored S1, while Q15
favored S2 at both scales despite S1's greater allocation and
header redundancy. Q22 favored S0/S2 by a wide margin over S1,
whose rewrite uses deduplication and a set operation. These
comparisons are consistent with query-specific tradeoffs
in access paths, JSON expansion, and header reconstruction.
They do not identify a causal contribution for any feature
or establish a universal winner. S0's repeated timeouts are
part of the result, and plan costs are optimizer estimates.

| Q15 scale / design | Median lock ms | Median create ms | Median fetch ms | Median remove ms | Median overall ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.01 / S0 | 0.449 | 3.833 | 108.564 | 4.236 | 117.959 |
| 0.01 / S1 | 0.397 | 4.001 | 29.346 | 4.319 | 41.747 |
| 0.01 / S2 | 0.478 | 3.765 | 26.276 | 4.444 | 35.907 |
| 1 / S0 | 0.356 | 4.042 | 13,402.724 | 7.233 | 13,417.530 |
| 1 / S1 | 0.352 | 3.687 | 4,964.502 | 6.725 | 4,974.307 |
| 1 / S2 | 0.383 | 4.178 | 3,956.463 | 7.026 | 3,966.541 |

Lifecycle timings are separate medians, so the median total
need not equal the sum of component medians. All groups had
three correct Q15 measured results. For both heatmaps use
log-scaled positive completed medians, mark the two timeout-only
cells explicitly, and label successful counts. Draw matched
ratios around reference line one and preserve unavailable
points. Use phase-separated completion counts and measured Q15
component observations from the plot-ready artifact.

## Later throughput feasibility

Retain the proposed six matched one-client windows of five
minutes warm-up plus 30 minutes measured as a diagnostic.
The coverage thresholds of all 22 identities admitted and
at least 20 completing within the window are unlikely in
SF 1 S0 if both Q17 and Q20 are admitted during measurement.
They alone used approximately 30 minutes in each measured
repetition, before the other 20 identities. Treat a coverage
shortfall as a recorded feasibility result and seek review
of any changed window, common timeout, or workload policy.
Retain the original 21-hour and proposed 10.2-hour formal
designs for that review. No throughput window was executed.
