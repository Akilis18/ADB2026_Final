"""Run only the approved D0 matched latency feasibility block."""

import argparse
from contextlib import ExitStack, closing
from datetime import datetime, timezone
from pathlib import Path
from random import Random
import subprocess
from threading import Lock
from time import perf_counter_ns

if __package__:
    from . import tpch_formal_experiments as formal
else:
    import tpch_formal_experiments as formal

runner, o, eq = formal.runner, formal.o, formal.eq
BASELINE = "d910894b7032c930c4f8123d3d930707d69f0fc0"
D0_GATE_OPEN = False
QUERIES = (6, 15, 17, 20)
PROVENANCE = {
    "results.json": "3d6e39b124a788d203db6488ac51a3f1b1489cb4984e6423a16b102537d464ca",
    "plot-ready.json": "2998160be8876c0be075b7d93a31e107ce55d0b3fa46fe766fba5422972d2105",
}


def schedule():
    rng = Random(runner.plan.SEED)
    queries, stages = list(QUERIES), list(formal.STAGES)
    rng.shuffle(queries)
    rng.shuffle(stages)
    attempts = []
    for index, number in enumerate(queries):
        scales = tuple(formal.TARGETS)
        if index % 2:
            scales = scales[::-1]
        for scale_index, scale in enumerate(scales):
            offset = (index+scale_index) % len(stages)
            for stage in stages[offset:] + stages[:offset]:
                attempts.append(dict(scale=scale, stage=stage, query=number, sequence=len(attempts)+1))
    return attempts


def require_execution(approved, head):
    if not approved or not D0_GATE_OPEN or head != BASELINE or runner.TIMEOUT != 900_000:
        raise ValueError("D0 requires the accepted baseline, explicit gate and common 900-second timeout.")


def check_c_evidence():
    directory = runner.plan.ROOT / "m5c-20261207T002201425936Z"
    evidence = {name:formal.pinned(directory/name, fingerprint) for name,fingerprint in PROVENANCE.items()}
    if evidence["results.json"]["status"] != "PASS":
        raise ValueError("Accepted M5-C results are unavailable.")
    for record in evidence["results.json"]["scales"].values():
        if len(record["default_plans"]) != 66:
            raise ValueError("Accepted default-plan evidence is incomplete.")
        for item in record["default_plans"].values():
            runner.construction.read_bound(formal.ROOT/item["path"], item["plan_sha256"])
    return evidence["results.json"]["scales"]


def worker_is_idle(observer, number, schema):
    observer.execute("SELECT USER,DB,COMMAND FROM performance_schema.processlist WHERE ID=%s",(number,))
    return observer.fetchone() == (o.ACCOUNT, schema, "Sleep")


def run(directory, bound, implementation):
    attempts, path = schedule(), directory/"attempts.jsonl"
    active, event_lock = runner.ActiveSelects(), Lock()
    formal.resources(formal.START_GIB["latency"])
    results = []
    started = perf_counter_ns()
    with ExitStack() as stack:
        audits = {}
        for scale, data in bound.items():
            for stage, schema in formal.TARGETS[scale].items():
                audits[(scale,stage)] = stack.enter_context(formal.audited(
                    scale,stage,schema,data["counts"][stage],lock=True))
        defaults = audits[("0.01","s0")]["session"]
        server = audits[("0.01","s0")]["server"]
        if any(a["session"] != defaults or a["server"] != server or
               set(a["q15_rights"]) != {"CREATE VIEW","DROP","SHOW VIEW"} for a in audits.values()):
            raise ValueError("Defaults, server configuration or exact Q15 grants differ across groups.")
        formal.resources(formal.START_GIB["latency"])
        eq.write_json(directory/"run.json",dict(baseline=BASELINE, implementation_sha256=implementation,
                     experiment="d0-latency-feasibility", timeout_ms=runner.TIMEOUT,
                     started_utc=datetime.now(timezone.utc).isoformat(), warmups=0, attempts=attempts,
                     source_manifests={s:b["manifest"] for s,b in bound.items()}, q15_required=True,
                     preflight={f"{s}/{v}":a for (s,v),a in audits.items()}, units={"elapsed":"ns","resources":"bytes"},
                     resources=runner.check_resources()))
        observer = stack.enter_context(closing(o.mysql.connector.connect(**o.connection_config())))
        cursor = stack.enter_context(closing(observer.cursor(buffered=True)))
        breached = stack.enter_context(runner.watch_resources(active,path,event_lock))
        for item in attempts:
            if breached.is_set():
                raise runner.ResourceStop("D0 resource watchdog stopped admission.")
            scale, stage, number = (item[k] for k in ("scale","stage","query"))
            b = bound[scale]
            schema = formal.TARGETS[scale][stage]
            detail = dict(item, **formal.observation(b,BASELINE,"d0-latency-feasibility",directory.name,stage,number),
                          phase="feasibility", observation_started_utc=datetime.now(timezone.utc).isoformat())
            with runner.worker(schema,condition="primary",session_manifest=defaults,scale=scale) as (conn, ident):
                result = runner.benchmark_attempt(conn,ident,schema,b["queries"][number][stage],active,number,
                                                  b["results"][str(number)][stage],detail)
                ready = not conn.unread_result and conn.is_connected()
                idle = ready and worker_is_idle(cursor,ident,schema)
                result["server_operation_ended"] = idle
                result["active_registry_empty"] = not active.active
                cleanup = (idle and not active.active and (number != 15 or all(
                    result.get(key) for key in ("view_created","view_removed","view_lock_released"))))
                result["cleanup_status"] = "PASS" if cleanup else "FAIL"
                result["correctness_status"] = ("PASS" if result["status"] == "PASS"
                                                else "FAIL" if result["status"] == "INCORRECT_RESULT" else "NOT RUN")
            cursor.execute("SELECT ID FROM performance_schema.processlist WHERE ID=%s",(ident,))
            if cursor.fetchone() is not None:
                result["cleanup_status"] = "FAIL"
            result["observation_completed_utc"] = datetime.now(timezone.utc).isoformat()
            runner.append_event(path,event_lock,result)
            results.append(result)
            print(f"{item['sequence']:02}/24 {scale} {stage} Q{number:02} {result['status']}",flush=True)
            if (breached.is_set() or result["cleanup_status"] != "PASS" or
                    result["status"] not in {"PASS","TIMEOUT"} or
                    (result["status"] == "TIMEOUT" and "3024" not in result.get("error",""))):
                raise ValueError("D0 attempt requires reconciliation. Inspect retained diagnostics.")
    for scale, data in bound.items():
        for stage, schema in formal.TARGETS[scale].items():
            with formal.audited(scale,stage,schema,data["counts"][stage]):
                pass
    eq.write_json(directory/"summary.json",dict(status="PASS", attempts=results,
                  wall_ns=perf_counter_ns()-started, independent_cleanup="PASS", final_resources=runner.check_resources()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-d0",action="store_true")
    args = parser.parse_args()
    head = subprocess.check_output(["git","rev-parse","HEAD"],cwd=formal.ROOT,text=True).strip()
    try:
        require_execution(args.approved_d0,head)
    except ValueError as error:
        parser.exit(1,f"[FAIL] {error}\n")
    directory = runner.plan.ROOT / f"d0-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}"
    directory.mkdir(parents=True)
    print(directory,flush=True)
    try:
        accepted = check_c_evidence()
        bound = {scale:formal.bind(scale) for scale in formal.TARGETS}
        if any(b["content"] != accepted[scale]["content"] or b["manifest"] != accepted[scale]["manifest"]
               for scale,b in bound.items()):
            raise ValueError("Accepted canonical or manifest binding changed.")
        run(directory,bound,o.describe_file(Path(__file__))["sha256"])
    except (ValueError,OSError,KeyError,o.mysql.connector.Error,KeyboardInterrupt) as error:
        eq.write_json(directory/"failure.json",dict(status="FAIL",error=o.error_summary(error)))
        raise


if __name__ == "__main__":
    main()
