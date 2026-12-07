"""Run the six approved one-client closed-loop feasibility windows."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
from itertools import cycle
import json
from pathlib import Path
import re
import sqlite3
import subprocess
from threading import Lock
from time import perf_counter_ns
from uuid import uuid4

if __package__:
    from . import tpch_formal_latency as safety
else:
    import tpch_formal_latency as safety

formal, runner, o = safety.formal, safety.runner, safety.o
BASELINE = "8e7d52536481c042439522ad0105fb87ee124541"
D2A_GATE_OPEN = False
SEED = 1729
WARM_SECONDS = 300
MEASURE_SECONDS = 1800
START_GIB = 60
D1_ARTIFACTS = {
    "journal.sqlite3":"17d6647be7ae65d21314e2ab9a01cefdd58ec62ed855fc085b59d2de86d5836e",
    "formal-results.json":"69a5991fd1842b93c9bcb2530d6ee587eb7dd5122cc3a60198ab89dd025b4018",
    "plot-ready.json":"70c93f4d965adc17952a995313509f6ede3bab9fa0f7ea016a49cb62c8af6476",
}


def schedule():
    order = runner.plan.plan("throughput",1,1,seed=SEED)["schedule"][0]["worker_orders"][0]
    return [dict(window_id=f"w{i+1:02}",scale=scale,stage=stage,schema=formal.TARGETS[scale][stage],
                 worker_offset=0,queries=order,seed=SEED,warm_seconds=WARM_SECONDS,
                 measurement_seconds=MEASURE_SECONDS,workers=1,repetition=1)
            for i,(scale,stage) in enumerate((s,t) for s in ("0.01","1") for t in ("s0","s1","s2"))]


def require_gate(approved, expected, head):
    if (not D2A_GATE_OPEN or not approved or not expected or expected!=head or safety.D1_GATE_OPEN
            or formal.FORMAL_GATE_OPEN or runner.LIVE_GATE_OPEN or runner.TIMEOUT!=900_000):
        raise ValueError("D2a requires its dedicated gate, exact execution identity and closed unrelated gates.")


def preflight():
    formal.resources(START_GIB)
    for name,fingerprint in D1_ARTIFACTS.items():
        runner.construction.read_bound(runner.plan.ROOT/"formal-d1-fresh"/name,fingerprint)
    bound,bindings,conditions,environment,audits = safety.preflight()
    for scale,stages in formal.TARGETS.items():
        for stage,schema in stages.items():
            formal.target(scale,stage,schema)
            if set(audits[f"{scale}/{stage}"]["q15_rights"]) != {"CREATE VIEW","DROP","SHOW VIEW"}:
                raise ValueError("Exact Q15 privileges differ.")
    return bound,bindings,conditions,environment,audits


def metrics(records, started, measurement_start, deadline, drain_end):
    warm = [r for r in records if started<=r["admitted_ns"]<measurement_start]
    measured = [r for r in records if measurement_start<=r["admitted_ns"]<deadline]
    inside = [r for r in measured if r["completed_ns"]<deadline]
    successful = [r for r in inside if r["status"]=="PASS" and r["correctness_status"]=="PASS"
                  and r["cleanup_status"]=="PASS"]
    admitted_mix = Counter(r["query"] for r in measured)
    successful_mix = Counter(r["query"] for r in successful)
    duration = (deadline-measurement_start)/runner.NS
    return dict(measurement_seconds=duration,drain_seconds=max(0,drain_end-deadline)/runner.NS,
                warmup_admissions=len(warm),warmup_outcomes=dict(Counter(r["status"] for r in warm)),
                measurement_admissions=len(measured),measured_outcomes=dict(Counter(r["status"] for r in measured)),
                completed_within=len(inside),correct_completed_within=len(successful),
                completion_rate=len(inside)/len(measured) if measured else None,
                correct_completion_rate=len(successful)/len(measured) if measured else None,
                successful_qps=len(successful)/duration,distinct_admitted=len(admitted_mix),
                distinct_correct_completed=len(successful_mix),admitted_mix=dict(admitted_mix),
                successful_mix=dict(successful_mix),realized_mix={k:v/len(successful) for k,v in successful_mix.items()},
                workload_coverage=(len(admitted_mix)==22 and len(successful_mix)>=20),
                warmup_crossing_measurement=[r["attempt_id"] for r in warm if r["completed_ns"]>=measurement_start],
                outstanding_at_deadline=[r["attempt_id"] for r in records if r["completed_ns"]>=deadline],
                late_drain=[dict(attempt_id=r["attempt_id"],query=r["query"],phase=r["phase"],status=r["status"],
                                 completed_ns=r["completed_ns"]) for r in records if r["completed_ns"]>=deadline],
                q15_attempts=len([r for r in records if r["query"]==15]))


def completed_prefix(windows, events):
    complete, active = [],None
    dispatched, observed, terminal = set(),set(),set()
    for kind,_,subject,record in events:
        if kind=="window_start":
            if active is not None or len(complete)>=len(windows) or subject!=windows[len(complete)]["window_id"]:
                raise ValueError("Duplicate or out-of-order feasibility window.")
            active = subject
            dispatched,observed,terminal = set(),set(),set()
        elif kind in {"dispatch","observation","terminal"}:
            if active is None or record.get("window_id")!=active or not subject.startswith(active+"/"):
                raise ValueError("Attempt is outside its declared window.")
            target = {"dispatch":dispatched,"observation":observed,"terminal":terminal}[kind]
            if (subject in target or (kind=="observation" and subject not in dispatched)
                    or (kind=="terminal" and (subject not in observed or record.get("cleanup_status")!="PASS"))):
                raise ValueError("Duplicate or unresolved attempt evidence.")
            target.add(subject)
        elif kind=="window_terminal":
            if subject!=active or record.get("cleanup_status")!="PASS" or dispatched!=observed or observed!=terminal:
                raise ValueError("Conflicting terminal window.")
            complete.append(subject)
            active = None
        elif kind in {"incident","segment_start"}:
            if kind=="incident":
                raise ValueError("An unresolved window requires manual review.")
    if active is not None:
        raise ValueError("An incomplete window requires manual review.")
    return len(complete)


def operation(conn, ident, observer, active, journal, window, segment, bound, query, serial, admitting, warm, deadline):
    scale,stage,schema = (window[k] for k in ("scale","stage","schema"))
    aid = f"{window['window_id']}/{serial:06}"
    phase = runner.admit_phase(admitting,warm,deadline)
    binding = bound["provenance"][str(query)][stage]
    detail = dict(window_id=window["window_id"],attempt_id=aid,query=query,scale=scale,stage=stage,schema=schema,
                  worker=0,connection_id=ident,admitted_ns=admitting,phase=phase,timeout_ms=runner.TIMEOUT,
                  source_manifest_sha256=bound["manifest"],binding=binding)
    journal.append("dispatch",segment,aid,**detail)
    runner.benchmark_attempt(conn,ident,schema,bound["queries"][query][stage],active,query,
                             bound["results"][str(query)][stage],detail)
    detail["adapter_completed_ns"] = perf_counter_ns()
    if detail["status"]=="PASS":
        detail["validation_completed_ns"] = detail["adapter_completed_ns"]
    code = re.search(r"MySQL error (\d+)\b",detail.get("error",""))
    detail["sql_error_code"] = int(code[1]) if code else None
    journal.append("observation",segment,aid,**detail)
    connected = conn.is_connected() and not conn.unread_result and not active.active
    reconciled = connected
    if detail["status"]!="PASS":
        reconciled = connected and safety.d0.worker_is_idle(observer,ident,schema)
    detail["server_operation_ended"] = reconciled
    if query==15:
        reconciled = reconciled and all(detail.get(k) for k in ("view_lock_acquired","view_created","view_removed","view_lock_released"))
        observer.execute("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
                         (schema,formal.eq.m2.VIEW))
        detail["q15_independent_absence"] = observer.fetchone()==(0,)
        observer.execute("SELECT IS_FREE_LOCK(%s)",(schema+":m5:q15",))
        detail["q15_independent_lock_free"] = observer.fetchone()==(1,)
        reconciled = reconciled and detail["q15_independent_absence"] and detail["q15_independent_lock_free"]
    detail["cleanup_status"] = "PASS" if reconciled else "UNRESOLVED"
    detail["correctness_status"] = {"PASS":"PASS","INCORRECT_RESULT":"FAIL"}.get(detail["status"],"NOT RUN")
    detail["completed_ns"] = perf_counter_ns()
    if not reconciled:
        journal.append("reconciliation_failure",segment,aid,**detail)
        raise ValueError("Uncertain operation termination or cleanup.")
    journal.append("terminal",segment,aid,**detail)
    if not (detail["status"]=="PASS" or (detail["status"]=="TIMEOUT" and detail["sql_error_code"]==3024)):
        raise ValueError(f"Stopping feasibility after {detail['status']}.")
    return detail


def measure_window(journal, window, bound, conditions, segment):
    formal.resources(START_GIB)
    scale,stage,schema,wid = (window[k] for k in ("scale","stage","schema","window_id"))
    active = runner.ActiveSelects()
    records, closure = [],{}
    path = journal.path.parent/f"{wid}-resources.jsonl"
    with formal.audited(scale,stage,schema,bound["counts"][stage],lock=True) as audit, \
            runner.watch_resources(active,path,Lock()) as breached, \
            closing(o.mysql.connector.connect(**o.connection_config(),read_timeout=2)) as db, \
            closing(db.cursor(buffered=True)) as observer:
        if audit["session"]!=conditions["session"] or any(conditions["server"].get(k)!=v for k,v in audit["server"].items()):
            raise ValueError("Locked server or worker settings changed.")
        with runner.worker(schema,condition="primary",session_manifest=conditions["session"],scale=scale) as (conn,ident):
            started = perf_counter_ns()
            warm = started+WARM_SECONDS*runner.NS
            deadline = warm+MEASURE_SECONDS*runner.NS
            journal.append("window_start",segment,wid,window=window,worker_id=ident,
                           started_ns=started,measurement_start_ns=warm,deadline_ns=deadline)
            for serial,query in enumerate(cycle(window["queries"]),1):
                if breached.is_set():
                    raise runner.ResourceStop("Window watchdog stopped admission.")
                at = perf_counter_ns()
                if at>=deadline:
                    break
                records.append(operation(conn,ident,observer,active,journal,window,segment,bound,
                                         query,serial,at,warm,deadline))
            drain_end = perf_counter_ns()
            if breached.is_set() or active.active or not safety.d0.worker_is_idle(observer,ident,schema):
                raise ValueError("Worker is not independently idle after drain.")
            requested = perf_counter_ns()
        if not safety.independently_absent(observer,ident,schema,15,closure):
            raise ValueError("Worker closure or final Q15 cleanup is unresolved.")
        closed = perf_counter_ns()
    with formal.audited(scale,stage,schema,bound["counts"][stage]):
        pass
    summary = metrics(records,started,warm,deadline,drain_end)
    journal.append("window_terminal",segment,wid,window=window,started_ns=started,measurement_start_ns=warm,
                   deadline_ns=deadline,drain_completed_ns=drain_end,worker_closed_ns=closed,
                   worker_close_requested_ns=requested,cleanup_status="PASS",closure=closure,metrics=summary,
                   final_resources=runner.check_resources())
    return summary


def execute(directory, head, max_windows=None, resume=False):
    bound,bindings,conditions,environment,_ = preflight()
    windows = schedule()
    path = directory/"journal.sqlite3"
    if not resume:
        directory.mkdir(parents=True)
    with closing(safety.Journal(path,create=not resume)) as journal:
        if not resume:
            journal.initialize(dict(run_id=uuid4().hex,implementation=head,windows=windows,
                                     schedule_sha256=safety.digest(windows),bindings=bindings,conditions=conditions,
                                     initial_environment=environment,path=str(path.resolve())))
        saved = journal.manifest()
        if (saved["implementation"]!=head or saved["windows"]!=windows or saved["bindings"]!=bindings
                or saved["conditions"]!=conditions or saved["schedule_sha256"]!=safety.digest(windows)
                or saved["path"]!=str(path.resolve())
                or abs(saved["initial_environment"]["boot_epoch"]-environment["boot_epoch"])>3):
            raise ValueError("Feasibility manifest or environment differs.")
        segment = uuid4().hex
        with journal.db:
            journal.db.execute("BEGIN IMMEDIATE")
            facts = journal.events()
            offset = completed_prefix(windows,facts)
            if facts and facts[-1][0]!="segment_end":
                raise ValueError("Prior segment has no safe boundary.")
            if offset==len(windows):
                raise ValueError("All approved windows are already complete.")
            journal.append("segment_start",segment,segment,environment=environment,offset=offset)
        print(safety.encoded(dict(run_id=saved["run_id"],schedule_sha256=saved["schedule_sha256"],
                                  segment=segment,offset=offset)),flush=True)
        try:
            for index,window in enumerate(windows[offset:offset+max_windows] if max_windows else windows[offset:],offset):
                result = measure_window(journal,window,bound[window["scale"]],conditions,segment)
                print(safety.encoded(dict(window=window["window_id"],metrics=result)),flush=True)
                if journal.pause_requested(segment):
                    break
            journal.append("segment_end",segment,segment,completed=index+1,remaining=windows[index+1:])
        except (Exception,KeyboardInterrupt) as error:
            journal.append("incident",segment,segment,error=o.error_summary(error) or type(error).__name__)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=("prepare","start","pause","resume"))
    parser.add_argument("--approved-d2a",action="store_true")
    parser.add_argument("--implementation-commit")
    parser.add_argument("--run-dir",type=Path)
    parser.add_argument("--max-windows",type=int)
    args = parser.parse_args()
    try:
        windows = schedule()
        if args.operation=="prepare":
            _,bindings,conditions,environment,audits = preflight()
            path = runner.plan.ROOT/f"d2a-readiness-{uuid4().hex[:8]}.json"
            formal.eq.write_json(path,dict(windows=windows,schedule_sha256=safety.digest(windows),
                                         bindings=bindings,conditions=conditions,environment=environment,audits=audits))
            print(path)
            return
        if args.run_dir is None:
            raise ValueError("Specify the exact run directory.")
        if args.operation=="pause":
            with closing(safety.Journal(args.run_dir/"journal.sqlite3")) as journal:
                with journal.db:
                    journal.db.execute("BEGIN IMMEDIATE")
                    facts = journal.events()
                    if not facts or facts[-1][0] in {"segment_end","incident"}:
                        raise ValueError("No active feasibility segment.")
                    segment = facts[-1][1]
                    journal.append("pause_request",segment,segment)
            return
        if args.max_windows is not None and not 1<=args.max_windows<=6:
            raise ValueError("A planned pause must follow an approved window boundary.")
        head = safety.implementation()
        require_gate(args.approved_d2a,args.implementation_commit,head)
        if subprocess.run(["git","merge-base","--is-ancestor",BASELINE,head],cwd=formal.ROOT).returncode:
            raise ValueError("D2a execution does not descend from accepted D1.")
        execute(args.run_dir,head,args.max_windows,args.operation=="resume")
    except (ValueError,OSError,KeyError,sqlite3.Error,o.mysql.connector.Error) as error:
        parser.exit(1,f"[FAIL] {o.error_summary(error)}\n")


if __name__=="__main__":
    main()
