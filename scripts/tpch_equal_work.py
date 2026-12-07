"""Prepare and guard formal equal-work analytical throughput."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import file_digest
import json
from pathlib import Path
import re
import sqlite3
from statistics import median
import subprocess
from threading import Barrier, Event, Lock
from time import perf_counter_ns
from uuid import uuid4

if __package__:
    from . import tpch_throughput_feasibility as feasibility
else:
    import tpch_throughput_feasibility as feasibility

safety, formal, runner, o = feasibility.safety, feasibility.formal, feasibility.runner, feasibility.o
BASELINE = "5ea9293edc05784cfaaa1e9adf6661ce09acb015"
ONE_CLIENT_GATE_OPEN = False
FOUR_CLIENT_GATE_OPEN = False
SEED = 1729
CYCLES = {"0.01":20, "1":1}
POLICY = dict(safety.POLICY, start_disk_gib=60, warmup="natural-no-dedicated-warmup",
              optimizer="default", measured_cycles_per_worker=CYCLES)
del POLICY["active_workers"], POLICY["operator_window_seconds"]
D2A_ARTIFACTS = {
    "journal.sqlite3":"080cb19375217a11a71a6ff9d31e87e729ad3c2f8bdfd5a9e623d4b0a94fef08",
    "feasibility-results.json":"8850a8d3170bfd518506d22bdc689caabd548318fa03e7843cd4d591308dca69",
    "plot-ready.json":"b6bece660c09b5bf2c7def0b501e8e7505e6d72c5b6eab9a8329b47357a89cfb",
}


def require_gate(clients, approved, escalation, implementation, head):
    enabled = {1:ONE_CLIENT_GATE_OPEN,4:FOUR_CLIENT_GATE_OPEN}
    if (not enabled.get(clients) or not approved or (clients==4 and not escalation)
            or not implementation or head!=implementation or runner.TIMEOUT!=900_000
            or safety.D1_GATE_OPEN or feasibility.D2A_GATE_OPEN or formal.FORMAL_GATE_OPEN):
        raise ValueError("Equal-work execution requires its exact approved scope, checkout, and dedicated gate.")


def schedule(clients):
    if clients not in (1,4):
        raise ValueError("Only the proposed one- and four-client designs can be prepared.")
    plan = runner.plan.plan("throughput",3,clients,seed=SEED)
    runs = []
    for scale, targets in formal.TARGETS.items():
        for block in plan["schedule"]:
            for stage in block["schema_order"]:
                ident = f"sf{scale}-c{clients}-r{block['repetition']}-{stage}"
                workers = []
                for worker, order in enumerate(block["worker_orders"]):
                    operations = [
                        dict(attempt_id=f"{ident}/w{worker}/c{cycle}/p{position:02}",worker=worker,
                             cycle=cycle,position=position,query=query)
                        for cycle in range(1,CYCLES[scale]+1) for position,query in enumerate(order,1)
                    ]
                    workers.append(dict(worker=worker,offset=worker*22//clients,operations=operations))
                runs.append(dict(run=ident,scale=scale,stage=stage,schema=targets[stage],clients=clients,
                                 repetition=block["repetition"],workers=workers,seed=SEED))
    return runs


def check_preserved_d2a():
    directory = runner.plan.ROOT/"d2a-feasibility"
    for name,expected in D2A_ARTIFACTS.items():
        with (directory/name).open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=expected:
                raise ValueError(f"Accepted D2a artifact changed: {name}.")


def proposed_manifest(clients, bindings, conditions, environment, implementation):
    runs = schedule(clients)
    return dict(experiment="formal-equal-work",clients=clients,policy=POLICY,implementation=implementation,
                schedule=runs,schedule_sha256=safety.digest(runs),bindings=bindings,conditions=conditions,
                initial_environment=environment,source_baseline=BASELINE)


def verify_manifest(manifest, clients, bindings, conditions, environment, head):
    fresh = proposed_manifest(clients,bindings,conditions,environment,head)
    if (any(manifest.get(k)!=v for k,v in fresh.items() if k!="initial_environment")
            or abs(manifest["initial_environment"]["boot_epoch"]-environment["boot_epoch"])>3):
        raise ValueError("Implementation, schedule, workload, server or policy differs from the approved manifest.")


def run_metrics(run, records, release, workers_finished, operational_start, teardown_end):
    offered = [op["attempt_id"] for worker in run["workers"] for op in worker["operations"]]
    observed = {r["attempt_id"]:r for r in records}
    if set(observed)!=set(offered) or len(records)!=len(offered):
        raise ValueError("A complete run requires one terminal outcome per offered operation.")
    if len(workers_finished)!=run["clients"] or min(workers_finished)<release:
        raise ValueError("Invalid worker completion boundary.")
    makespan = (max(workers_finished)-release)/runner.NS
    good = [r for r in records if r["status"]=="PASS" and r["correctness_status"]=="PASS"
            and r["cleanup_status"]=="PASS"]
    outcomes = Counter(r["status"] for r in records)
    latencies = {}
    for row in good:
        latencies.setdefault(row["query"],[]).append(row["fetch_latency_ns"])
    return dict(offered=len(offered),admitted=len(records),correct=len(good),timeouts=outcomes["TIMEOUT"],
                other_terminal_failures=len(records)-len(good)-outcomes["TIMEOUT"],unresolved=0,
                distinct_offered=len({op["query"] for w in run["workers"] for op in w["operations"]}),
                distinct_admitted=len({r["query"] for r in records}),distinct_terminal=len({r["query"] for r in records}),
                distinct_correct=len({r["query"] for r in good}),
                outcomes=dict(outcomes),worker_counts=dict(Counter(r["worker"] for r in records)),
                correct_by_worker=dict(Counter(r["worker"] for r in good)),
                success_latency_median_ns={str(query):median(values) for query,values in latencies.items()},
                makespan_seconds=makespan,
                total_operation_seconds=(teardown_end-operational_start)/runner.NS,
                successful_qps=len(good)/makespan,offered_qps=len(offered)/makespan,
                completion_rate=len(good)/len(offered),timeout_rate=outcomes["TIMEOUT"]/len(offered))


def run_summaries(completed):
    groups = {}
    for item in completed:
        run,metric = item["run"],item["metrics"]
        groups.setdefault((run["scale"],run["stage"],run["clients"]),[]).append(metric)
    result = {}
    for key, rows in groups.items():
        result[key] = {metric:dict(median=median(values),minimum=min(values),maximum=max(values))
                       for metric in ("successful_qps","offered_qps","makespan_seconds","completion_rate")
                       if (values:=[x[metric] for x in rows])}
        result[key]["query_latency"] = {
            str(query):median(values) for query in range(1,23)
            if (values:=[row["success_latency_median_ns"][str(query)] for row in rows
                         if str(query) in row["success_latency_median_ns"]])}
    for (scale,stage,clients), group in result.items():
        if clients==4 and (base:=result.get((scale,stage,1))):
            rate=base["successful_qps"]["median"]
            gain=group["successful_qps"]["median"]/rate if rate else None
            group.update(throughput_gain=gain,efficiency=gain/4 if gain is not None else None,
                         completion_rate_delta=group["completion_rate"]["median"]-base["completion_rate"]["median"],
                         makespan_ratio=group["makespan_seconds"]["median"]/base["makespan_seconds"]["median"],
                         query_latency_ratio={query:value/base["query_latency"][query]
                                              for query,value in group["query_latency"].items()
                                              if base["query_latency"].get(query)})
    return {"/".join(map(str,key)):v for key,v in result.items()}


def q15_absence_under_lock(observer, ident, schema, detail):
    observer.execute("SELECT IS_USED_LOCK(%s)",(schema+":m5:q15",))
    detail["independent_q15_lock_owner"] = observer.fetchone()==(ident,)
    observer.execute("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
                     (schema,formal.eq.m2.VIEW))
    detail["independent_q15_view_absent"] = observer.fetchone()==(0,)
    if not detail["independent_q15_lock_owner"] or not detail["independent_q15_view_absent"]:
        raise runner.LifecycleError("The exact Q15 owner or post-drop absence could not be verified.")


def perform(journal, segment, run, op, bound, conn, ident, observer, active):
    stage,schema,query = run["stage"],run["schema"],op["query"]
    aid = op["attempt_id"]
    detail = dict(op,run_id=run["run"],scale=run["scale"],stage=stage,schema=schema,connection_id=ident,
                  manifest=bound["manifest"],binding=bound["provenance"][str(query)][stage],
                  admitted_ns=perf_counter_ns(),timeout_ms=runner.TIMEOUT)
    journal.append("dispatch",segment,aid,**detail)
    def verify_view(record):
        q15_absence_under_lock(observer,ident,schema,record)

    runner.benchmark_attempt(conn,ident,schema,bound["queries"][query][stage],active,query,
                             bound["results"][str(query)][stage],detail,verify_view_absence=verify_view)
    detail["adapter_completed_ns"] = perf_counter_ns()
    code = re.search(r"MySQL error (\d+)\b",detail.get("error",""))
    detail["sql_error_code"] = int(code[1]) if code else None
    journal.append("observation",segment,aid,**detail)
    idle = conn.is_connected() and not conn.unread_result
    if detail["status"]!="PASS":
        idle = idle and safety.d0.worker_is_idle(observer,ident,schema)
    if query==15:
        idle = idle and all(detail.get(k) for k in ("view_lock_acquired","view_created","view_removed","view_lock_released",
                                                   "independent_q15_lock_owner","independent_q15_view_absent"))
    if not idle:
        journal.append("reconciliation_failure",segment,aid,**detail)
        raise ValueError("Operation, worker status or Q15 cleanup is unresolved.")
    detail.update(cleanup_status="PASS",correctness_status={"PASS":"PASS","INCORRECT_RESULT":"FAIL"}.get(
        detail["status"],"NOT RUN"),reconciled_ns=perf_counter_ns())
    journal.append("terminal",segment,aid,**detail)
    if not (detail["status"]=="PASS" or (detail["status"]=="TIMEOUT" and detail["sql_error_code"]==3024)):
        raise ValueError(f"Unexpected terminal outcome: {detail['status']}.")
    return detail


def measure(journal, segment, run, bound, conditions):
    formal.resources(POLICY["start_disk_gib"])
    active, stopped, timestamps = runner.ActiveSelects(),Event(),[]
    operational_start = perf_counter_ns()
    scale,stage,schema = (run[k] for k in ("scale","stage","schema"))
    journal.append("run_start",segment,run["run"],run=run,operational_start_ns=operational_start)

    def release():
        timestamps.append(perf_counter_ns())
        with closing(safety.Journal(journal.path)) as facts:
            facts.append("measurement_release",segment,run["run"],released_ns=timestamps[0])

    barrier = Barrier(run["clients"],action=release)

    def worker(worker_plan):
        identity = f"{run['run']}/w{worker_plan['worker']}"
        try:
            with closing(safety.Journal(journal.path)) as facts, \
                    closing(o.mysql.connector.connect(**o.connection_config(),read_timeout=2)) as db, \
                    closing(db.cursor(buffered=True)) as observer:
                with runner.worker(schema,condition="primary",session_manifest=conditions["session"],scale=scale) as (conn,ident):
                    facts.append("worker_ready",segment,identity,connection_id=ident)
                    barrier.wait(timeout=30)
                    records = []
                    for op in worker_plan["operations"]:
                        if stopped.is_set() or breached.is_set():
                            raise runner.ResourceStop("Further offered work stopped.")
                        records.append(perform(facts,segment,run,op,bound,conn,ident,observer,active))
                    finished = perf_counter_ns()
                    if not safety.d0.worker_is_idle(observer,ident,schema):
                        raise ValueError("Worker is not idle after its complete cycles.")
                    facts.append("worker_finished",segment,identity,connection_id=ident,finished_ns=finished)
                proof = {}
                if not safety.independently_absent(observer,ident,schema,0,proof):
                    facts.append("worker_cleanup_failure",segment,identity,connection_id=ident,proof=proof)
                    raise ValueError("Exact worker disappearance could not be verified.")
                facts.append("worker_closed",segment,identity,connection_id=ident,proof=proof)
            return records,finished
        except (Exception,KeyboardInterrupt):
            stopped.set()
            barrier.abort()
            raise

    with formal.audited(scale,stage,schema,bound["counts"][stage],lock=True) as audit, \
            runner.watch_resources(active,journal.path.parent/f"{run['run']}-resources.jsonl",Lock()) as breached:
        if audit["session"]!=conditions["session"] or any(conditions["server"].get(k)!=v for k,v in audit["server"].items()):
            raise ValueError("Locked target configuration differs.")
        with ThreadPoolExecutor(max_workers=run["clients"]) as pool:
            jobs = [pool.submit(worker,w) for w in run["workers"]]
            try:
                outcomes = [job.result() for job in jobs]
            except KeyboardInterrupt:
                stopped.set()
                barrier.abort()
                active.cancel()
                raise
        if breached.is_set() or active.active:
            raise ValueError("Resource or active operation state is unresolved.")
    with formal.audited(scale,stage,schema,bound["counts"][stage]):
        pass
    records = [record for observations,_ in outcomes for record in observations]
    summary = run_metrics(run,records,timestamps[0],[finished for _,finished in outcomes],
                          operational_start,perf_counter_ns())
    journal.append("run_terminal",segment,run["run"],run=run,metrics=summary,cleanup_status="PASS",
                   resources=runner.check_resources())


def prefix(runs, events):
    ordered = [run["run"] for run in runs]
    operations = {r["run"]:{a["attempt_id"] for w in r["workers"] for a in w["operations"]} for r in runs}
    completed, active, open_segment = [],None,None
    dispatched,observed,terminal = set(),set(),set()
    for index,(kind,segment,subject,body) in enumerate(events):
        if kind=="incident":
            raise ValueError("Incident requires manual review.")
        if kind=="segment_start":
            if open_segment is not None:
                raise ValueError("A segment is already active.")
            open_segment = segment
        elif segment!=open_segment:
            raise ValueError("Evidence outside the active segment.")
        elif kind=="run_start":
            if active is not None or len(completed)>=len(ordered) or subject!=ordered[len(completed)]:
                raise ValueError("Duplicate or out-of-order run.")
            active = subject
            dispatched,observed,terminal = set(),set(),set()
        elif kind in {"dispatch","observation","terminal"}:
            if active is None or subject not in operations[active]:
                raise ValueError("Operation is outside the approved run.")
            target = {"dispatch":dispatched,"observation":observed,"terminal":terminal}[kind]
            if (subject in target or (kind=="observation" and subject not in dispatched)
                    or (kind=="terminal" and (subject not in observed or body.get("cleanup_status")!="PASS"))):
                raise ValueError("Duplicate or unverified operation outcome.")
            target.add(subject)
        elif kind=="run_terminal":
            if (active is None or subject!=active or body.get("cleanup_status")!="PASS"
                    or dispatched!=observed or observed!=terminal or terminal!=operations[active]):
                raise ValueError("Incomplete offered-work run.")
            completed.append(subject)
            active = None
        elif kind=="segment_end":
            if (active is not None or body.get("remaining")!=ordered[len(completed):]
                    or body.get("journal_prefix_sha256")!=safety.digest(events[:index])):
                raise ValueError("Unsafe segment boundary.")
            open_segment = None
    if active is not None or open_segment is not None:
        raise ValueError("Incomplete run or segment requires manual review.")
    return len(completed)


def execute(directory, manifest, bound, environment, resume, max_runs):
    path = directory/"journal.sqlite3"
    if not resume:
        directory.mkdir(parents=True)
    with closing(safety.Journal(path,create=not resume)) as journal:
        identity = dict(manifest_sha256=safety.digest(manifest),path=str(path.resolve()))
        if not resume:
            journal.initialize(dict(identity,experiment=uuid4().hex,manifest=manifest))
        saved = journal.manifest()
        if any(saved[k]!=v for k,v in identity.items()) or saved["manifest"]!=manifest:
            raise ValueError("Existing journal has another immutable manifest or path.")
        runs, segment = manifest["schedule"],uuid4().hex
        with journal.db:
            journal.db.execute("BEGIN IMMEDIATE")
            offset = prefix(runs,journal.events())
            if offset==len(runs):
                raise ValueError("All approved runs are already complete.")
            journal.append("segment_start",segment,segment,environment=environment,offset=offset)
        try:
            admitted = runs[offset:offset+max_runs] if max_runs else runs[offset:]
            for index,run in enumerate(admitted,offset+1):
                measure(journal,segment,run,bound[run["scale"]],manifest["conditions"])
                if journal.pause_requested(segment):
                    break
            with journal.db:
                journal.db.execute("BEGIN IMMEDIATE")
                journal.append("segment_end",segment,segment,remaining=[r["run"] for r in runs[index:]],
                               journal_prefix_sha256=safety.digest(journal.events()))
        except (Exception,KeyboardInterrupt) as error:
            terminal = {a for kind,_,a,_ in journal.events() if kind=="terminal"}
            dispatched = {a for kind,_,a,_ in journal.events() if kind=="dispatch"}
            remaining = [op["attempt_id"] for r in runs for w in r["workers"] for op in w["operations"]
                         if op["attempt_id"] not in dispatched]
            journal.append("incident",segment,segment,error=o.error_summary(error) or type(error).__name__,
                           unresolved=sorted(dispatched-terminal),unattempted=remaining)
            raise
        complete = [p for kind,_,_,p in journal.events() if kind=="run_terminal"]
        if len(complete)==len(runs):
            formal.eq.write_json(directory/"summary.json",run_summaries(complete))


def request_pause(journal):
    with journal.db:
        journal.db.execute("BEGIN IMMEDIATE")
        facts = journal.events()
        if not facts or facts[-1][0] in {"segment_end","incident"}:
            raise ValueError("No active equal-work segment.")
        segment = facts[-1][1]
        journal.append("pause_request",segment,segment)


def compare_completed(one_client, four_client):
    manifests, results = [],[]
    for clients,directory in ((1,one_client),(4,four_client)):
        path = (directory/"journal.sqlite3").resolve()
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as journal:
            facts = [(kind,seg,ident,json.loads(payload)) for kind,seg,ident,payload in
                     journal.execute("SELECT kind,segment,subject,payload FROM events ORDER BY seq")]
            saved = json.loads(journal.execute("SELECT payload FROM manifest WHERE slot=1").fetchone()[0])["manifest"]
            runs = schedule(clients)
            if saved["schedule"]!=runs or prefix(runs,facts)!=len(runs):
                raise ValueError("Comparison requires two complete, approved schedules.")
            manifests.append(saved)
            results.extend(body for kind,_,_,body in facts if kind=="run_terminal")
    for key in ("bindings","conditions","policy"):
        if manifests[0][key]!=manifests[1][key]:
            raise ValueError("The two client conditions do not share the approved bindings or settings.")
    return run_summaries(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=("prepare","start","pause","resume","compare"))
    parser.add_argument("--clients",type=int,choices=(1,4))
    parser.add_argument("--approved-equal-work",action="store_true")
    parser.add_argument("--approved-four-client",action="store_true")
    parser.add_argument("--implementation-commit")
    parser.add_argument("--manifest",type=Path)
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--run-dir",type=Path)
    parser.add_argument("--four-client-run-dir",type=Path)
    parser.add_argument("--max-runs",type=int)
    args = parser.parse_args()
    try:
        if args.operation=="compare":
            if args.run_dir is None or args.four_client_run_dir is None:
                raise ValueError("Comparison requires the completed one- and four-client run directories.")
            print(safety.encoded(compare_completed(args.run_dir,args.four_client_run_dir)))
            return
        if args.operation=="pause":
            if args.run_dir is None:
                raise ValueError("Pause requires an exact run directory.")
            with closing(safety.Journal(args.run_dir/"journal.sqlite3")) as journal:
                request_pause(journal)
            return
        if args.clients is None:
            raise ValueError("Specify the one- or four-client manifest.")
        if args.operation!="prepare" and not {1:ONE_CLIENT_GATE_OPEN,4:FOUR_CLIENT_GATE_OPEN}[args.clients]:
            raise ValueError("This equal-work execution gate is closed.")
        head = safety.implementation()
        if subprocess.run(["git","merge-base","--is-ancestor",BASELINE,head],cwd=formal.ROOT).returncode:
            raise ValueError("Implementation does not descend from accepted D2a.")
        if args.operation!="prepare":
            require_gate(args.clients,args.approved_equal_work,args.approved_four_client,args.implementation_commit,head)
            if args.manifest is None or not args.manifest_sha256 or args.run_dir is None:
                raise ValueError("Execution requires a reviewed manifest, its SHA-256 and an exact run directory.")
            if args.max_runs is not None and not 1<=args.max_runs<=18:
                raise ValueError("Requested pause must follow a complete run.")
        check_preserved_d2a()
        bound,bindings,conditions,environment,_ = feasibility.preflight()
        if args.operation=="prepare":
            path = runner.plan.ROOT/f"equal-work-c{args.clients}-{uuid4().hex[:8]}.json"
            formal.eq.write_json(path,proposed_manifest(args.clients,bindings,conditions,environment,head))
            print(path,o.describe_file(path)["sha256"])
            return
        manifest = formal.pinned(args.manifest,args.manifest_sha256)
        verify_manifest(manifest,args.clients,bindings,conditions,environment,head)
        execute(args.run_dir,manifest,bound,environment,args.operation=="resume",args.max_runs)
    except (OSError,ValueError,KeyError,sqlite3.Error,o.mysql.connector.Error) as error:
        parser.exit(1,f"[FAIL] {o.error_summary(error)}\n")


if __name__=="__main__":
    main()
