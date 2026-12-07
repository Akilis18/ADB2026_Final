"""Collect M5-C allocation, representation and nonexecuting plan evidence."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess

if __package__:
    from . import tpch_formal_experiments as formal
else:
    import tpch_formal_experiments as formal

o, eq, runner = formal.o, formal.eq, formal.runner
ROOT = o.ROOT
M5C_GATE_OPEN = False
M5B = "aff7c5d02fcc71852b69efc18b804c590104d4a6"
EXPECTED_MISSING = {("0.01", stage, "15") for stage in formal.STAGES}
SF1_DEFAULT_STANDALONE = Path("build/m4/20261206T102115219257Z")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def json_representation(cur, expected_docs, expected_lines, serialized):
    cur.execute("SELECT COUNT(*), SUM(JSON_LENGTH(`lines`)), SUM(JSON_STORAGE_SIZE(`lines`)), "
                "MIN(JSON_STORAGE_SIZE(`lines`)), MAX(JSON_STORAGE_SIZE(`lines`)), "
                "MIN(JSON_LENGTH(`lines`)), MAX(JSON_LENGTH(`lines`)) FROM nested_orders")
    docs, lines, native, low, high, min_lines, max_lines = map(int, cur.fetchone())
    if (docs, lines) != (expected_docs, expected_lines) or not serialized or o.warning_codes(cur):
        raise ValueError("Native JSON population or diagnostics differ from accepted evidence.")
    return dict(documents=docs, represented_lines=lines, serialized_bytes=serialized, native_bytes=native,
                difference_bytes=native-serialized, overhead_pct=100*(native-serialized)/serialized,
                native_min_document_bytes=low, native_max_document_bytes=high, native_mean_document_bytes=native/docs,
                minimum_lines_per_document=min_lines, maximum_lines_per_document=max_lines, mean_lines_per_document=lines/docs)


def storage_metrics(output):
    formal.consolidate_storage(output)
    for scale, records in output.items():
        rows = sum(item["rows"] for item in records["content"].values())
        storage = records["storage"]
        for item in storage.values():
            total = item["combined_bytes"]
            item.update(data_pct=100*item["data_bytes"]/total, secondary_pct=100*item["secondary_bytes"]/total,
                        allocation_per_reconstructed_record_bytes=total/rows,
                        internal_free_bytes=sum(t["internal_free_bytes"] for t in item["allocation"]),
                        base_tables=len(item["allocation"]))
        records["relative_storage"] = {
            f"{before}_to_{after}_pct": 100*(storage[after]["combined_bytes"]/storage[before]["combined_bytes"]-1)
            for before, after in (("s0","s1"), ("s1","s2"), ("s0","s2"))
        }
        records["ranking"] = sorted(storage, key=lambda stage: storage[stage]["combined_bytes"])


def structural_summaries(structure):
    summary = {}
    for stage in formal.STAGES:
        rows = [item[stage] for item in structure.values()]
        summary[stage] = {"distinct_base_relations": sum(len(row["distinct_base_tables"]) for row in rows)}
        summary[stage].update({key:sum(row[key] for row in rows) for key,value in rows[0].items() if isinstance(value,int)})
    return summary


def physical_summary(raw):
    result = eq.describe_plan(raw)
    access, costs = [], []

    def walk(node, path):
        if isinstance(node, list):
            for i, item in enumerate(node):
                walk(item, f"{path}/{i}")
        elif isinstance(node, dict):
            if "table_name" in node:
                keys = ("table_name","access_type","key","possible_keys","rows_examined_per_scan",
                        "rows_produced_per_join","filtered","using_join_buffer","table_function","using_index")
                access.append(dict(path=path, **{k:node[k] for k in keys if k in node}))
            if "cost_info" in node:
                costs.append(dict(path=path, **node["cost_info"]))
            for key, value in node.items():
                walk(value, f"{path}/{key}")

    walk(raw, "")
    result.update(accesses=access, costs=costs)
    return result


def retained_plan_path(scale, stage, query):
    baseline, q15, *_ = formal.REPORTS[scale]
    if (scale, stage, query) in EXPECTED_MISSING:
        raise ValueError("Pilot Q15 needs a new nonexecuting capture.")
    if scale == "1" and stage == "s0" and query in ("17","20"):
        directory = SF1_DEFAULT_STANDALONE
    else:
        directory = Path("build/m4") / (q15 if query == "15" else baseline)
    return directory / stage / f"q{int(query):02}" / "explain.json"


def retained(scale, bound, inventory):
    plans = {}
    for query, stages in bound["provenance"].items():
        for stage, binding in stages.items():
            if (scale, stage, query) in EXPECTED_MISSING:
                continue
            path = retained_plan_path(scale, stage, query)
            raw = formal.accepted_artifact(path, inventory)
            if eq.describe_plan(raw) != bound["plans"][query][stage]:
                raise ValueError(f"Retained default plan differs from its accepted summary: {path}.")
            plans[f"{stage}-q{int(query):02}"] = plan_record(scale, stage, query, binding, raw, str(path.as_posix()),
                                                           inventory[path.as_posix()])
    return plans


def plan_record(scale, stage, query, binding, raw, path, fingerprint, **extra):
    return dict(scale=scale, schema=formal.TARGETS[scale][stage], stage=stage, query=int(query),
                sql_sha256=binding["sql_sha256"], parameter_sha256=binding["parameter_sha256"],
                optimizer="default", default_execution_status=binding["default_status"],
                path=path, plan_sha256=fingerprint, **physical_summary(raw), **extra)


def new_q15_plan(stage, bound, audit, directory):
    scale, number = "0.01", 15
    schema = formal.TARGETS[scale][stage]
    formal.target(scale, stage, schema)
    if set(audit["q15_rights"]) != {"CREATE VIEW", "DROP", "SHOW VIEW"}:
        raise ValueError(f"{schema} requires exact CREATE VIEW, DROP and SHOW VIEW on the approved Q15 object.")
    query = bound["queries"][number][stage]
    detail = {"warnings": []}
    with runner.worker(schema, condition="primary", session_manifest=audit["session"], scale=scale) as (conn, ident):
        with closing(conn.cursor(buffered=True)) as cur:
            with runner.view_lifecycle(cur, query, schema, detail):
                cur.execute("SELECT IS_USED_LOCK(%s)=CONNECTION_ID()", (schema+":m5:q15",))
                if cur.fetchone() != (1,):
                    raise ValueError("The Q15 lifecycle session does not own its lock.")
                cur.execute("EXPLAIN FORMAT=JSON " + query.select)
                raw = json.loads(cur.fetchone()[0])
                notes = cur.warnings or []
                if any(level != "Note" or code != 1003 for level, code, _ in notes):
                    raise ValueError(f"Unexpected Q15 EXPLAIN diagnostics: {[(level,code) for level,code,_ in notes]}.")
    if detail["warnings"] or not all(detail.get(key) for key in ("view_created","view_removed","view_lock_released")):
        raise ValueError(f"Q15 lifecycle or cleanup failed on {schema}.")
    path = directory / f"sf001-{stage}-q15-explain.json"
    eq.write_json(path, raw)
    return plan_record(scale, stage, str(number), bound["provenance"]["15"][stage], raw,
                       path.relative_to(ROOT).as_posix(), digest(path), optimizer_switch=audit["session"][3],
                       diagnostics=notes, lifecycle={k:detail[k] for k in ("view_created","view_removed","view_lock_released")},
                       lock_owner_verified=True, captured_utc=utc())


def compare_plans(output):
    rows = []
    for key, first in sorted(output["0.01"]["default_plans"].items()):
        second = output["1"]["default_plans"][key]
        rows.append(dict(stage=first["stage"], query=first["query"],
                         access_001=[(a.get("table_name"), a.get("access_type"), a.get("key"),
                                      a.get("rows_examined_per_scan")) for a in first["accesses"]],
                         access_1=[(a.get("table_name"), a.get("access_type"), a.get("key"),
                                    a.get("rows_examined_per_scan")) for a in second["accesses"]],
                         features_001=first["features"], features_1=second["features"]))
    return rows


def plot_ready(result):
    storage, relative, redundancy, payload, native, structure = ([] for _ in range(6))
    for scale, records in result["scales"].items():
        for stage, metric in records["storage"].items():
            identity = dict(scale=scale, stage=stage)
            storage.append(dict(**identity, data_bytes=metric["data_bytes"], secondary_bytes=metric["secondary_bytes"]))
            logical = records["redundancy"][stage]
            redundancy.append(dict(**identity, excess_headers=logical["excess_headers"],
                                   redundant_nonkey_values=logical["redundant_nonkey_values"]))
            payload.append(dict(**identity, redundant_payload_bytes=logical["redundant_payload_bytes"]))
        for change, value in records["relative_storage"].items():
            relative.append(dict(scale=scale, comparison=change, pct=value))
        native.append(dict(scale=scale, **records["native_json"]))
    for query, stages in result["scales"]["1"]["complexity"].items():
        structure.extend(dict(query=int(query), stage=stage, **metrics) for stage, metrics in stages.items())
    return dict(storage_breakdown=storage, relative_storage=relative, logical_redundancy=redundancy,
                redundant_payload=payload, native_json=native, structural_complexity=structure,
                physical_plan_differences=result["cross_scale_plans"])


def collect(directory):
    inventory = formal.pinned(ROOT/formal.ARCHIVE, formal.ARCHIVE_SHA256)
    started = utc()
    resources_before = runner.check_resources()
    formal.resources(34)
    output = {}
    common = None
    for scale in formal.TARGETS:
        bound = formal.bind(scale)
        records = {k:bound[k] for k in ("manifest","content","counts","provenance","complexity","redundancy")}
        records.update(storage={}, default_plans=retained(scale, bound, inventory))
        for stage, schema in formal.TARGETS[scale].items():
            formal.resources(34)
            with formal.audited(scale, stage, schema, bound["counts"][stage], lock=True) as audit:
                current = (audit["server"],audit["session"])
                if common is not None and current != common:
                    raise ValueError("Server or session configuration differs across the targets.")
                common = current
                if set(audit["q15_rights"]) != {"CREATE VIEW","DROP","SHOW VIEW"}:
                    raise ValueError(f"{schema}: missing an exact approved Q15 grant.")
                audit["snapshot_utc"] = utc()
                records["storage"][stage] = audit
                if stage == "s0":
                    with closing(o.mysql.connector.connect(**o.connection_config(schema=schema))) as db:
                        db.start_transaction(readonly=True)
                        with closing(db.cursor(buffered=True)) as cur:
                            cur.execute("SET SESSION max_execution_time=900000")
                            records["native_json"] = json_representation(
                                cur,bound["counts"]["s0"]["nested_orders"],bound["counts"]["s2"]["lineitem"],
                                records["redundancy"]["s0"]["serialized_json_bytes"])
                if scale == "0.01":
                    records["default_plans"][f"{stage}-q15"] = new_q15_plan(stage,bound,audit,directory)
            with formal.audited(scale, stage, schema, bound["counts"][stage]):
                audit["independent_cleanup_checked"] = True
        if len(records["default_plans"]) != 66:
            raise ValueError(f"Scale {scale}: default plan inventory incomplete.")
        output[scale] = records
    formal.resources(34)
    if output["0.01"]["complexity"] != output["1"]["complexity"]:
        raise ValueError("Scale-specific structural vectors differ and need review.")
    storage_metrics(output)
    adjusted = {}
    retry = Path("build/m4") / formal.REPORTS["1"][2]
    for query in (17,20):
        path = retry / f"q{query:02}" / "explain.json"
        raw = formal.accepted_artifact(path, inventory)
        adjusted[str(query)] = dict(optimizer="qualification-only-derived_merge=off", scale="1", stage="s0",
                                    path=path.as_posix(), sha256=inventory[path.as_posix()], **physical_summary(raw))
    return dict(status="PASS", started_utc=started, completed_utc=utc(), accepted_commit=M5B,
                collector_sha256=digest(Path(__file__)), preflight_resources=resources_before,
                final_resources=runner.check_resources(), scales=output,
                structural_summary=structural_summaries(output["1"]["complexity"]),
                cross_scale_plans=compare_plans(output), qualification_only_plans=adjusted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-m5c", action="store_true")
    args = parser.parse_args()
    if not args.approved_m5c or not M5C_GATE_OPEN:
        parser.exit(1, "[FAIL] M5-C collection requires its explicit execution gate.\n")
    head = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    if head != M5B:
        parser.exit(1, "[FAIL] M5-C collection requires the accepted M5-B baseline.\n")
    directory = runner.plan.ROOT / f"m5c-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}"
    directory.mkdir(parents=True)
    print(directory, flush=True)
    try:
        result = collect(directory)
        eq.write_json(directory/"results.json",result)
        eq.write_json(directory/"plot-ready.json",plot_ready(result))
    except (OSError, ValueError, KeyError, o.mysql.connector.Error, KeyboardInterrupt) as error:
        eq.write_json(directory/"failure.json", {"error":o.error_summary(error),"status":"FAIL"})
        raise
    print("[PASS] M5-C collection")


if __name__ == "__main__":
    main()
