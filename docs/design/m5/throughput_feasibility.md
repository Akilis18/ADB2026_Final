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
