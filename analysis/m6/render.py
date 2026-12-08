"""Render the M6 figures and tables from the accepted M5 closure artifacts."""

import argparse
from collections import Counter
import csv
from hashlib import file_digest
import json
from math import log2, nan
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[2]
EXPECTED = {
    "final-evidence.json": "50353cc5b506e9597e5096f49520e62f7a6aa808ed46c59e1c8990db27d2869a",
    "report-tables.json": "813ff4f8e4dba152977bfbc133a042e83f249f44a0d1bb633f59b2fcc17fa8b4",
    "figure-data.json": "447050d339f9206ba0322993ebe32037c07518f0469dd9c89e62468acfcb8032",
}
SCALES = ("0.01", "1")
STAGES = ("s0", "s1", "s2")
STYLES = dict(zip(STAGES, (("#0072B2", "///", "o"), ("#E69F00", "...", "s"),
                          ("#009E73", "xxx", "^")), strict=True))
COMMAND = "python analysis/m6/render.py build/m6/paper-figures"


def fingerprint(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def evidence(directory):
    inputs = {}
    for name, expected in EXPECTED.items():
        path = directory / name
        if fingerprint(path) != expected:
            raise ValueError(f"Unaccepted evidence fingerprint: {name}")
        inputs[name] = json.loads(path.read_bytes())
    return tuple(inputs[name] for name in EXPECTED)


def values_grid(rows, key, transform):
    cells = {(row["stage"], row["query"]): row[key] for row in rows}
    if len(rows) != 66 or len(cells) != 66:
        raise ValueError("Expected 66 unique schema-query cells per scale.")
    return [[None if (value := cells[stage, query]) is None else transform(value)
             for query in range(1, 23)] for stage in STAGES]


def matched_plan_changes(rows):
    return Counter(row["stage"] for row in rows
                   if [(access[0], access[1], access[2]) for access in row["access_001"]]
                   != [(access[0], access[1], access[2]) for access in row["access_1"]]
                   or row["features_001"] != row["features_1"])


def save_tables(destination, full, report, figures):
    def table(name, rows):
        columns = list(dict.fromkeys(key for row in rows for key in row))
        with (destination / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows({k: (json.dumps(v, sort_keys=True, separators=(",", ":"))
                                  if isinstance(v, (list, dict)) or v is None else v)
                              for k, v in row.items()} for row in rows)

    table("configuration", [{**full["configuration"], "server": full["database_inventories"][0]["server"],
                              "session": full["database_inventories"][0]["session"]}])
    table("inventory-and-storage", report["storage"])
    table("storage-by-table", full["storage_tables"])
    table("storage-transitions", report["storage_transitions"])
    redundancy = redundancy_rows(report)
    table("redundancy", redundancy)
    table("native-json", report["native_json"])
    table("logical-complexity", full["logical_complexity"])
    table("complexity-totals", [dict(stage=s, **r) for s, r in report["logical_counts"].items()])
    table("physical-plans", full["physical_plans"])
    table("plan-changes", full["cross_scale_plans"])
    table("latency-by-query", sorted(full["latency"]["measured_summaries"],
                                    key=lambda r: (r["scale"], r["query"], r["stage"])))
    measured = [row for row in full["latency"]["attempts"] if row["phase"] == "measured"]
    table("latency-by-attempt", measured)
    cases = {3, 6, 9, 15, 17, 20}
    table("case-study-latency", [r for r in measured if r["query"] in cases])
    table("case-study-plans", [r for r in full["physical_plans"] if r["query"] in cases])
    table("case-study-throughput", [r for r in full["throughput"]["attempts"]
                                    if r["query"] in cases and r["scale"] == "1"])
    table("q15-latency-lifecycle", [row for row in full["latency"]["q15"] if row["phase"] == "measured"])
    table("q15-throughput-lifecycle", [r for r in full["throughput"]["attempts"] if r["query"] == 15])
    table("throughput-by-run", figures["workload_makespan"])
    table("throughput-relative", report["relative_throughput"])
    table("throughput-groups", [dict(group=g, **{f"{key}_{stat}": value
                                  for key in ("successful_qps", "offered_qps", "makespan_seconds",
                                              "total_operation_seconds", "completion_rate")
                                  for stat, value in row[key].items()}, timeouts=row["timeouts"])
                                for g, row in report["throughput_groups"].items()])
    table("research-findings", full["questions"])

    def compact(title, headers, rows):
        yield f"## {title}\n"
        yield "| " + " | ".join(headers) + " |"
        yield "| " + " | ".join("---" for _ in headers) + " |"
        for row in rows:
            yield "| " + " | ".join(map(str, row)) + " |"
        yield ""

    lines = ["# M6 report-ready tables", "", "Exact values and per-query rows are in the companion CSVs.",
             "Source: fingerprinted M5 closure artifacts listed in the figure manifest.", ""]
    lines.extend(compact("Experimental configuration", ("Setting", "Value"), (
        ("Scales and designs", "SF 0.01 / SF 1, S0 / S1 / S2"),
        ("Environment", full["database_inventories"][0]["server"]["version"] + " MySQL, native Windows"),
        ("Workload", "Q01–Q22, one client, default optimizer, three repetitions"),
        ("Throughput", "20 pilot cycles / one SF 1 cycle, no dedicated warm-up"),
        ("SELECT timeout", f"{full['configuration']['timeout_ms']/1000:g} s"))))
    lines.extend(compact("Storage and inventory", ("SF", "Design", "Tables", "Physical rows",
                         "Reconstructed rows", "Data B", "Index B", "Combined B", "Free B"),
                         ((row["scale"], row["stage"].upper(), row["base_tables"],
                           *(f"{row[k]:,}" for k in ("physical_stored_rows", "reconstructed_logical_rows",
                              "data_bytes", "secondary_bytes", "combined_bytes", "internal_free_bytes")))
                          for row in report["storage"])))
    lines.extend(compact("S1 targeted redundancy", ("SF", "Headers", "Non-key occurrences", "Payload B"),
                         ((r["scale"], f"{r['excess_headers']:,}", f"{r['redundant_nonkey_values']:,}",
                           f"{r['redundant_payload_bytes']:,}") for r in redundancy if r["stage"] == "s1")))
    lines.extend(compact("S0 native JSON", ("SF", "Serialized B", "Native B", "Overhead"),
                         ((r["scale"], f"{r['serialized_bytes']:,}", f"{r['native_bytes']:,}",
                           f"{r['overhead_pct']:.2f}%") for r in report["native_json"])))
    counts = report["logical_counts"]
    lines.extend(compact("Logical query complexity", ("Category", "S0", "S1", "S2"),
                         ((key.replace("_", " "), *(counts[s][key] for s in STAGES))
                          for key in sorted(counts["s0"]))))
    completion = figures["latency_completion"]
    lines.extend(compact("Formal measured latency coverage", ("SF", "Design", "Correct", "Timeout", "Fastest"),
                         ((sf, s.upper(), sum(r["successful"] for r in completion if
                                             (r["scale"], r["stage"]) == (sf, s)),
                           sum(r["outcomes"].get("TIMEOUT", 0) for r in completion if
                               (r["scale"], r["stage"]) == (sf, s)), report["latency_fastest"][sf][s])
                          for sf in SCALES for s in STAGES)))
    groups = report["throughput_groups"]
    throughput_rows = []
    for sf in SCALES:
        for s in STAGES:
            group = groups[f"{sf}/{s}/1"]
            rate = group["successful_qps"]
            throughput_rows.append((sf, s.upper(), *(f"{rate[k]:.6g}" for k in ("median", "minimum", "maximum")),
                                    group["timeouts"]))
    headers = ("SF", "Design", "Median correct/s", "Min", "Max", "Timeouts")
    lines.extend(compact("Formal equal-work throughput", headers, throughput_rows))
    lines.extend(compact("Research findings", ("Question", "Observation"),
                         ((r["id"], r["observation"]) for r in full["questions"])))
    (destination / "report-tables.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    latex = ["\\begin{tabular}{llrrrr}",
             " & ".join(headers) + r" \\ \hline",
             *(" & ".join(map(str, row)) + r" \\" for row in throughput_rows), "\\end{tabular}"]
    (destination / "throughput-table.tex").write_text("\n".join(latex) + "\n", encoding="utf-8", newline="\n")


def redundancy_rows(report):
    payload = {(row["scale"], row["stage"]): row["redundant_payload_bytes"] for row in report["redundant_payload"]}
    return [dict(row, redundant_payload_bytes=payload[row["scale"], row["stage"]])
            for row in report["redundancy"]]


def render(destination, data):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.colors import LogNorm, TwoSlopeNorm
    from matplotlib.patches import Patch
    import numpy as np

    matplotlib.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                                "axes.spines.right": False, "pdf.fonttype": 42, "savefig.dpi": 320,
                                "axes.axisbelow": True})
    inventory = []

    def figure(width=6.9, height=3.2, panels=1):
        return plt.subplots(1, panels, figsize=(width, height), layout="constrained", squeeze=False)

    def export(fig, name, purpose, keys, extra=None):
        files = {}
        for suffix, metadata in (("pdf", {"CreationDate": None, "ModDate": None, "Creator": "ADB2026 M6"}),
                                 ("png", {"Software": "ADB2026 M6"})):
            path = destination / f"{name}.{suffix}"
            fig.savefig(path, metadata=metadata)
            files[path.name] = fingerprint(path)
        plt.close(fig)
        inventory.append(dict(figure=name, use=purpose, source_keys=keys, files=files,
                              supplemental_source={extra: fingerprint(ROOT / extra)} if extra else None))

    def bars(ax, xx, vals, stage, **kwargs):
        color, hatch, _ = STYLES[stage]
        return ax.bar(xx, vals, color=color, hatch=hatch, edgecolor="#242424", linewidth=.55, **kwargs)

    def label(ax, ylabel):
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", alpha=.25)

    fig, axs = figure(height=2.45)
    ax = axs[0, 0]
    ax.set_axis_off()
    designs = (
        "S0  Nested\nOne row per order\nHeader + JSON line items\nEmpty array for orders\nwithout lines",
        "S1  Atomic flattened\nOne row per line item\nOrder header repeated\nResidual order table\nfor orders without lines",
        "S2  Decomposed\nORDERS: one per order\nLINEITEM: one per line\nOrder key links\nheader and detail",
    )
    for i, (stage, caption) in enumerate(zip(STAGES, designs, strict=True)):
        ax.text(.15 + .35*i, .54, caption, transform=ax.transAxes, va="center", ha="center",
                linespacing=1.45, bbox=dict(boxstyle="square,pad=.65", facecolor="white",
                                           edgecolor=STYLES[stage][0], linewidth=1.5))
    for x in (.30, .65):
        ax.annotate("", xy=(x+.06, .54), xytext=(x-.01, .54), xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->", color="black"))
    ax.text(.5, .14, "Six shared lookup and entity tables retained in every design",
            ha="center", transform=ax.transAxes)
    export(fig, "01-schema", "Schema design and residual-order handling", [],
           "docs/design/m3/final_schema_specification.md")

    fig, axs = figure(panels=2)
    for ax, sf in zip(axs[0], SCALES, strict=True):
        for i, stage in enumerate(STAGES):
            rows = [r for r in data["physical_storage_breakdown"] if (r["scale"], r["stage"]) == (sf, stage)]
            allocated = sum(r["data_bytes"] for r in rows)/2**20
            bars(ax, i, allocated, stage, width=.61)
            ax.bar(i, sum(r["secondary_bytes"] for r in rows)/2**20, bottom=allocated, width=.61,
                   facecolor="white", edgecolor="#242424", hatch="---", linewidth=.55)
        ax.set(xticks=range(3), xticklabels=[s.upper() for s in STAGES], title=f"SF {sf}")
        label(ax, "Allocated storage (MiB)")
    fig.legend(handles=[Patch(color="#666666", label="Clustered / data"),
                        Patch(facecolor="white", edgecolor="black", hatch="---", label="Secondary index")],
               loc="outside upper center", ncols=2, frameon=False, fontsize=8)
    export(fig, "02-storage", "Physical allocation breakdown", ["physical_storage_breakdown"])

    fig, axs = figure(height=2.95)
    ax = axs[0, 0]
    transitions = ("s0_to_s1_pct", "s1_to_s2_pct", "s0_to_s2_pct")
    for i, sf in enumerate(SCALES):
        vals = {r["comparison"]: r["pct"] for r in data["relative_storage_changes"] if r["scale"] == sf}
        ax.bar([x + (i-.5)*.32 for x in range(3)], [vals[k] for k in transitions], .30,
               color=("#6BAED6", "#454545")[i], hatch=("", "//")[i], edgecolor="black", label=f"SF {sf}")
    ax.axhline(0, color="black", lw=.7)
    ax.set(xticks=range(3), xticklabels=["S0 to S1", "S1 to S2", "S0 to S2"])
    label(ax, "Allocation change (% of starting design)")
    ax.legend(frameon=False)
    export(fig, "03-relative-storage", "Transition direction and allocation denominator", ["relative_storage_changes"])

    fig, axs = figure(panels=2)
    for ax, key, title, divisor in zip(axs[0], ("excess_headers", "redundant_payload_bytes"),
                                       ("Excess headers (millions)", "Canonical payload (MiB)"), (1e6, 2**20), strict=True):
        vals = {r["scale"]: r[key] for r in data["header_copies_and_payload"] if r["stage"] == "s1" and key in r}
        patches = bars(ax, range(2), [vals[s]/divisor for s in SCALES], "s1", width=.53)
        ax.bar_label(patches, fmt="%.3g", padding=3)
        ax.set(xticks=range(2), xticklabels=["SF 0.01", "SF 1"], title="S1 targeted excess")
        ax.margins(y=.15)
        label(ax, title)
    export(fig, "04-redundancy", "Targeted excess eliminated by decomposition", ["header_copies_and_payload"])

    fig, axs = figure(panels=2)
    for ax, row in zip(axs[0], data["native_json_overhead"], strict=True):
        bars(ax, [0, 1], [row["serialized_bytes"]/2**20, row["native_bytes"]/2**20], "s0", width=.55)
        ax.set(xticks=[0, 1], xticklabels=["Serialized", "Native"], title=f"SF {row['scale']}  (+{row['overhead_pct']:.2f}%)")
        label(ax, "JSON representation (MiB)")
    export(fig, "05-native-json", "Native overhead relative to serialized UTF-8", ["native_json_overhead"])

    fig, axs = figure(height=3.35)
    ax = axs[0, 0]
    keys = ("relation_reference_count", "selections", "relational_joins", "aggregates",
            "nested_select_blocks", "json_expansions", "distinct_modifiers", "set_operations")
    for i, stage in enumerate(STAGES):
        vals = [sum(r[k] for r in data["query_complexity"] if r["stage"] == stage) for k in keys]
        bars(ax, [x+(i-1)*.25 for x in range(len(keys))], vals, stage, width=.23, label=stage.upper())
    ax.set(xticks=range(len(keys)), xticklabels=("Relation\nrefs", "Selections", "Relational\njoins", "Aggregates",
                                               "Nested\nSELECTs", "JSON\nexpansions", "DISTINCT", "Set ops"))
    label(ax, "Count across 22 query identities")
    ax.legend(ncols=3, frameon=False)
    export(fig, "06-complexity", "Selected unweighted logical categories", ["query_complexity"])

    latency = data["relative_latency"]
    low, high = min(r["median_fetch_ns"] for r in latency if r["median_fetch_ns"] is not None), max(
        r["median_fetch_ns"] for r in latency if r["median_fetch_ns"] is not None)

    def heatmap(ax, grid, norm, cm, title):
        array = np.array([[nan if v is None else v for v in row] for row in grid])
        cm = plt.get_cmap(cm).with_extremes(bad="#dddddd")
        image = ax.imshow(array, aspect="auto", cmap=cm, norm=norm)
        ax.set(xticks=range(22), xticklabels=[f"{q:02}" for q in range(1, 23)],
               yticks=range(3), yticklabels=[s.upper() for s in STAGES], title=title)
        ax.tick_params(axis="x", labelsize=7)
        for i, j in zip(*np.where(np.isnan(array)), strict=True):
            ax.text(j, i, "×", ha="center", va="center", color="black", fontsize=11)
        return image

    for number, sf, key in ((7, "0.01", "latency_sf001"), (8, "1", "latency_sf1")):
        fig, axs = figure(height=2.05)
        ax = axs[0, 0]
        grid = values_grid(data[key], "median_fetch_ns", lambda ns: ns/1e6)
        image = heatmap(ax, grid, LogNorm(low/1e6, high/1e6), "cividis", f"SF {sf}")
        ax.set_xlabel("Query ID" + ("  ·  × = no successful median" if sf == "1" else ""))
        fig.colorbar(image, ax=ax, label="Successful median (ms)", shrink=.88)
        export(fig, f"{number:02}-latency-sf{sf.replace('.', '')}", "Successful D1 SELECT/fetch medians", [key])

    fig, axs = plt.subplots(2, 1, figsize=(6.9, 3.8), layout="constrained")
    ratio_key = "relative_latency_design_over_s2"
    bound = max(abs(log2(r[ratio_key])) for r in latency if r[ratio_key] is not None)
    for sf, ax in zip(SCALES, axs, strict=True):
        grid = values_grid([r for r in latency if r["scale"] == sf], ratio_key, log2)
        image = heatmap(ax, grid, TwoSlopeNorm(vcenter=0, vmin=-bound, vmax=bound), "PuOr_r", f"SF {sf}")
    axs[-1].set_xlabel("Query ID  ·  × = unavailable")
    fig.colorbar(image, ax=axs, label="log₂(design median / S2 median)", shrink=.85)
    export(fig, "09-relative-latency", "Matched ratios, zero denotes equal latency", ["relative_latency"])

    fig, axs = figure(panels=2)
    for ax, sf in zip(axs[0], SCALES, strict=True):
        for i, stage in enumerate(STAGES):
            rows = [r for r in data["latency_completion"] if (r["scale"], r["stage"]) == (sf, stage)]
            correct = sum(r["successful"] for r in rows)
            bars(ax, i, correct, stage, width=.55)
            timeouts = sum(r["outcomes"].get("TIMEOUT", 0) for r in rows)
            ax.bar(i, timeouts, bottom=correct, width=.55, color="white", hatch="---", edgecolor="black")
            ax.text(i, 68, f"{correct}/66", ha="center")
        ax.set(xticks=range(3), xticklabels=[s.upper() for s in STAGES], title=f"SF {sf}", ylim=(0, 77))
        label(ax, "Measured D1 attempts")
    fig.legend(handles=[Patch(facecolor="white", edgecolor="black", hatch="---", label="Timeout")],
               loc="outside upper center", frameon=False, fontsize=8)
    export(fig, "10-completion", "Measured D1 correct and timed-out attempts", ["latency_completion"])

    for number, field, ytitle, name in (
            (11, "successful_qps", "Correct operations/s (log scale)", "throughput"),
            (12, "makespan_seconds", "Workload makespan (s, log scale)", "makespan")):
        fig, axs = figure(panels=2)
        for ax, sf in zip(axs[0], SCALES, strict=True):
            for i, stage in enumerate(STAGES):
                vals = [r[field] for r in data["workload_makespan"] if (r["scale"], r["stage"]) == (sf, stage)]
                color, _, marker = STYLES[stage]
                mid = median(vals)
                ax.errorbar(i, mid, yerr=[[mid-min(vals)], [max(vals)-mid]], fmt=marker, color=color,
                            markeredgecolor="black", capsize=4, ms=6)
                ax.scatter([i-.10, i, i+.10], vals, s=11, color="#292929", zorder=5)
            ax.set(xticks=range(3), xticklabels=[s.upper() for s in STAGES], title=f"SF {sf}", yscale="log",
                   xlim=(-.35, 2.35))
            label(ax, ytitle)
        export(fig, f"{number:02}-{name}", "Median, observed range and individual repetitions", ["workload_makespan"])

    fig, axs = figure(panels=2)
    for ax, sf in zip(axs[0], SCALES, strict=True):
        for row in data["storage_throughput_tradeoff"]:
            if row["scale"] == sf:
                color, _, marker = STYLES[row["stage"]]
                ax.scatter(row["combined_bytes"]/2**20, row["successful_ops_per_second"]["median"],
                           color=color, marker=marker, edgecolor="black", label=row["stage"].upper())
        ax.set(xlabel="Combined allocation (MiB)", title=f"SF {sf}", yscale="log")
        label(ax, "Median correct operations/s (log)")
        ax.legend(frameon=False)
    export(fig, "13-tradeoff", "Within-scale physical storage and throughput trade-off", ["storage_throughput_tradeoff"])
    return inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    full, report, figures = evidence(ROOT / "build/m5/closure")
    args.destination.mkdir(parents=True)
    save_tables(args.destination, full, report, figures)
    manifest = dict(inputs={f"build/m5/closure/{name}": digest for name, digest in EXPECTED.items()},
                    command=COMMAND, figures=render(args.destination, figures))
    manifest["tables"] = {p.name: fingerprint(p) for p in sorted(args.destination.iterdir())
                          if p.suffix in {".md", ".csv", ".tex"}}
    (args.destination / "figure-manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
