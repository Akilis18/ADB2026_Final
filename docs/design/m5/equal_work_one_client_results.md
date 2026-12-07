# Formal one-client equal-work throughput

The operator approved the [equal-work protocol](equal_work_throughput.md)
at `5b45ca15f298b0b5986dce31b1775649eb7d56fd`. Commit
`58558b882321e2e9940002b2caf4942142af6f85` opened only the one-client
gate and recorded the approved settings in the milestone report.
All 142 tests passed before and after opening the gate. The mocked
four-worker resource-stop fixture intermittently surfaced a peer's
barrier abort first. Its final assertion covers either exception and
checks that no operations run or terminal run record is created during
the resource stop. The measured implementation is preserved at the
gate-opening commit.

The original manifest `build/m5/equal-work-c1-a51e80c8.json` has SHA-256
`d19dc7e8576e49139144232cecd6e3bc6341fb7afd035357991d14e8dfe38630`.
The execution-bound `build/m5/equal-work-c1-9d71ac76.json` has SHA-256
`fb1c8ca823161507723274dc22fc64829e6a0a3626524891d3c93d3812cf8ef4`.
Only the implementation identity and refreshed environment snapshot
differ. Both ordered schedules hash to
`93f1441d1fe1c7f34651de7c95fe2424806bfd70d4e2577921f95b32c2481b26`.
The preflight confirmed six qualified targets, their DDL, indexes and
exact Q15 grants, common server and session settings, zero unexpected
objects, free locks, the source bindings, 132 typed oracles, 132 default
plans and relevant historical evidence. The loader observer authenticated
successfully and saw no conflicting active experimental operation.
Free disk was 167.32 GiB and available memory was 25.22 GiB.

```powershell
& .venv/Scripts/python.exe scripts/tpch_equal_work.py prepare --clients 1
& .venv/Scripts/python.exe scripts/tpch_equal_work.py start --clients 1 --approved-equal-work --implementation-commit 58558b882321e2e9940002b2caf4942142af6f85 --manifest build/m5/equal-work-c1-9d71ac76.json --manifest-sha256 fb1c8ca823161507723274dc22fc64829e6a0a3626524891d3c93d3812cf8ef4 --run-dir build/m5/equal-work-one
& .venv/Scripts/python.exe scripts/tpch_equal_work_results.py build/m5/equal-work-one build/m5/equal-work-one
```

The schedule used one persistent worker per run, three matched
repetitions, 20 cycles per worker at SF 0.01, one cycle at SF 1,
natural cache state, default optimizer settings, no dedicated warm-up
and a 900-second SELECT timeout. No pause, reconnect or retry occurred.
The common release-to-terminal boundary includes complete fetch,
validation, Q15 lifecycle, timeout exposure and inter-operation
accounting. Worker teardown and independent reconciliation are measured
in operational time.

## Individual runs, in execution order

Each run admitted its complete offered count and all 22 query identities.
All runs reached a clean boundary. Correct identity coverage was 22
except SF 1 S0, where it was 20, 20 and 19. Other failures, unresolved
operations and unattempted operations were zero in every run.

| SF | Rep | Schema | Offered | Correct | Timeouts | Makespan (s) | Operational (s) | Correct/s | Offered/s | Completion |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.01 | 1 | S1 | 440 | 440 | 0 | 13.684 | 14.107 | 32.15449 | 32.15449 | 100% |
| 0.01 | 1 | S0 | 440 | 440 | 0 | 209.283 | 209.680 | 2.10242 | 2.10242 | 100% |
| 0.01 | 1 | S2 | 440 | 440 | 0 | 13.643 | 14.078 | 32.25088 | 32.25088 | 100% |
| 0.01 | 2 | S0 | 440 | 440 | 0 | 199.590 | 200.005 | 2.20452 | 2.20452 | 100% |
| 0.01 | 2 | S2 | 440 | 440 | 0 | 13.730 | 13.884 | 32.04581 | 32.04581 | 100% |
| 0.01 | 2 | S1 | 440 | 440 | 0 | 15.861 | 16.303 | 27.74043 | 27.74043 | 100% |
| 0.01 | 3 | S2 | 440 | 440 | 0 | 13.753 | 14.158 | 31.99282 | 31.99282 | 100% |
| 0.01 | 3 | S1 | 440 | 440 | 0 | 13.879 | 14.064 | 31.70339 | 31.70339 | 100% |
| 0.01 | 3 | S0 | 440 | 440 | 0 | 221.093 | 221.530 | 1.99011 | 1.99011 | 100% |
| 1 | 1 | S1 | 22 | 22 | 0 | 205.977 | 210.692 | 0.106808 | 0.106808 | 100% |
| 1 | 1 | S0 | 22 | 20 | 2 | 2273.879 | 2275.627 | 0.008796 | 0.009675 | 90.91% |
| 1 | 1 | S2 | 22 | 22 | 0 | 408.830 | 414.002 | 0.053812 | 0.053812 | 100% |
| 1 | 2 | S0 | 22 | 20 | 2 | 2276.982 | 2278.712 | 0.008784 | 0.009662 | 90.91% |
| 1 | 2 | S2 | 22 | 22 | 0 | 398.026 | 403.340 | 0.055273 | 0.055273 | 100% |
| 1 | 2 | S1 | 22 | 22 | 0 | 206.474 | 211.194 | 0.106551 | 0.106551 | 100% |
| 1 | 3 | S2 | 22 | 22 | 0 | 408.143 | 413.585 | 0.053903 | 0.053903 | 100% |
| 1 | 3 | S1 | 22 | 22 | 0 | 204.317 | 208.974 | 0.107676 | 0.107676 | 100% |
| 1 | 3 | S0 | 22 | 19 | 3 | 3072.733 | 3074.413 | 0.006183 | 0.007160 | 86.36% |

All 4,158 offered operations were admitted and reconciled. Exactly
4,151 passed typed result validation and seven returned MySQL error
3024. Q17 and Q20 timed out in all SF 1 S0 repetitions. Q9 passed in
104.628 and 89.253 seconds in the first two repetitions and timed out
in the third. All timeout operation durations were 900.004–900.013
seconds. The observer confirmed worker idleness and the adapter
continued on the original session. Timeouts remain in each makespan.
The 4,151 success latencies are preserved separately.

## Group results and interpretation

| SF | Schema | Median correct/s (range) | Median operational seconds (range) | Timeouts | Median matched rate / S2 |
| --- | --- | --- | --- | ---: | ---: |
| 0.01 | S0 | 2.10242 (1.99011–2.20452) | 209.680 (200.005–221.530) | 0 | 0.0652 |
| 0.01 | S1 | 31.70339 (27.74043–32.15449) | 14.107 (14.064–16.303) | 0 | 0.9910 |
| 0.01 | S2 | 32.04581 (31.99282–32.25088) | 14.078 (13.884–14.158) | 0 | 1.0000 |
| 1 | S0 | 0.008784 (0.006183–0.008796) | 2278.712 (2275.627–3074.413) | 7 | 0.1589 |
| 1 | S1 | 0.106808 (0.106551–0.107676) | 210.692 (208.974–211.194) | 0 | 1.9848 |
| 1 | S2 | 0.053903 (0.053812–0.055273) | 413.585 (403.340–414.002) | 0 | 1.0000 |

The relative summary takes the median of ratios to matched S2 within
scale and repetition. At SF 0.01 the successful rate was close for S1
and S2. At SF 1, S1 had about twice the successful rate of S2. S0
had the lowest rate at both scales. M5-C found S1 had the largest
allocated storage and repeated order-header facts. The throughput
ranking describes the observed storage and throughput trade-off in
this workload without isolating the causal effect of either factor.

D1 found repeated SF 1 S0 Q17 and Q20 timeouts and faster successful
cycle sums for S1 than S2 at SF 1. D2a had the same median-order ranking
by scale, with a much wider S2 lead over S1 at SF 0.01. In D2a, the
SF 1 S0 window covered only eight admitted identities, and its in-window
success rate excluded late drain completions. The equal-work experiment
admits every identity and includes timeouts in elapsed processing time.
These are descriptive results for the two approved scales and the
specific offered workload. Pilot runs used 20 cycles and SF 1 used one.
Median SF 1 rates as fractions of matched pilot rates were 0.00398,
0.00340 and 0.00168 for S0, S1 and S2 respectively. Different cycle
counts, cache carryover and timeout exposure limit cross-scale
interpretation. These results establish neither a steady-state rate nor
an official TPC-H throughput score.

## Cleanup, resources, and reproducibility

The original segment completed in 10,208.430 seconds from first run
start to final teardown. Summed workload makespan was 10,169.878 seconds.
The segment never paused. All 189 Q15 lifecycles passed independent
post-drop absence and lock ownership checks. Lock wait median was
0.263 ms and maximum was 0.877 ms. Cleanup median was 4.537 ms and
maximum was 7.957 ms. Maximum full Q15 operation duration was 15.399
seconds. All 18 worker disappearances passed, and the final read-only
audit independently verified all six inventories, grants, settings,
workload bindings, Q15 view absence and free advisory locks.

The independent monitor recorded 2,021 samples. Sampled minima were
166.26 GiB free disk and 23.55 GiB available memory. No resource floor
was breached. Offline preservation checks, a synthetic exporter test
and read-only journal polling also ran during the measurement session.
Their influence on timing was not isolated.

Ignored artifacts are under `build/m5/equal-work-one/`.

| Artifact | SHA-256 |
| --- | --- |
| `journal.sqlite3` | `e652e67f792ecb3405fbfa0b8714b9fde86b51e20309af96c168570345cb99ea` |
| `summary.json` | `89d1dbe342f52294f0718dc320055a95fa39c10de3f44fc6d8dbcaaa4f85220e` |
| `formal-results.json` | `7f1399fe229333419b91e61a277a5edf60c2450d6dbcf45938d50bd04ae9ae62` |
| `plot-ready.json` | `69322e63f3627cb45d75307914a1aaa44bbd94b8eb12d70810362d504186f5d5` |
| `final-cleanup.json` | `0c3c400d71c0f44ad25d1ac234e56b1d49c182e8cd8efac37f0dc2aa9525eb4c` |

The read-only exporter reconciles the complete journal, verifies
terminal operation ordering, and includes per-query records, per-run
resource hashes, group summaries and matched comparisons. Both exports
reproduced byte for byte in an independent destination. All 142 tests,
dependency consistency, M0 authentication and M1 repeat verification
passed. The 484 retained fingerprints, 126 vendor files, two binaries,
A3/A4 evidence, D1 incident archive and both prior exporters were verified.

## Four-client readiness

The proposed four-client schedule remains 18 runs and 16,632 offered
operations. Its original manifest `build/m5/equal-work-c4-4847ecc6.json`
has SHA-256 `40f8ee4c11d68831d6856b4bf061060af073b96871bec607ab763d5864adadbb`.
Observed one-client duration supplies independent-pace and
serial-equivalent planning scenarios of 2.84 and 11.34 hours. Neither
is a runtime bound. At SF 1 S0, Q15 lifecycles reached 15.399 seconds
with negligible one-client lock wait. Several queued workers could
exceed the 30-second advisory-lock limit. SF 1 timeout exposure and
concurrent JSON work can change duration and resource use. Keep the
four-client gate closed pending owner review and the targeted safety
check below.

### Proposed Q15 overlap check

This check requires separate authorization. Use only the qualified
SF 0.01 S0 target `tpch_s0_sf001`, its accepted Q15 SQL and parameters,
and its typed result oracle. Require the exact loader grants, free
`tpch_s0_sf001:m5:q15` lock, absent Q15 view, common default session
settings and resource floors before starting. Use the ordinary
same-session Q15 adapter on two worker connections and a separate
read-only observer. Run exactly one Q15 per worker.

1. Start worker A. Pause its client in the post-drop observer callback
   while it still holds the advisory lock. Independently confirm the
   lock owner is A and the view is absent.
2. Start worker B with the same adapter and bounded 30-second lock
   wait. Have the observer confirm B has reached the advisory-lock
   wait while A is the owner. Release the callback promptly, with a
   predeclared observation deadline of 5 seconds.
3. Require A to release the lock and B to acquire it before B creates
   its own view. Require both exact oracle comparisons, normal
   INVOKER lifecycle, successful removal, and zero warnings. Record
   connection IDs, acquisition and release timestamps, lock waits,
   per-worker result hashes, and absence checks.
4. Close both workers and independently verify their disappearance
   with 250 ms polling and a 10-second bound. Confirm the lock is free
   and the target inventory exactly matches preflight. On any uncertain
   acquisition, warning, or cleanup failure, preserve the evidence and
   stop under the existing recovery policy.

The deliberate overlap is a safety check. It supplies no formal
throughput observation and no estimate of four-client SF 1 contention.
