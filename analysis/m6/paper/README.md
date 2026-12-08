# Paper reproduction and M6-C handoff

The English manuscript is [report.tex](report.tex). Build from the
repository root with the accepted M5 closure and accepted publication
package restored under `build/m5/closure/` and
`build/m6/paper-figures/`. The [manifest](../figure_manifest.json)
provides exact input and output fingerprints. Generated PDFs and
inspection previews remain under ignored `build/m6b/`.

```powershell
& .venv/Scripts/python.exe analysis/m6/paper/verify.py
New-Item -ItemType Directory -Force build/m6b/paper | Out-Null
& .\build\m6b\toolchain\tectonic.exe --keep-logs --outdir build/m6b/paper analysis/m6/paper/report.tex
```

The compiler is a portable Tectonic executable stored locally in
`build/m6b/toolchain/`. An installed Tectonic can be used from PATH.
The first run may retrieve the TeX package bundle. The source uses
the IEEEtran conference class. Use the [M6-A reproduction
instructions](../../../docs/milestones/M6_scientific_analysis.md)
to recreate the verified figures in a fresh directory if required.
The [scientific claim audit](claim_audit.md) records the data and
methodology checks.

## Presentation handoff

After owner review, use this narrative for M6-C:

1. State the storage and redundancy questions. Show the order-to-line
   schema diagram and the lossless handling of orders without lines.
2. Use the allocation figure and the targeted redundancy counts to
   explain why S1 is largest at both scales and where S0/S2 reverse.
3. Use the SF 1 heatmap with its missing-median explanation. Discuss
   Q6 as a zero-relational-join contrast and Q17/Q20 as timeouts. Keep
   optimizer-estimated evidence distinct from elapsed latency.
4. Show complete-workload throughput with the observed ranges and
   the 440 versus 22 offered-operation counts. If presenting the SF 1
   trade-off, show both axes and label the group-median scope.
5. Close with the measured limits and deferred SF 10, concurrency,
   and sensitivity work.

The [paper plan](../paper_plan.md) retains the ten accepted publication
requirements. Use the locked figures and exact result tables for any
presentation extracts. Confirm author and course metadata before final
submission. M6-C remains pending owner review.
