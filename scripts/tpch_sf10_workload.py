"""SF 10 qualification, latency and throughput adapters with a closed live gate."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing, contextmanager
from datetime import date, datetime, timezone
from decimal import Decimal
from hashlib import sha256
from itertools import cycle
import json
from pathlib import Path
import re
from threading import Barrier, Event, Lock, Thread
from time import perf_counter_ns

if __package__:
    from . import tpch_experiment_plan as plan, tpch_sf10_construction as construction
    from . import tpch_query_equivalence as equivalence
else:
    import tpch_experiment_plan as plan
    import tpch_sf10_construction as construction
    import tpch_query_equivalence as equivalence

o = construction.original
TIMEOUT = 900_000
ROW_BUFFER_LIMIT = 250_000
QUALIFICATION_ROW_LIMIT = 750_000
LIVE_GATE_OPEN = False
NS = 10**9
START_GIB = {"qualification":50,"latency":45,"throughput":60,"sensitivity":50}


class ResourceStop(ValueError):
    pass


class LifecycleError(ValueError):
    pass


def require_run(kind, scale, stage, schema, workers, approvals):
    plan.require_target(scale, stage, schema)
    if kind not in START_GIB:
        raise ValueError("Unknown workload phase.")
    if workers not in (1,4,8) or (kind != "throughput" and workers != 1):
        raise ValueError("Invalid worker count.")
    if kind not in approvals or not LIVE_GATE_OPEN:
        raise ValueError("Live workload is disabled pending the approved execution gate.")
    if any(f"workers-{level}" not in approvals for level in (4,8) if workers >= level):
        raise ValueError("Higher concurrency requires each escalation to be approved.")


def verify_binding(manifest, digest, data, evidence, profile):
    raw = construction.read_bound(manifest, digest)
    plan.source_manifest(raw, digest)
    plan.verify_source_files(raw, data, manifest.parent)
    content = profile["content"]
    if (profile["manifest_sha256"], profile["operation"], profile["status"]) != (digest,"profile","PASS"):
        raise ValueError("The canonical source profile is not approved for this manifest.")
    if set(evidence) != set(plan.TARGETS):
        raise ValueError("Require all three pinned independent verification reports.")
    for stage, report in evidence.items():
        if ((report["stage"], report["schema"], report["operation"], report["status"]) !=
                (stage, plan.TARGETS[stage], "verify", "PASS")
                or report["manifest_sha256"] != digest or report["content"] != content
                or not report["lock"]["released"]
                or report["physical_rows"] != construction.stored_counts(stage, profile)):
            raise ValueError(f"{stage} lacks acceptable retained content evidence.")
    return json.loads(raw)


def prepare_queries(manifest, directory):
    queries = {}
    for number, item in sorted(manifest["queries"].items(), key=lambda pair:int(pair[0])):
        n = int(number)
        raw = (directory/f"q{n:02}.sql").read_text(encoding="ascii")
        base = equivalence.m2.adapt(raw, n)
        if n == 11 and not re.search(r"\*\s*0\.0000100000\b", base.select):
            raise ValueError("Q11 does not use the SF 10 seeded threshold.")
        queries[n] = {stage:equivalence.adapt(base,n,stage) for stage in plan.TARGETS}
    return queries


@contextmanager
def view_lifecycle(cur, query, schema, detail, clock=perf_counter_ns, *, verify_absence=None):
    if not query.create_view:
        yield
        return
    name = equivalence.m2.VIEW
    marker = f"{schema}:m5:q15"
    start = clock()
    cur.execute("SELECT GET_LOCK(%s,30)", (marker,))
    acquired = cur.fetchone() == (1,)
    detail["view_lock_wait_ns"] = clock()-start
    if not acquired:
        raise TimeoutError("Q15 lock wait timed out.")
    detail["view_lock_acquired"] = True
    owned = False
    try:
        cur.execute("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s",
                    (name,))
        if cur.fetchone() != (0,):
            raise LifecycleError("Unexpected Q15 object while holding the lifecycle lock.")
        if not query.create_view.upper().startswith("CREATE SQL SECURITY INVOKER VIEW "):
            raise LifecycleError("Q15 requires the accepted INVOKER definition.")
        start = clock()
        cur.execute(query.create_view)
        owned = detail["view_created"] = True
        detail["view_create_ns"] = clock()-start
        detail["warnings"].extend(o.warning_codes(cur))
        yield
    finally:
        try:
            if owned:
                start = clock()
                cur.execute(f"DROP VIEW {name}")
                detail["warnings"].extend(o.warning_codes(cur))
                cur.execute("SELECT COUNT(*) FROM information_schema.TABLES "
                            "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s", (name,))
                detail["view_removed"] = cur.fetchone() == (0,)
                detail["view_cleanup_ns"] = clock()-start
                if not detail["view_removed"]:
                    raise LifecycleError("Q15 absence could not be verified.")
                if verify_absence is not None:
                    verify_absence(detail)
        except o.mysql.connector.Error as error:
            raise LifecycleError("Q15 cleanup requires read-only reconciliation.") from error
        finally:
            try:
                cur.execute("SELECT RELEASE_LOCK(%s)", (marker,))
                detail["view_lock_released"] = cur.fetchone() == (1,)
            except o.mysql.connector.Error as error:
                raise LifecycleError("Q15 lock release requires read-only reconciliation.") from error
            if not detail["view_lock_released"]:
                raise LifecycleError("Q15 lock release could not be verified.")


def check_resources():
    free = construction.shutil.disk_usage(plan.ROOT).free
    memory = construction.capacity.host_memory()
    if free < 30*plan.GIB or memory < 4*plan.GIB:
        raise ResourceStop("Query resource stop floor breached.")
    return {"free_disk":free,"available_memory":memory}


class ActiveSelects:
    """Register owned, active SELECTs only, never Q15 DDL or lock statements."""

    def __init__(self):
        self.lock = Lock()
        self.active = {}

    @contextmanager
    def statement(self, connection_id, schema):
        with self.lock:
            self.active[connection_id] = schema
        try:
            yield
        finally:
            with self.lock:
                self.active.pop(connection_id, None)

    def cancel(self):
        with self.lock, closing(o.mysql.connector.connect(**o.connection_config())) as control:
            with closing(control.cursor(buffered=True)) as cur:
                for number, schema in self.active.items():
                    cur.execute("SELECT ID FROM performance_schema.processlist "
                                "WHERE ID=%s AND DB=%s AND USER=%s AND COMMAND='Query'",
                                (number,schema,o.ACCOUNT))
                    if cur.fetchone() == (number,):
                        cur.execute(f"KILL QUERY {int(number)}")


@contextmanager
def worker(schema, *, condition, session_manifest, scale="10"):
    targets = plan.TARGETS if scale == "10" else equivalence.targets_for(scale)
    if schema not in targets.values():
        raise ValueError("Worker target is outside the formal schema set.")
    config = o.connection_config(schema=schema)
    config["read_timeout"] = TIMEOUT//1000 + 60
    with closing(o.mysql.connector.connect(**config)) as conn:
        conn.autocommit = True
        with closing(conn.cursor(buffered=True)) as cur:
            cur.execute("SELECT DATABASE(),CURRENT_USER(),CONNECTION_ID(),@@session.sql_mode,"
                        "@@session.transaction_isolation,@@session.div_precision_increment,"
                        "@@session.foreign_key_checks,@@session.optimizer_switch")
            selected, user, ident, mode, iso, precision, fk, default = cur.fetchone()
            if (selected,user,fk)!=(schema,f"{o.ACCOUNT}@127.0.0.1",1) or not (
                    {"STRICT_TRANS_TABLES","STRICT_ALL_TABLES"} & set(mode.split(","))):
                raise ValueError("Unexpected workload target, account, SQL mode or FK enforcement.")
            if [mode,iso,precision,default] != session_manifest:
                raise ValueError("Worker settings differ from the approved common defaults.")
            cur.execute(f"SET SESSION max_execution_time={TIMEOUT}")
            cur.execute("SET SESSION lock_wait_timeout=30")
            cur.execute("SHOW GRANTS")
            suffix = f" ON `{schema}`.`{equivalence.m2.VIEW}` TO `{o.ACCOUNT}`@`127.0.0.1`"
            rights = {item.strip() for (grant,) in cur.fetchall() if grant.endswith(suffix)
                      for item in grant[6:-len(suffix)].split(",")}
            required = {"CREATE VIEW", "DROP", "SHOW VIEW"} if scale == "10" else {"CREATE VIEW", "DROP"}
            if not required <= rights:
                raise ValueError("Missing approved exact Q15 lifecycle or plan grant.")

            def get_optimizer():
                return default

            def set_optimizer(value):
                cur.execute("SET SESSION optimizer_switch=%s", (value,))

            if condition == "sensitivity":
                with plan.temporary_optimizer(get_optimizer,set_optimizer,"derived_merge=off"):
                    yield conn,ident
            else:
                yield conn,ident


def select_rows(conn, ident, schema, sql, active):
    rows = []
    with construction.capacity.streaming_cursor(conn) as cur:
        with active.statement(ident, schema):
            cur.execute(sql)
            names = list(cur.column_names)
            types = [equivalence.output_type(c[1]) for c in cur.description]
            for row in cur:
                if len(rows) == ROW_BUFFER_LIMIT:
                    raise ResourceStop("Result buffer row ceiling breached.")
                rows.append(row)
        warnings = o.warning_codes(cur)
    return (names, types, rows), warnings


def execute_query(conn, ident, schema, query, active, report, *, capture_plan=False, clock=perf_counter_ns,
                  verify_view_absence=None):
    report["warnings"] = []
    start = clock()
    try:
        with lifecycle_cursor(conn) as lifecycle:
            with view_lifecycle(lifecycle, query, schema, report, clock, verify_absence=verify_view_absence):
                if capture_plan:
                    try:
                        lifecycle.execute("EXPLAIN FORMAT=JSON "+query.select)
                        report["plan"] = json.loads(lifecycle.fetchone()[0])
                        report["plan_warnings"] = o.warning_codes(lifecycle)
                    except o.mysql.connector.Error as error:
                        report["plan_error"] = o.error_summary(error)
                execute_start = clock()
                result, warnings = select_rows(conn, ident, schema, query.select, active)
                report["fetch_latency_ns"] = clock()-execute_start
                report["warnings"].extend(warnings)
    finally:
        report["operation_ns"] = clock()-start
    if report["warnings"]:
        raise ValueError("Execution or lifecycle warnings.")
    return result


@contextmanager
def lifecycle_cursor(conn):
    cur = conn.cursor(buffered=True)
    try:
        yield cur
    finally:
        if not conn.unread_result:
            cur.close()


def qualification_case(conn, ident, schema, query, active, number, report):
    output = execute_query(conn,ident,schema,query,active,report,capture_plan=True)
    columns, types, rows = output
    equivalence.m2.inspect_result(number,columns,rows,None)
    full = None
    if number in equivalence.m2.ROW_LIMITS:
        unrestricted = re.sub(r"\nLIMIT \d+\Z","",query.select)
        if unrestricted == query.select:
            raise ValueError("Missing approved ordered LIMIT.")
        (_, _, full), warnings = select_rows(conn,ident,schema,unrestricted,active)
        if warnings or not equivalence.valid_limit(number,full,rows):
            raise ValueError("Ordered LIMIT check failed.")
    return {"columns":columns,"types":types,"rows":rows,"candidates":full}


def compare(number, reference, candidate):
    if reference["types"] != candidate["types"]:
        return "FAIL","Result metadata families differ."
    return equivalence.compare(number,(reference["columns"],reference["rows"],reference["candidates"]),
                               (candidate["columns"],candidate["rows"],candidate["candidates"]))


def read_rows(rows, types):
    converters = {"DATE":date.fromisoformat,"DECIMAL":Decimal}
    return [tuple(converters[k](v) if v is not None and k in converters else v
                  for k,v in zip(types,row,strict=True)) for row in rows]


def validate_timed(number, qualified, actual):
    cols, types, rows = actual
    if cols != qualified["columns"] or types != qualified["types"]:
        return False
    expected = read_rows(qualified["rows"],types)
    if equivalence.equivalent(number,expected,rows):
        return True
    candidates = qualified["candidates"]
    return candidates is not None and equivalence.valid_limit(number,read_rows(candidates,types),rows)


def benchmark_attempt(conn, ident, schema, query, active, number, qualified, detail, *, verify_view_absence=None):
    try:
        detail["resources"] = check_resources()
        result = execute_query(conn,ident,schema,query,active,detail,verify_view_absence=verify_view_absence)
        comparison_start = perf_counter_ns()
        detail.update(status="PASS" if validate_timed(number,qualified,result) else "INCORRECT_RESULT",
                      rows=len(result[2]),
                      result_sha256=equivalence.m2.inspect_result(number,result[0],result[2],None))
        detail["comparison_ns"] = perf_counter_ns()-comparison_start
    except ResourceStop as error:
        detail.update(status="RESOURCE_STOP", error=str(error))
    except TimeoutError as error:
        detail.update(status="TIMEOUT", error=str(error))
    except LifecycleError as error:
        detail.update(status="CLEANUP_ERROR", error=str(error))
    except o.mysql.connector.Error as error:
        detail.update(status="TIMEOUT" if error.errno==3024 else "INTERRUPTED" if error.errno==1317 else "SQL_ERROR",
                      error=o.error_summary(error))
    except ValueError as error:
        detail.update(status="ERROR", error=str(error))
    if detail["status"] != "PASS":
        detail.pop("fetch_latency_ns", None)
    return detail


def admit_phase(start, warm_end, end):
    return "warmup" if start < warm_end else "measured" if start < end else "closed"


def summarize_window(records, warm_end, end):
    measured = [r for r in records if warm_end <= r["admitted_ns"] < end]
    within = [r for r in measured if r["completed_ns"] < end]
    successful = [r for r in within if r["status"] == "PASS"]
    return {"admitted":len(measured),"completed_within":len(within),"successful_within":len(successful),
            "in_flight_at_start":sum(r["admitted_ns"]<warm_end<=r["completed_ns"] for r in records),
            "in_flight_at_end":sum(r["admitted_ns"]<end<=r["completed_ns"] for r in records),
            "admitted_mix":dict(Counter(r["query"] for r in measured)),
            "completed_mix":dict(Counter(r["query"] for r in within)),
            "successful_mix":dict(Counter(r["query"] for r in successful)),
            "measured_outcomes":dict(Counter(r["status"] for r in measured)),
            "late_completions":len(measured)-len(within),
            "completion_rate":len(within)/len(measured) if measured else None,
            "success_rate":len(successful)/len(measured) if measured else None,
            "worker_participation":dict(Counter(r.get("worker",0) for r in measured)),
            "success_per_second":len(successful)*NS/(end-warm_end)}


def append_event(path, lock, item):
    with lock, path.open("a",encoding="utf-8") as stream:
        stream.write(json.dumps(item,default=o.canonical,ensure_ascii=True)+"\n")


@contextmanager
def watch_resources(active, path, event_lock):
    breached, finished = Event(), Event()

    def run():
        while not finished.wait(5):
            try:
                sample = check_resources()
                append_event(path,event_lock,{"event":"resource_sample","monotonic_ns":perf_counter_ns(),**sample})
            except ResourceStop as error:
                breached.set()
                append_event(path,event_lock,{"event":"resource","status":"RESOURCE_STOP","error":str(error)})
                try:
                    active.cancel()
                except o.mysql.connector.Error as cancel_error:
                    append_event(path,event_lock,{"event":"resource","status":"CANCEL_ERROR",
                                                  "error":o.error_summary(cancel_error)})
                return

    watcher = Thread(target=run,daemon=True)
    watcher.start()
    try:
        yield breached
    finally:
        finished.set()
        watcher.join(timeout=10)


def throughput(stage, orders, queries, qualified, defaults, path, *, warm_seconds=300, measured_seconds=1800,
               scale="10", context=None):
    targets = plan.TARGETS if scale == "10" else equivalence.targets_for(scale)
    schema = targets[stage]
    stop = Event()
    finished = Event()
    active = ActiveSelects()
    event_lock = Lock()
    bounds = []
    group = Barrier(len(orders), action=lambda:bounds.append(perf_counter_ns()))

    def perform(i, order):
        records = []
        try:
            with worker(schema,condition="primary",session_manifest=defaults,scale=scale) as (conn,ident):
                group.wait(timeout=30)
                warm = bounds[0]+warm_seconds*NS
                end = warm+measured_seconds*NS
                for query in cycle(order):
                    admitted = perf_counter_ns()
                    phase = admit_phase(admitted,warm,end)
                    if phase=="closed" or stop.is_set():
                        break
                    d = {"worker":i,"stage":stage,"query":query,"phase":phase,
                         "attempt":len(records)+1,"admitted_ns":admitted}
                    if context:
                        d.update(context(stage, query))
                    benchmark_attempt(conn,ident,schema,queries[query][stage],active,query,
                                      qualified[str(query)][stage],d)
                    d["completed_ns"] = perf_counter_ns()
                    append_event(path,event_lock,d)
                    records.append(d)
                    if (d["status"] in {"RESOURCE_STOP","CLEANUP_ERROR","INCORRECT_RESULT"}
                            or conn.unread_result or not conn.is_connected()):
                        stop.set()
                        break
        except (Exception,KeyboardInterrupt) as error:
            stop.set()
            group.abort()
            append_event(path,event_lock,{"worker":i,"stage":stage,"status":"WORKER_ERROR",
                                          "error":o.error_summary(error) or type(error).__name__})
        return records

    def watchdog():
        while not finished.wait(5):
            try:
                sample = check_resources()
                append_event(path,event_lock,{"event":"resource_sample","monotonic_ns":perf_counter_ns(),**sample})
            except ResourceStop as error:
                stop.set()
                append_event(path,event_lock,{"stage":stage,"status":"RESOURCE_STOP","error":str(error)})
                try:
                    active.cancel()
                except o.mysql.connector.Error as cancel_error:
                    append_event(path,event_lock,{"stage":stage,"status":"CANCEL_ERROR","error":o.error_summary(cancel_error)})
                return

    watcher = Thread(target=watchdog,daemon=True)
    watcher.start()
    records = []
    try:
        with ThreadPoolExecutor(max_workers=len(orders)) as pool:
            jobs = [pool.submit(perform,i,order) for i,order in enumerate(orders)]
            try:
                for job in jobs:
                    records.extend(job.result())
            except KeyboardInterrupt:
                stop.set()
                group.abort()
                active.cancel()
                raise
    finally:
        finished.set()
        watcher.join(timeout=10)
    if not bounds:
        return {"status":"ABORTED","attempts":len(records)}
    warm = bounds[0]+warm_seconds*NS
    return {"status":"ABORTED" if stop.is_set() else "COMPLETE",
            **summarize_window(records,warm,warm+measured_seconds*NS)}


def latency(schedule, queries, qualified, defaults, path, *, scale="10", context=None):
    condition = "sensitivity" if schedule["experiment"] == "sensitivity" else "primary"
    targets = plan.TARGETS if scale == "10" else equivalence.targets_for(scale)
    warm = set()
    active = ActiveSelects()
    event_lock = Lock()
    with ExitStack() as stack:
        breached = stack.enter_context(watch_resources(active,path,event_lock))
        workers = {s:stack.enter_context(worker(schema,condition=condition,session_manifest=defaults,scale=scale))
                   for s,schema in targets.items()}
        for block in schedule["schedule"]:
            for n in block["worker_orders"][0]:
                for stage in block["schema_order"]:
                    conn,ident = workers[stage]
                    schema = targets[stage]
                    phases = ("warmup","measured") if (stage,n) not in warm else ("measured",)
                    for phase in phases:
                        d = {"stage":stage,"query":n,"phase":phase,"repetition":block["repetition"]}
                        if context:
                            d.update(context(stage, n))
                        if breached.is_set():
                            raise ResourceStop("Latency watchdog stopped admission.")
                        benchmark_attempt(conn,ident,schema,queries[n][stage],active,n,qualified[str(n)][stage],d)
                        if d["status"]=="INTERRUPTED" and breached.is_set():
                            d["status"]="RESOURCE_STOP"
                        append_event(path,event_lock,d)
                        if (d["status"] in {"CLEANUP_ERROR","RESOURCE_STOP","INCORRECT_RESULT"}
                                or conn.unread_result or not conn.is_connected()):
                            raise ValueError("Latency block stopped; inspect the retained attempts.")
                    warm.add((stage,n))


def sql_identity(query):
    return sha256(((query.create_view or "")+"\n"+query.select).encode("ascii")).hexdigest()


@contextmanager
def audited_target(stage, schema, expected_rows, report):
    with construction.session(stage,schema,report.setdefault("lock",{})) as db:
        tables = o.schema_tables() if stage=="s2" else construction.variants.definitions(
            stage,o.ROOT/"sql"/"variants"/stage/"schema.sql")
        construction.variants.inspect_variant(db,stage,schema,tables,report.setdefault("before",{}))
        if construction.table_counts(db,tables)!=expected_rows:
            raise ValueError(f"{stage} counts differ from pinned verification.")
        try:
            yield
        finally:
            try:
                construction.variants.inspect_variant(db,stage,schema,tables,report.setdefault("after",{}))
            except (ValueError,o.mysql.connector.Error) as error:
                report["inventory_error"] = o.error_summary(error)
                raise LifecycleError(f"{stage} final inventory requires read-only reconciliation.") from error


def qualification(queries, defaults, directory, retry_queries=()):
    output = {}
    retained = 0
    active = ActiveSelects()
    for stage in ("s2","s0","s1"):
        schema = plan.TARGETS[stage]
        with worker(schema,condition="primary",session_manifest=defaults) as (conn,ident):
            for number,by_stage in queries.items():
                check_resources()
                key = str(number)
                q = by_stage[stage]
                def attempt(condition):
                    detail = {"stage":stage,"query":number,"sql_sha256":sql_identity(q),
                              "condition":condition,"status":"FAIL"}
                    try:
                        result = qualification_case(conn,ident,schema,q,active,number,detail)
                        detail.update(status="PASS",result=result)
                        if stage!="s2":
                            reference = output.get(key,{}).get("s2")
                            detail["direct"],detail["comparison_reason"] = (
                                compare(number,reference,result) if reference else ("BLOCKED","No verified S2 result.")
                            )
                    except (TimeoutError,o.mysql.connector.Error) as error:
                        detail.update(status="TIMEOUT" if isinstance(error,TimeoutError) or
                                      getattr(error,"errno",None)==3024 else "SQL_ERROR",
                                      error=o.error_summary(error))
                    finally:
                        with (directory/f"{stage}-q{number:02}-{condition}.json").open("x",encoding="utf-8") as stream:
                            json.dump(detail,stream,default=o.canonical,indent=2)
                    return detail

                detail = attempt("default")
                if (stage=="s0" and detail["status"]=="TIMEOUT" and number in retry_queries
                        and not conn.unread_result and conn.is_connected()):
                    with closing(conn.cursor()) as setter:
                        def change(setting):
                            setter.execute("SET SESSION optimizer_switch=%s",(setting,))

                        with plan.temporary_optimizer(lambda:defaults[-1],change,"derived_merge=off"):
                            detail = attempt("qualification-only-retry")
                if detail["status"]=="PASS" and (stage=="s2" or detail["direct"]=="PASS"):
                    result = detail["result"]
                    retained += len(result["rows"]) + len(result["candidates"] or ())
                    if retained > QUALIFICATION_ROW_LIMIT:
                        raise ResourceStop("Combined qualification result ceiling breached; retain per-query artifacts.")
                    output.setdefault(key,{})[stage] = result
                if conn.unread_result or not conn.is_connected():
                    raise ValueError("Qualification connection requires read-only reconciliation.")
    return output


def execute(args, directory, report):
    verified = {stage:json.loads(construction.read_bound(Path(path),fp)) for stage,path,fp in args.verified}
    profile = json.loads(construction.read_bound(args.profile,args.profile_sha256))
    raw = verify_binding(args.manifest,args.manifest_sha256,args.data_directory,verified,profile)
    queries = prepare_queries(raw,args.manifest.parent)
    defaults = json.loads(construction.read_bound(args.defaults,args.defaults_sha256))
    report.update(session_configuration=defaults,source_manifest_sha256=args.manifest_sha256,
                  sql_sha256={n:{s:sql_identity(q) for s,q in by_stage.items()} for n,by_stage in queries.items()},
                  parameter_artifacts=raw["queries"],implementation=args.implementation,
                  timeout_ms=TIMEOUT,resource_policy={"stop_disk_bytes":30*plan.GIB,
                  "stop_memory_bytes":4*plan.GIB,"result_row_limit":ROW_BUFFER_LIMIT,
                  "qualification_retained_row_limit":QUALIFICATION_ROW_LIMIT})
    report["implementation_files"] = {Path(module.__file__).name:o.describe_file(Path(module.__file__))["sha256"]
                                      for module in (plan,construction,equivalence)}
    report["implementation_files"][Path(__file__).name] = o.describe_file(Path(__file__))["sha256"]
    report["resource_policy"].update(start_disk_bytes=START_GIB[args.kind]*plan.GIB,start_memory_bytes=8*plan.GIB)
    if (construction.shutil.disk_usage(directory).free < START_GIB[args.kind]*plan.GIB
            or construction.capacity.host_memory() < 8*plan.GIB):
        raise ResourceStop("The workload start floor for disk or memory is unmet.")
    with ExitStack() as stack:
        for stage,schema in plan.TARGETS.items():
            stack.enter_context(audited_target(stage,schema,verified[stage]["physical_rows"],
                                               report.setdefault("targets",{}).setdefault(stage,{})))
        if args.kind=="qualification":
            results = report["qualified"] = qualification(queries,defaults,directory,args.retry_query)
            if len(results)!=22 or any(set(v)!=set(plan.TARGETS) for v in results.values()):
                raise ValueError("The 66 executions and 44 strict comparisons did not all pass.")
            return
        prior = json.loads(construction.read_bound(args.qualification,args.qualification_sha256))
        if (prior["status"],prior["phase"],prior["source_manifest_sha256"],prior["sql_sha256"]) != (
                "PASS","qualification",args.manifest_sha256,{str(n):v for n,v in report["sql_sha256"].items()}):
            raise ValueError("Formal runs require matching successful SF 10 qualification.")
        block_plan = report["schedule"] = plan.plan(args.kind,args.repetitions,args.workers,args.seed,args.manifest_sha256)
        if args.kind in {"latency","sensitivity"}:
            latency(block_plan,queries,prior["qualified"],defaults,directory/"attempts.jsonl")
        else:
            report["windows"] = []
            for block in block_plan["schedule"]:
                for stage in block["schema_order"]:
                    window = throughput(stage,block["worker_orders"],queries,prior["qualified"],defaults,
                                        directory/f"{stage}-{block['repetition']}.jsonl")
                    report["windows"].append({"stage":stage,"repetition":block["repetition"],**window})
                    if window["status"]!="COMPLETE":
                        raise ValueError("Throughput run stopped; inspect retained window evidence.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind",required=True,choices=("qualification","latency","throughput","sensitivity"))
    parser.add_argument("--scale-factor",required=True)
    parser.add_argument("--stage",required=True,choices=plan.TARGETS)
    parser.add_argument("--schema",required=True)
    parser.add_argument("--approve",action="append",default=[])
    parser.add_argument("--workers",type=int,default=1)
    parser.add_argument("--repetitions",type=int,default=3)
    parser.add_argument("--seed",type=int,default=plan.SEED)
    parser.add_argument("--implementation",required=True)
    for field in ("manifest","data-directory","profile","defaults","qualification"):
        parser.add_argument("--"+field,type=Path)
    for field in ("manifest","profile","defaults","qualification"):
        parser.add_argument(f"--{field}-sha256")
    parser.add_argument("--verified",nargs=3,action="append",metavar=("STAGE","REPORT","SHA256"),default=[])
    parser.add_argument("--retry-query",type=int,choices=(17,20),action="append",default=[])
    args=parser.parse_args()
    try:
        require_run(args.kind,args.scale_factor,args.stage,args.schema,args.workers,set(args.approve))
        if args.retry_query and (args.kind!="qualification" or "qualification-retry" not in args.approve):
            raise ValueError("Retry setting is allowed only for separately approved S0 qualification timeouts.")
        if not all((args.manifest,args.manifest_sha256,args.data_directory,args.profile,
                    args.profile_sha256,args.defaults,args.defaults_sha256)):
            raise ValueError("Accepted source, canonical profile and default session fingerprints are required.")
        if args.kind!="qualification" and not all((args.qualification,args.qualification_sha256)):
            raise ValueError("Accepted qualification evidence and fingerprint are required.")
    except ValueError as error:
        parser.error(str(error))
    directory=plan.ROOT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+"-"+args.kind)
    directory.mkdir(parents=True)
    report={"phase":args.kind,"status":"FAIL"}
    try:
        execute(args,directory,report)
        report["status"]="PASS"
    except (Exception,KeyboardInterrupt) as error:
        report["error"]=o.error_summary(error) or type(error).__name__
    finally:
        with (directory/"report.json").open("x",encoding="utf-8") as stream:
            json.dump(report,stream,default=o.canonical,indent=2)
    print(f"[{report['status']}] {directory}")
    return int(report["status"]!="PASS")


if __name__=="__main__":
    raise SystemExit(main())
