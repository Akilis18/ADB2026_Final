"""Consolidate accepted M5 evidence from local files without connecting to MySQL."""

import argparse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[1]
DOCS = Path("docs/design/m5")
SCALES = ("0.01", "1")
STAGES = ("s0", "s1", "s2")


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify(root, fingerprints):
    for name, expected in fingerprints.items():
        with (root / name).open("rb") as stream:
            digest = file_digest(stream, "sha256").hexdigest()
        if digest != expected:
            raise ValueError(f"Fingerprint mismatch: {name}")


def selected(group, kind, filename, root):
    paths = [root / path for path in group[kind] if Path(path).name == filename]
    if len(paths) != 1:
        raise ValueError(f"Expected one {filename} for {group['id']}.")
    return load(paths[0])


def fastest(summaries):
    winners = {scale: Counter({stage: 0 for stage in STAGES}) for scale in SCALES}
    for scale in SCALES:
        for query in range(1, 23):
            cells = [(row["median_fetch_ns"], row["stage"]) for row in summaries
                     if row["scale"] == scale and row["query"] == query and row["median_fetch_ns"] is not None]
            best = min(value for value, _ in cells)
            winners[scale].update(stage for value, stage in cells if value == best)
    return winners


def reconcile(storage, latency, throughput):
    totals = [[storage["scales"][scale]["storage"][stage]["combined_bytes"] for stage in STAGES]
              for scale in SCALES]
    if totals != [[18087936, 25247744, 19169280], [1660239872, 2235138048, 1608531968]]:
        raise ValueError("Storage totals differ from the accepted checkpoint.")
    expected = ((45175, 361400, 4339540, 8975249, 10238749),
                (4501215, 36009720, 441468668, 918506406, 1044530706))
    for scale, counts in zip(SCALES, expected, strict=True):
        data = storage["scales"][scale]
        s1, native = data["redundancy"]["s1"], data["native_json"]
        actual = (s1["excess_headers"], s1["redundant_nonkey_values"], s1["redundant_payload_bytes"],
                  native["serialized_bytes"], native["native_bytes"])
        if actual != counts or len(data["default_plans"]) != 66:
            raise ValueError(f"Redundancy, JSON or default plan inventory differs at SF {scale}.")
    logical = storage["structural_summary"]
    if ([logical[stage]["relational_joins"] for stage in STAGES] != [42, 42, 51]
            or logical["s0"]["json_expansions"] != 20):
        raise ValueError("Logical structural counts differ.")
    phases = Counter((row["phase"], row["status"]) for row in latency["attempts"])
    winners = fastest(latency["measured_summaries"])
    unavailable = {(row["scale"], row["stage"], row["query"]) for row in latency["measured_summaries"]
                   if row["median_fetch_ns"] is None}
    if (phases != {("warmup", "PASS"): 130, ("warmup", "TIMEOUT"): 2,
                   ("measured", "PASS"): 390, ("measured", "TIMEOUT"): 6}
            or [list(winners[scale].values()) for scale in SCALES] != [[1, 6, 15], [5, 8, 9]]
            or unavailable != {("1", "s0", 17), ("1", "s0", 20)}):
        raise ValueError("Latency accounting, missing values or fastest counts differ.")
    runs = throughput["runs"]
    outcomes = Counter(row["status"] for row in throughput["attempts"])
    timeouts = Counter(row["query"] for row in throughput["attempts"] if row["status"] == "TIMEOUT")
    if (len(runs) != 18 or sum(row["offered"] for row in runs) != 4158
            or outcomes != {"PASS": 4151, "TIMEOUT": 7} or timeouts != {9: 1, 17: 3, 20: 3}):
        raise ValueError("Formal throughput accounting differs.")
    return winners


def consolidate(root=ROOT):
    registry = load(root / DOCS / "evidence_registry.json")
    groups = {group["id"]: group for group in registry["groups"]}
    fingerprints = dict(registry["reference_sources"], **registry["future_manifest"])
    for group in groups.values():
        fingerprints.update(group.get("design", {}))
        fingerprints.update(group["raw"])
        fingerprints.update(group["derived"])
    verify(root, fingerprints)
    storage = selected(groups["physical-storage"], "raw", "results.json", root)
    latency = selected(groups["d1"], "derived", "formal-results.json", root)
    latency_plot = selected(groups["d1"], "derived", "plot-ready.json", root)
    throughput = selected(groups["d2b-1"], "derived", "formal-results.json", root)
    plot = selected(groups["physical-storage"], "derived", "plot-ready.json", root)
    feasibility = selected(groups["d2a"], "derived", "feasibility-results.json", root)
    windows = feasibility["windows"]
    outcomes = Counter()
    for window in windows:
        outcomes.update(window["outcomes"])
    failure = [window for window in windows if not window["end"]["metrics"]["workload_coverage"]]
    if (len(windows) != 6 or outcomes != {"PASS": 114514, "TIMEOUT": 2}
            or len(failure) != 1 or failure[0]["window"]["window_id"] != "w04"
            or (failure[0]["end"]["metrics"]["distinct_admitted"],
                failure[0]["end"]["metrics"]["distinct_correct_completed"]) != (8, 6)):
        raise ValueError("Feasibility accounting or coverage differs.")
    winners = reconcile(storage, latency, throughput)

    tables, allocations, inventories, plans = [], [], [], []
    for scale in SCALES:
        data = storage["scales"][scale]
        for stage in STAGES:
            group = data["storage"][stage]
            rows = sum(group["physical_rows"].values())
            logical = sum(value["rows"] for value in data["content"].values())
            allocations.append({key: group[key] for key in (
                "scale", "stage", "schema", "data_bytes", "secondary_bytes", "combined_bytes",
                "internal_free_bytes", "base_tables", "relative_to_s2")} | {
                    "physical_stored_rows": rows, "reconstructed_logical_rows": logical})
            tables.extend(dict(scale=scale, stage=stage, physical_rows=group["physical_rows"][row["table"]], **row)
                          for row in group["allocation"])
            inventories.append({key: group[key] for key in (
                "scale", "stage", "schema", "indexes", "objects", "physical_rows", "q15_rights", "session", "server")})
        plans.extend(data["default_plans"].values())
    verify(root, {plan["path"]: plan["plan_sha256"] for plan in plans})
    relative_throughput = []
    rate_group = throughput["groups"]
    for scale in SCALES:
        for stage in STAGES:
            matched = [entry for entry in throughput["relative"] if entry["run_id"].startswith(f"sf{scale}-")
                       and entry["run_id"].endswith(f"-{stage}")]
            relative_throughput.append(dict(
                scale=scale, stage=stage,
                ratio_of_medians=rate_group[f"{scale}/{stage}/1"]["successful_qps"]["median"]
                / rate_group[f"{scale}/s2/1"]["successful_qps"]["median"],
                median_matched_ratio=median(entry["versus_matched_s2"] for entry in matched)))
    cross_scale = {
        "allocation": [{"stage": stage, "sf1_over_sf001": allocations[i+3]["combined_bytes"]
                        / allocations[i]["combined_bytes"]} for i, stage in enumerate(STAGES)],
        "latency": [row for row in latency["measured_summaries"] if row["scale"] == "1"],
        "throughput": [row for row in throughput["relative"] if row["run_id"].startswith("sf1-")],
    }
    tradeoff = [dict(allocation, successful_ops_per_second=rate_group[
        f"{allocation['scale']}/{allocation['stage']}/1"]["successful_qps"]) for allocation in allocations]
    figure_data = dict(
        physical_storage_breakdown=tables, relative_storage_changes=plot["relative_storage"],
        header_copies_and_payload=plot["logical_redundancy"] + plot["redundant_payload"],
        native_json_overhead=plot["native_json"], query_complexity=plot["structural_complexity"],
        latency_sf001=[row for row in latency["measured_summaries"] if row["scale"] == "0.01"],
        latency_sf1=cross_scale["latency"], relative_latency=latency_plot["heatmap_relative_and_cross_scale"],
        latency_completion=latency_plot["completion"], throughput_median_range=rate_group,
        workload_makespan=throughput["runs"], storage_throughput_tradeoff=tradeoff, cross_scale=cross_scale)
    compact = dict(storage=allocations, storage_transitions=plot["relative_storage"],
                   redundancy=plot["logical_redundancy"], redundant_payload=plot["redundant_payload"],
                   native_json=plot["native_json"], logical_counts=storage["structural_summary"],
                   latency_fastest=winners, latency_accounting=latency["accounting"],
                   throughput_groups=rate_group, relative_throughput=relative_throughput,
                   throughput_totals=throughput["totals"], cross_scale=cross_scale["allocation"])
    research = load(root / DOCS / "final_research_matrix.json")
    dictionary = load(root / DOCS / "final_metric_dictionary.json")
    metric_names = {metric["name"] for metric in dictionary["metrics"]}
    if any(set(row["evidence"]) - groups.keys() or set(row["metrics"]) - metric_names
           for row in research["questions"]):
        raise ValueError("Research question cites an unknown evidence group or metric.")
    configuration = dict(scales=SCALES, stages=STAGES, clients=1, dedicated_throughput_warmup=False,
                         throughput_cycles={"0.01": 20, "1": 1}, repetitions=3, timeout_ms=900000,
                         optimizer="default", source_bindings=registry["scale_bindings"],
                         deferred=["SF 10", "four-client throughput", "optimizer sensitivity"])
    return {
        "report-tables.json": compact,
        "figure-data.json": figure_data,
        "final-evidence.json": dict(
            configuration=configuration, database_inventories=inventories, storage_tables=tables,
            report_tables=compact, physical_plans=plans, cross_scale_plans=storage["cross_scale_plans"],
            qualification_only_plans=storage["qualification_only_plans"],
            logical_complexity=plot["structural_complexity"], latency=latency, throughput=throughput,
            fixed_window_feasibility=feasibility, cross_scale=cross_scale, provenance=registry,
            metric_dictionary=dictionary, **research),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="A new directory for derived JSON files")
    args = parser.parse_args()
    try:
        outputs = consolidate()
        args.destination.mkdir(parents=True)
        for name, artifact in outputs.items():
            (args.destination / name).write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n",
                                                 encoding="utf-8", newline="\n")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"[FAIL] {error}\n")
    print(f"[PASS] Consolidated {len(outputs)} artifacts into {args.destination}")


if __name__ == "__main__":
    main()
