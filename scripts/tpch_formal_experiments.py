"""Bind the approved two-scale workloads and guard future measurements."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing, contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess

if __package__:
    from . import tpch_sf10_workload as runner
else:
    import tpch_sf10_workload as runner

o, eq, plan = runner.o, runner.equivalence, runner.plan
ROOT = o.ROOT
TARGETS = {scale: eq.targets_for(scale) for scale in ("0.01", "1")}
STAGES = ("s0", "s1", "s2")
REPORTS = {
    "0.01": ("20261206T052047096860Z", "20261206T053108384170Z-q15-resume"),
    "1": ("20261206T102120958087Z", "20261206T112855283221Z", "20261206T111453584740Z-s0-materialization-retry"),
}
REDUNDANCY_REPORTS = {
    "0.01": ("build/m3/s0-load-20261206T044641183261Z.json", "build/m3/s1-verify-20261206T044735635984Z.json"),
    "1": ("build/m4/sf1/20261206T063647071971Z-s0-verify/report.json",
          "build/m4/sf1/20261206T095642370521Z-s1-verify/report.json"),
}
ARCHIVE = "build/m5/20261206T141109883150Z-retained-evidence-sha256.json"
ARCHIVE_SHA256 = "617d8aab3a5cbde17bea465c534020e8383985980392eb1925edf80200b93bb4"
FORMAL_GATE_OPEN = False
TOTALS = {"0.01": (26_630, 71_805, 86_805), "1": (2_660_030, 7_161_245, 8_661_245)}
START_GIB = {"latency": 45, "throughput": 60, "sensitivity": 50}


def target(scale, stage, schema):
    if not schema or TARGETS.get(scale, {}).get(stage) != schema:
        raise ValueError("Unapproved formal scale, schema design or exact target.")


def require_live(kind, scale, stage, schema, workers, approvals):
    target(scale, stage, schema)
    if kind == "latency":
        raise ValueError("Formal latency requires the dedicated D1 coordinator.")
    if kind not in START_GIB or (kind == "sensitivity" and scale != "1"):
        raise ValueError("Unapproved formal phase or sensitivity scale.")
    if workers not in (1, 4, 8) or (kind != "throughput" and workers != 1):
        raise ValueError("Unapproved client count.")
    if any(f"workers-{n}" not in approvals for n in (4, 8) if workers >= n):
        raise ValueError("Separate approval is required for each concurrency escalation.")
    if not FORMAL_GATE_OPEN or kind not in approvals:
        raise ValueError("Formal measurement remains disabled pending approval.")


def pinned(path, fingerprint):
    return json.loads(runner.construction.read_bound(path, fingerprint))


def accepted_artifact(relative, inventory):
    key = relative.as_posix()
    if key not in inventory:
        raise ValueError(f"Missing accepted fingerprint for {key}.")
    return pinned(ROOT / relative, inventory[key])


def qualified_sql_identity(query):
    statements = [query.create_view, query.select, f"DROP VIEW {eq.m2.VIEW}"] if query.create_view else [query.select]
    return sha256((";\n\n".join(statements) + ";\n").encode("ascii")).hexdigest()


def redundancy(scale, counts, inventory):
    s0, s1 = (accepted_artifact(Path(path), inventory) for path in REDUNDANCY_REPORTS[scale])
    orders, lines = counts["s2"]["orders"], counts["s2"]["lineitem"]
    excess = lines + counts["s1"]["residual_orders"] - orders
    accepted = s1["redundancy"]
    if (accepted["excess_headers"], accepted["redundant_nonkey_values"]) != (excess, 8*excess):
        raise ValueError("Retained logical redundancy counts differ.")
    serialized = s0["transformation"]["serialized_json_bytes"] if scale == "0.01" else s0["json"]["serialized_bytes"]
    return {"average_lineitems_per_order": lines/orders,
            "s0": dict(excess_headers=0, redundant_nonkey_values=0, redundant_payload_bytes=0,
                       serialized_json_bytes=serialized),
            "s1": accepted,
            "s2": dict(excess_headers=0, redundant_nonkey_values=0, redundant_payload_bytes=0,
                       targeted_excess_headers_removed=excess, targeted_nonkey_occurrences_removed=8*excess,
                       targeted_payload_bytes_removed=accepted["redundant_payload_bytes"])}


def expected_counts(scale, content):
    counts = {name: item["rows"] for name, item in content.items()}
    orders, lines = counts["orders"], counts["lineitem"]
    common = {name: rows for name, rows in counts.items() if name not in {"orders", "lineitem"}}
    result = {"s0": dict(common, nested_orders=orders), "s1": dict(common, wide_lineitem=lines, residual_orders=0),
              "s2": counts}
    if tuple(sum(result[s].values()) for s in STAGES) != TOTALS[scale]:
        raise ValueError("Retained canonical counts differ from the approved population.")
    return result


def bind(scale):
    if scale not in TARGETS:
        raise ValueError("Only the two approved scales can be bound.")
    _, manifest, queries = eq.workload(scale)
    inventory = pinned(ROOT / ARCHIVE, ARCHIVE_SHA256)
    folder, q15_folder, *retry_folder = (Path("build/m4") / item for item in REPORTS[scale])
    baseline = accepted_artifact(folder / "report.json", inventory)
    q15 = accepted_artifact(q15_folder / "report.json", inventory)
    retry = accepted_artifact(retry_folder[0] / "report.json", inventory) if retry_folder else {}
    if baseline["scale"] != scale or any(report["manifest_sha256"] != manifest for report in (baseline, q15)):
        raise ValueError("Retained workload provenance does not match the scale manifest.")
    if scale == "0.01" and q15["prior_report_sha256"] != inventory[(folder / "report.json").as_posix()]:
        raise ValueError("The Q15 resume is not bound to the accepted pilot report.")
    content = baseline["preflight"]["s2"]["content"]
    counts = expected_counts(scale, content)
    if any(baseline["preflight"][stage]["content"] != content for stage in STAGES):
        raise ValueError("Canonical verification reports disagree.")
    if scale == "1":
        eq.accepted_qualification(queries)
        verified, physical = eq.sf1_population()
        if verified != content or physical != counts:
            raise ValueError("Independent SF 1 verification differs from the retained binding.")
        final = accepted_artifact(q15_folder / "gate4c-qualification-checkpoint.json", inventory)
        reports = (folder, q15_folder, retry_folder[0])
        if [final[k] for k in ("default_report_sha256", "q15_report_sha256", "retry_report_sha256")] != [
                inventory[(directory / "report.json").as_posix()] for directory in reports]:
            raise ValueError("The final SF 1 checkpoint does not bind the selected reports.")
    entries, plans, complexity, sources = {}, {}, {}, {}
    for number, (adapted, provenance) in queries.items():
        key = str(number)
        original = baseline["queries"][key]
        used = q15 if number == 15 else baseline
        case = used["queries"] if scale == "0.01" and number == 15 else used["queries"][key]
        if original["provenance"] != provenance:
            raise ValueError(f"Q{number:02}: parameter or raw SQL provenance differs.")
        entries[key], plans[key], complexity[key], sources[key] = {}, {}, {}, {}
        for stage in STAGES:
            label = f"{stage}-q{number:02}"
            adjusted = scale == "1" and stage == "s0" and number in (17, 20)
            default = case[stage]
            row_folder = (q15_folder / stage if scale == "0.01" and number == 15 else
                          (q15_folder if number == 15 else folder) / stage / f"q{number:02}")
            plan_path = row_folder / "explain.json"
            if adjusted:
                item = retry["queries"][key]
                row_folder = retry_folder[0] / f"q{number:02}"
                ok = default["status"] == "TIMEOUT" and item["previous_status"] == "TIMEOUT" and item["direct"] == "PASS"
            else:
                item = default
                ok = stage == "s2" or used["comparisons"][label]["status"] == "PASS"
            if (not ok or item["status"] != "PASS" or item["warnings"]
                    or item.get("schema", default["schema"]) != TARGETS[scale][stage]
                    or item.get("provenance", case.get("provenance")) != provenance
                    or item["sql_sha256"] != qualified_sql_identity(adapted[stage])
                    or default["sql_sha256"] != item["sql_sha256"]
                    or (scale == "1" and item["qualification"] != "PASS")
                    or (number == 15 and not (item["view_created"] and item["view_removed"]))):
                raise ValueError(f"{scale}/{label}: retained qualification binding differs.")
            rows = accepted_artifact(row_folder / "rows.json", inventory)
            typed = runner.read_rows(rows, item["types"])
            if len(rows) != item["rows"] or eq.m2.inspect_result(number, item["columns"], typed, None) != item["result_sha256"]:
                raise ValueError(f"{scale}/{label}: retained result hash differs.")
            candidates = None
            if number in eq.m2.ROW_LIMITS:
                candidates = accepted_artifact(row_folder / "ordered_candidates.json", inventory)
                if not eq.valid_limit(number, runner.read_rows(candidates, item["types"]), typed):
                    raise ValueError(f"{scale}/{label}: retained ordered candidate set differs.")
            entries[key][stage] = dict(columns=item["columns"], types=item["types"], rows=rows, candidates=candidates)
            sources[key][stage] = dict(default_status=default["status"], result_basis=(
                "qualification-only-derived_merge=off" if adjusted else "default"), supplied_answers=scale == "1",
                sql_sha256=item["sql_sha256"], parameter_sha256=provenance["parameter_log_sha256"],
                rows_sha256=inventory[(row_folder / "rows.json").as_posix()])
            complexity[key][stage] = eq.complexity(adapted[stage], number)
            sql = " ".join(filter(None, (adapted[stage].create_view, adapted[stage].select)))
            tokens = [token.lower() for token in eq.TOKEN.findall(sql)]
            complexity[key][stage].update(
                relation_reference_count=len(complexity[key][stage]["base_references"]),
                nested_select_blocks=sum(a == "(" and b == "select" for a,b in zip(tokens,tokens[1:])),
                json_extractions=tokens.count("json_extract")+tokens.count("json_value"))
            plans[key][stage] = (eq.describe_plan(accepted_artifact(plan_path, inventory))
                                 if plan_path.as_posix() in inventory else None)
    if set(entries) != {str(n) for n in range(1, 23)}:
        raise ValueError("Qualification must cover all 22 queries.")
    if scale == "1":
        defaults = accepted_artifact(q15_folder / "gate4c-default-plan-summaries.json", inventory)
        for number in (17, 20):
            plans[str(number)]["s0"] = defaults[f"s0-q{number:02}"]
    return dict(scale=scale, manifest=manifest, queries={n: pair[0] for n, pair in queries.items()},
                counts=counts, results=entries, complexity=complexity, plans=plans, provenance=sources,
                content=content, redundancy=redundancy(scale, counts, inventory))


def design(kind, workers=1):
    if kind not in START_GIB or workers not in (1, 4, 8) or (kind != "throughput" and workers != 1):
        raise ValueError("Unapproved design.")
    schedules = {}
    for scale in (("1",) if kind == "sensitivity" else TARGETS):
        schedule = plan.plan(kind, 3, workers)
        schedule.update(scale=scale, targets=TARGETS[scale], qgen_seed=1729 if scale == "0.01" else None)
        schedules[scale] = schedule
    return schedules


@contextmanager
def audited(scale, stage, schema, expected, *, lock=False, native_json=False):
    target(scale, stage, schema)
    with closing(o.mysql.connector.connect(**o.connection_config(schema=schema))) as conn:
        conn.start_transaction(consistent_snapshot=True, readonly=True)
        with closing(conn.cursor(buffered=True)) as cur:
            cur.execute("SELECT DATABASE(),CURRENT_USER(),@@foreign_key_checks,@@sql_mode,"
                        "@@transaction_isolation,@@div_precision_increment,@@optimizer_switch,VERSION(),"
                        "@@datadir,@@tmpdir,@@innodb_buffer_pool_size,@@tmp_table_size,@@temptable_max_ram")
            database, user, fk, mode, isolation, precision, optimizer, version, data, temp, pool, tmp, temptable = cur.fetchone()
            if ((database, user, fk) != (schema, f"{o.ACCOUNT}@127.0.0.1", 1)
                    or not {"STRICT_TRANS_TABLES", "STRICT_ALL_TABLES"} & set(mode.split(","))
                    or len({Path(x).anchor.lower() for x in (data, *temp.split(";"), str(ROOT))}) != 1):
                raise ValueError("Unexpected target, configuration or resource volumes.")
            cur.execute("SET SESSION information_schema_stats_expiry=0")
            cur.execute("SELECT ID FROM performance_schema.processlist "
                        "WHERE DB=DATABASE() AND ID<>CONNECTION_ID() AND COMMAND<>'Sleep'")
            if cur.fetchall():
                raise ValueError(f"{schema}: conflicting visible operation.")
            names = (f"{schema}:m2", f"{schema}:m5", f"{schema}:m5:q15")
            held = []
            try:
                for name in names:
                    hold = lock and not name.endswith(":q15")
                    cur.execute("SELECT GET_LOCK(%s,0)" if hold else "SELECT IS_FREE_LOCK(%s)", (name,))
                    if cur.fetchone() != (1,):
                        raise ValueError(f"{schema}: accepted schema operation lock is held.")
                    if hold:
                        held.append(name)
                tables = o.schema_tables() if stage == "s2" else eq.variants.definitions(stage, ROOT/"sql"/"variants"/stage/"schema.sql")
                report = {}
                eq.variants.inspect_variant(conn, stage, schema, tables, report)
                eq.variants.inspect_empty_object_categories(cur)
                report["physical_rows"] = runner.construction.table_counts(conn, tables)
                if report["physical_rows"] != expected:
                    raise ValueError(f"{schema}: exact physical cardinalities differ.")
                cur.execute("SELECT TABLE_NAME,DATA_LENGTH,INDEX_LENGTH,DATA_FREE FROM information_schema.TABLES "
                            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")
                report["allocation"] = [dict(table=name, data_bytes=data, secondary_bytes=index,
                                             combined_bytes=data+index, internal_free_bytes=free)
                                        for name, data, index, free in cur.fetchall()]
                if native_json and stage == "s0":
                    cur.execute("SET SESSION max_execution_time=900000")
                    cur.execute("SELECT SUM(JSON_STORAGE_SIZE(`lines`)) FROM nested_orders")
                    report["native_json_bytes"] = int(cur.fetchone()[0])
                cur.execute("SHOW GRANTS")
                quote = chr(96)
                suffix = f" ON {quote}{schema}{quote}.{quote}{eq.m2.VIEW}{quote} TO {quote}{o.ACCOUNT}{quote}@{quote}127.0.0.1{quote}"
                report["q15_rights"] = sorted({part.strip() for (grant,) in cur.fetchall() if grant.endswith(suffix)
                                               for part in grant[6:-len(suffix)].split(",")})
                if not {"CREATE VIEW", "DROP"} <= set(report["q15_rights"]):
                    raise ValueError(f"{schema}: Q15 lifecycle privileges differ.")
                report.update(scale=scale, stage=stage, schema=schema, session=[mode, isolation, precision, optimizer],
                              server=dict(version=version, innodb_buffer_pool_bytes=pool,
                                          tmp_table_size_bytes=tmp, temptable_max_ram_bytes=temptable))
                try:
                    yield report
                finally:
                    if lock:
                        eq.variants.inspect_variant(conn, stage, schema, tables, {})
                        eq.variants.inspect_empty_object_categories(cur)
                        cur.execute("SELECT IS_FREE_LOCK(%s)", (names[-1],))
                        if cur.fetchone() != (1,):
                            raise ValueError("Q15 advisory lock is still held.")
            finally:
                for name in held:
                    cur.execute("SELECT RELEASE_LOCK(%s)", (name,))
                    if cur.fetchone() != (1,):
                        raise ValueError(f"{schema}: formal operation lock release was not acknowledged.")


def observation(bound, commit, kind, identity, stage, number, repetition=None):
    record = dict(experiment_id=identity, experiment=kind, scale=bound["scale"], implementation_commit=commit,
                  schema=TARGETS[bound["scale"]][stage], source_manifest_sha256=bound["manifest"],
                  sql_sha256=bound["provenance"][str(number)][stage]["sql_sha256"],
                  parameter_sha256=bound["provenance"][str(number)][stage]["parameter_sha256"],
                  optimizer_condition="derived_merge=off" if kind == "sensitivity" else "default",
                  units={"elapsed":"nanoseconds", "resources":"bytes"})
    if repetition is not None:
        record["repetition"] = repetition
    if kind != "throughput":
        record["worker"] = 0
    return record


def latency_summary(path):
    groups = {}
    for event in map(json.loads, path.read_text(encoding="utf8").splitlines()):
        if event.get("phase") == "measured":
            groups.setdefault((event["stage"], event["query"]), []).append(event)
    summary = {}
    for (stage, number), events in groups.items():
        times = [e["fetch_latency_ns"] for e in events if e["status"] == "PASS"]
        summary[f"{stage}-q{number:02}"] = dict(attempts=len(events), outcomes=dict(Counter(e["status"] for e in events)),
                                                completion_rate=len(times)/len(events),
                                                median_ns=median(times) if times else None,
                                                min_ns=min(times) if times else None, max_ns=max(times) if times else None)
    for key, value in summary.items():
        reference = summary.get("s2" + key[2:], {}).get("median_ns")
        value["speedup_vs_s2"] = reference/value["median_ns"] if reference and value["median_ns"] else None
    return summary


def throughput_comparison(windows):
    """Compare like-scale, like-schema, completed windows by worker count."""
    groups = {}
    for window in windows:
        if window["status"] == "COMPLETE":
            key = (window["scale"], window["stage"], window["workers"])
            groups.setdefault(key, []).append(window["success_per_second"])
    summary = {}
    for (scale, stage, workers), samples in groups.items():
        rate = median(samples)
        serial = groups.get((scale, stage, 1))
        factor = rate/median(serial) if serial and median(serial)>0 else None
        summary[f"{scale}/{stage}/{workers}"] = dict(windows=len(samples), median_success_per_second=rate,
                                                    speedup=factor, efficiency=factor/workers if factor is not None else None)
    return summary


def resources(floor):
    sample = runner.check_resources()
    if sample["free_disk"] < floor*plan.GIB or sample["available_memory"] < 8*plan.GIB:
        raise ValueError("Phase start disk or memory floor not met.")


def measure(args, bound, directory):
    require_live(args.kind, args.scale, args.stage, args.schema, args.workers, set(args.approve))
    resources(START_GIB[args.kind])
    schedule = design(args.kind, args.workers)[args.scale]
    path = directory / "raw.jsonl"
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    stages = [args.stage] if args.kind == "throughput" else STAGES
    with ExitStack() as stack:
        audit = {s: stack.enter_context(audited(args.scale, s, TARGETS[args.scale][s],
                                               bound["counts"][s], lock=True)) for s in stages}
        defaults = audit[stages[0]]["session"]
        if any(item["session"] != defaults or item["server"] != audit[stages[0]]["server"] for item in audit.values()):
            raise ValueError("Targets do not share the common database and session configuration.")
        eq.write_json(directory/"run.json", {"commit":commit, "manifest":bound["manifest"], "audit":audit,
                                             "schedule":schedule, "qualification":bound["provenance"]})
        if args.kind == "throughput":
            windows = []
            for block in schedule["schedule"]:
                rp = block["repetition"]
                resources(START_GIB["throughput"])
                def context(stage, number):
                    return observation(bound, commit, args.kind, directory.name, stage, number, rp)

                result = runner.throughput(args.stage, block["worker_orders"], bound["queries"], bound["results"],
                                           defaults, path, scale=args.scale, context=context)
                result.update(repetition=rp, workers=args.workers, stage=args.stage, scale=args.scale)
                eq.write_json(directory/f"window-{rp}.json", result)
                windows.append(result)
                if result["status"] != "COMPLETE":
                    raise ValueError("Throughput window aborted. Raw evidence retained.")
            eq.write_json(directory/"summary.json", throughput_comparison(windows))
        else:
            def context(stage, number):
                return observation(bound, commit, args.kind, directory.name, stage, number)

            runner.latency(schedule, bound["queries"], bound["results"], defaults, path, scale=args.scale, context=context)
            eq.write_json(directory/"summary.json", latency_summary(path))
    eq.write_json(directory/"cleanup.json", {"status":"PASS","scope":args.kind,"scale":args.scale})


def prepare(operation, directory, approvals=()):
    output = {}
    if operation == "storage" and (not FORMAL_GATE_OPEN or "storage" not in approvals):
        raise ValueError("Final storage collection remains disabled pending approval.")
    if operation != "prepare":
        resources(34)
    for scale in TARGETS:
        bound = bind(scale)
        output[scale] = {key: bound[key] for key in ("manifest","counts","content","provenance","complexity","plans","redundancy")}
        if operation != "prepare":
            output[scale]["storage"] = {}
            for stage, schema in TARGETS[scale].items():
                with audited(scale, stage, schema, bound["counts"][stage], lock=operation=="storage",
                             native_json=operation=="storage") as report:
                    output[scale]["storage"][stage] = report
                    if "native_json_bytes" in report:
                        nested = output[scale]["redundancy"][stage]
                        nested.update(native_json_bytes=report["native_json_bytes"],
                                      native_minus_serialized_bytes=report["native_json_bytes"]-nested["serialized_json_bytes"])
    if operation != "prepare":
        consolidate_storage(output)
    eq.write_json(directory/"readiness.json", {"operation":operation, "scales":output,
                  "designs":{"latency":design("latency"),"throughput":{n:design("throughput",n) for n in (1,4)},
                             "sensitivity":design("sensitivity")}})


def consolidate_storage(output):
    totals = {}
    for scale, records in output.items():
        totals[scale] = {stage: sum(t["combined_bytes"] for t in item["allocation"])
                         for stage,item in records["storage"].items()}
        for stage, item in records["storage"].items():
            rows = item["allocation"]
            amount = totals[scale][stage]
            item.update(data_bytes=sum(t["data_bytes"] for t in rows),
                        secondary_bytes=sum(t["secondary_bytes"] for t in rows), combined_bytes=amount,
                        relative_to_s2=amount/totals[scale]["s2"],
                        change_from_previous_stage_bytes=(None if stage=="s0" else
                            amount-totals[scale]["s0" if stage=="s1" else "s1"]))
    for stage, item in output["1"]["storage"].items():
        item["growth_vs_sf001"] = totals["1"][stage]/totals["0.01"][stage]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("prepare", "inspect", "storage", "measure"))
    parser.add_argument("--kind", choices=START_GIB)
    parser.add_argument("--scale")
    parser.add_argument("--stage", choices=STAGES)
    parser.add_argument("--schema")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--approve", action="append", default=[])
    args = parser.parse_args()
    try:
        if args.operation == "measure":
            require_live(args.kind,args.scale,args.stage,args.schema,args.workers,set(args.approve))
        elif any((args.kind, args.scale, args.stage, args.schema, args.workers != 1)):
            raise ValueError("Readiness and metadata operations use the fixed two-scale inventory.")
        if args.operation == "storage" and (not FORMAL_GATE_OPEN or "storage" not in args.approve):
            raise ValueError("Final storage collection remains disabled pending approval.")
        directory = plan.ROOT / f"two-scale-{args.operation}-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}"
        directory.mkdir(parents=True)
        try:
            if args.operation == "measure":
                measure(args, bind(args.scale), directory)
            else:
                prepare(args.operation, directory, args.approve)
        except (ValueError, KeyError, OSError, o.mysql.connector.Error, KeyboardInterrupt) as error:
            eq.write_json(directory/"failure.json", {"status":"FAIL","error":o.error_summary(error)})
            raise
    except (ValueError, KeyError, OSError, o.mysql.connector.Error) as error:
        parser.exit(1, f"[FAIL] {o.error_summary(error)}\n")
    print(f"[PASS] {directory}")


if __name__ == "__main__":
    main()
