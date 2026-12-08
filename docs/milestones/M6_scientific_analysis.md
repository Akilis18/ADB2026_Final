# M6-A scientific analysis and final research figures

M6-A began on a clean `feat/m5-formal-experiments` at accepted
M5 closure `0c1fd6a55bc641b6ab49eace486623978a12c2e2`. Owner
approval covered analysis, figure and table production, source review,
and paper planning. All experiment gates remained closed.

## Deliverables

- [Scientific analysis](../../analysis/m6/scientific_analysis.md) answers
  RQ1–RQ6 with separate allocation, targeted redundancy, logical
  complexity, physical plans, latency and throughput evidence. It
  includes the selected Q3, Q6, Q9, Q15, Q17 and Q20 cases, integrated
  interpretation, and four-part threats to validity.
- [Reference review](../../analysis/m6/reference_review.md) records
  direct inspection of the retained Taipalus v1 and TPC-H revision
  3.0.1 PDFs, their bibliographic details and the adaptation matrix.
- [Figure manifest](../../analysis/m6/figure_manifest.json) binds
  13 figures, 21 CSVs, the compact Markdown tables and a LaTeX
  throughput table to the accepted closure. The manifest SHA-256 is
  `2d372c9b1f42731a2d1d92394defd68e01d2667bcf44fc038cf0ff194a54814c`.
- [Paper plan and M6-B handoff](../../analysis/m6/paper_plan.md)
  proposes an IEEE-style section sequence and a compact selection.

Publication outputs are under ignored `build/m6/paper-figures/`.
Every figure has a PDF and a 320-dpi PNG preview. PDF text and linework
are vector, and the heatmap matrices use embedded images. File stems
01–13 cover schema transformations, allocation, relative storage,
redundancy, JSON, complexity, the two latency heatmaps, S2-relative
latency, measured completion, throughput, makespan and the
storage/throughput trade-off. Per-query medians unavailable due to
timeouts are marked with an ×. Observed repetition markers and
ranges preserve the three-run evidence.

## Reproduce

From the repository root, after restoring the fingerprinted M5
closure files, use a fresh output directory. The optional analysis
requirements add Matplotlib for figure generation and pypdf for
reference inspection. They leave the runtime requirements separate.

```powershell
& .venv/Scripts/python.exe -m pip install -r analysis/m6/requirements.txt
$env:MPLCONFIGDIR = Join-Path (Get-Location) 'build/m6/mpl-cache'
& .venv/Scripts/python.exe analysis/m6/render.py build/m6/paper-figures
```

The three M5 closure files matched their approved fingerprints
and reproduced byte for byte. Two independent render destinations
produced identical contents across all 50 files. PDF creation and
modification timestamps are suppressed. Rendering was verified
on the current Windows environment with Matplotlib 3.11.2.
Other rendering stacks or dependency versions can change font
metrics or encoded bytes.

All figure previews were inspected for clipping, labels, scale,
baseline, legend and unavailable-value handling. Storage and completion
legends were moved outside the data region. The updated panels were
checked in grayscale. The two missing SF 1 S0 latency cells have no
numeric color value. No separate cross-scale chart repeats the paired
panels and matched tables.

## Verification and scope

- [x] 147 offline tests passed, preserving all 144 accepted tests.
- [x] Dependency, whitespace and exclusion checks passed.
- [x] Six read-only administrative inventories, DDL, index policy,
  grants, object state and free locks verified.
- [x] Verified 132 accepted typed oracles and 132 default plan
  fingerprints. Verified the vendor inventory, both executable
  fingerprints, 484 retained fingerprints and prior evidence.
- [x] Historical D1, D2a and D2b-1 outputs reproduced offline.
- [x] Exact comparison denominators, timeout and missingness treatment,
  reference bibliography, and all M6-A deliverables checked.
- [x] No new benchmark measurements or database changes.
- [ ] Owner review before complete paper drafting.
