"""Verify manuscript display values and the accepted figure bindings offline."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from statistics import median

from runpy import run_path


ROOT = Path(__file__).resolve().parents[3]
PAPER = Path(__file__).with_name("report.tex")
SCALES = ("0.01", "1")
DESIGNS = ("s0", "s1", "s2")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    source = PAPER.read_text(encoding="utf-8")
    renderer = run_path(str(ROOT / "analysis/m6/render.py"))
    full, tables, _ = renderer["evidence"](ROOT / "build/m5/closure")
    package = ROOT / "build/m6/paper-figures"
    manifest = json.loads((ROOT / "analysis/m6/figure_manifest.json").read_bytes())
    outputs = dict(manifest["tables"])
    for figure in manifest["figures"]:
        outputs.update(figure["files"])
    check(len(outputs) == 49, "Unexpected publication inventory.")
    for name, expected in outputs.items():
        with (package / name).open("rb") as stream:
            check(file_digest(stream, "sha256").hexdigest() == expected, name)

    def contains(*values):
        for value in values:
            check(value in source, f"Missing manuscript display value: {value!r}")

    allocation = {}
    for row in tables["storage"]:
        fields = ("physical_stored_rows", "data_bytes", "secondary_bytes", "combined_bytes", "internal_free_bytes")
        sf, design = row["scale"], row["stage"]
        storage_row = [sf, design.upper(), *(f"{row[key]:,}" for key in fields)]
        contains(" & ".join(storage_row))
        check(row["data_bytes"] + row["secondary_bytes"] == row["combined_bytes"], storage_row)
        allocation[sf, design] = row["combined_bytes"]
    for row in tables["storage_transitions"]:
        before, _, after, _ = row["comparison"].split("_")
        delta = (allocation[row["scale"], after] / allocation[row["scale"], before] - 1) * 100
        check(abs(delta - row["pct"]) < 1e-10, "Storage transition mismatch.")
        contains(f"{abs(delta):.2f}\\%")
    for row in tables["cross_scale"]:
        contains(f"{row['sf1_over_sf001']:.2f}")
    for row in tables["redundancy"] + tables["redundant_payload"]:
        if row["stage"] == "s1":
            contains(*(f"{value:,}" for value in row.values() if isinstance(value, int)))
    for row in tables["native_json"]:
        contains(f"{row['serialized_bytes']:,}", f"{row['native_bytes']:,}", f"{row['overhead_pct']:.2f}\\%")
    for key in ("relational_joins", "derived_relations", "nested_select_blocks"):
        contains("/".join(str(tables["logical_counts"][design][key]) for design in DESIGNS))
    check(sum(renderer["matched_plan_changes"](full["cross_scale_plans"]).values()) == 9,
          "Changed plan-pair count differs.")
    attempts = full["latency"]["attempts"]
    results = Counter((row["phase"], row["status"]) for row in attempts)
    check(results == {("measured", "PASS"): 390, ("measured", "TIMEOUT"): 6,
                      ("warmup", "PASS"): 130, ("warmup", "TIMEOUT"): 2}, "Latency outcome discrepancy.")
    missing = set()
    for cell in full["latency"]["measured_summaries"]:
        matched = [r for r in attempts if r["phase"] == "measured" and all(
            r[k] == cell[k] for k in ("scale", "stage", "query"))]
        successful = [r["fetch_latency_ns"] for r in matched if r["status"] == "PASS"]
        check(len(matched) == 3 and len(successful) == cell["successful"], "Latency matching differs.")
        check((median(successful) if successful else None) == cell["median_fetch_ns"], "Median differs.")
        if not successful:
            missing.add((cell["scale"], cell["stage"], cell["query"]))
            check(all(r["status"] == "TIMEOUT" for r in matched), "Missing median cause differs.")
        if cell["scale"] == "1" and cell["query"] in (6, 15):
            contains(f"{cell['median_fetch_ns']/1e9:.3f}")
    check(missing == {("1", "s0", 17), ("1", "s0", 20)}, "Unexpected missing medians.")
    for sf in SCALES:
        contains("/".join(str(tables["latency_fastest"][sf][design]) for design in DESIGNS))

    throughput = full["throughput"]
    runs = throughput["runs"]
    check(len(runs) == 18 and sum(r["admitted"] for r in runs) == 4158 and
          sum(r["correct"] for r in runs) == 4151 and sum(r["timeouts"] for r in runs) == 7,
          "Throughput outcome discrepancy.")
    check(Counter(r["query"] for r in throughput["attempts"] if r["status"] == "TIMEOUT")
          == {9: 1, 17: 3, 20: 3}, "Throughput timeout identities differ.")
    check(sum(r["query"] == 15 for r in throughput["attempts"]) == 189, "Q15 count differs.")
    for sf in SCALES:
        for design in DESIGNS:
            group = [r for r in runs if (r["scale"], r["stage"]) == (sf, design)]
            check(len(group) == 3, "Workload repetition count differs.")
            for run in group:
                check(run["offered"] == run["admitted"] == (440 if sf == "0.01" else 22),
                      "Offered-work coverage differs.")
            med = median(r["correct"] / r["makespan_seconds"] for r in group)
            spans = [r["makespan_seconds"] for r in group]
            places = 5 if sf == "0.01" else 6
            contains(f"{med:.{places}f}", f"{min(spans):,.2f}--{max(spans):,.2f}")
    relative = next(r for r in tables["relative_throughput"] if (r["scale"], r["stage"]) == ("1", "s1"))
    contains(f"{relative['ratio_of_medians']:.3f}", f"{relative['median_matched_ratio']:.3f}")
    groups = tables["throughput_groups"]
    rate = {d: groups[f"1/{d}/1"]["successful_qps"]["median"] for d in DESIGNS}
    check(all(allocation["1", a] < allocation["1", b] for a, b in (("s2", "s0"), ("s0", "s1")))
          and rate["s1"] > rate["s2"] > rate["s0"], "SF 1 dominance differs.")
    print("PASS: three closure inputs, 49 outputs, manuscript tables, 132 latency cells, "
          "18 throughput runs and SF 1 dominance.")


if __name__ == "__main__":
    main()
