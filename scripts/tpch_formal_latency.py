"""Coordinate the immutable D1 schedule and recover only at safe checkpoints."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import sqlite3
import subprocess
from threading import Lock
from time import monotonic, perf_counter_ns, sleep
from uuid import uuid4

if __package__:
    from . import tpch_formal_experiments as formal
    from . import tpch_latency_feasibility as d0
else:
    import tpch_formal_experiments as formal
    import tpch_latency_feasibility as d0

runner, o = formal.runner, formal.o
D1_GATE_OPEN = False
SOURCE = "build/m5/d1-preflight-20261207T015003764465Z.json"
SOURCE_SHA256 = "801012f589f183097904c2d4c416932a08412e01c6cbaa577df99b98a83d15b1"
D0_COMMIT = "153090ee4dd0ab640a6a1c3aeb4352c3116ebf70"
D0_REPORTS = {"run.json":"ed30de5819494b3f8ff66cc98f96ae072fa10cb2586ebeae1c81f47cf0730aef",
              "attempts.jsonl":"4943f52a47708da88775aa669fbc51a5ede41914c9e162a81dcbbe2393555487",
              "summary.json":"3de7150238d47743e1de3d910062a4225cc5a1751f0afb4b9c33d568f1b1390d"}
POLICY = {"timeout_ms":900_000,"start_disk_gib":45,"runtime_disk_gib":30,
          "start_memory_gib":8,"runtime_memory_gib":4,"monitor_seconds":5,
          "operator_window_seconds":21_600,"optimizer":"default","active_workers":1,
          "worker_poll_seconds":0.25,"worker_disappearance_deadline_seconds":10}


def utc():
    return datetime.now(timezone.utc).isoformat()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=o.canonical)


def digest(value):
    return sha256(encoded(value).encode("ascii")).hexdigest()


def accepted_schedule():
    source = formal.pinned(formal.ROOT/SOURCE,SOURCE_SHA256)
    design = formal.design("latency")
    if source["baseline"] != D0_COMMIT:
        raise ValueError("Unexpected D1 preflight baseline.")
    if source["design"] != design:
        raise ValueError("The accepted schedule design changed.")
    original, entries = [], []
    for scale, spec in design.items():
        for block in spec["schedule"]:
            repetition = block["repetition"]
            for query in block["worker_orders"][0]:
                key = f"{scale}/r{repetition}/q{query:02}"
                for stage in block["schema_order"]:
                    schema = formal.TARGETS[scale][stage]
                    for phase in (("warmup","measured") if repetition==1 else ("measured",)):
                        item = dict(position=len(original)+1,scale=scale,stage=stage,schema=schema,
                                    query=query,repetition=repetition,phase=phase)
                        original.append(item)
                        entries.append(dict(item, block=key, attempt_id=f"{len(original):03}/{key}/{stage}/{phase}"))
    if original != source["attempts"] or Counter(x["phase"] for x in entries) != {"warmup":132,"measured":396}:
        raise ValueError("The accepted ordered attempts changed.")
    return entries


def require_gate(approved, implementation, head, *, workload="latency", active_workers=1):
    if (not D1_GATE_OPEN or not approved or not implementation or implementation != head
            or workload != "latency" or active_workers != 1 or runner.TIMEOUT != POLICY["timeout_ms"]):
        raise ValueError("D1 requires its own gate, exact approved implementation, primary latency and common timeout.")


def implementation():
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=formal.ROOT,text=True).strip()

    if git("status","--porcelain"):
        raise ValueError("Live D1 requires a clean approved implementation checkout.")
    head = git("rev-parse","HEAD")
    if subprocess.run(["git","merge-base","--is-ancestor",D0_COMMIT,head],cwd=formal.ROOT).returncode:
        raise ValueError("The implementation does not descend from accepted D0.")
    return head


def preflight():
    accepted = d0.check_c_evidence()
    for name, fingerprint in D0_REPORTS.items():
        runner.construction.read_bound(runner.plan.ROOT/"d0-20261207T002949258532Z"/name,fingerprint)
    bindings, audits, bound = {}, {}, {}
    formal.resources(POLICY["start_disk_gib"])
    for scale, stages in formal.TARGETS.items():
        b = bound[scale] = formal.bind(scale)
        if b["content"] != accepted[scale]["content"] or b["manifest"] != accepted[scale]["manifest"]:
            raise ValueError("Canonical or source manifest evidence changed.")
        bindings[scale] = dict(source=b["manifest"],queries=b["provenance"],
                               canonical_sha256=digest(b["content"]),oracles_sha256=digest(b["results"]))
        if sum(map(len,b["results"].values())) != 66:
            raise ValueError("The accepted result oracle inventory is incomplete.")
        for stage,schema in stages.items():
            formal.target(scale,stage,schema)
            with formal.audited(scale,stage,schema,b["counts"][stage]) as audited:
                if set(audited["q15_rights"]) != {"CREATE VIEW","DROP","SHOW VIEW"}:
                    raise ValueError("Missing exact Q15 rights.")
                audits[f"{scale}/{stage}"] = audited
    setting = next(iter(audits.values()))
    if any((a["session"],a["server"]) != (setting["session"],setting["server"]) for a in audits.values()):
        raise ValueError("Approved server and default session settings differ across targets.")
    with closing(o.mysql.connector.connect(**o.connection_config())) as conn, closing(conn.cursor()) as cur:
        cur.execute("SELECT @@server_uuid, UNIX_TIMESTAMP(), @@global.max_connections,"
                    "@@global.innodb_redo_log_capacity, @@global.max_allowed_packet, @@global.innodb_page_size,"
                    "@@datadir, @@tmpdir")
        uuid, now, connections, redo, packet, page, data, temp = cur.fetchone()
        cur.execute("SHOW GLOBAL STATUS LIKE 'Uptime'")
        uptime = int(cur.fetchone()[1])
        cur.execute("SHOW GLOBAL STATUS LIKE 'Threads_running'")
        threads = int(cur.fetchone()[1])
    server = dict(setting["server"],server_uuid=uuid,max_connections=connections,
                  redo_capacity=redo,max_packet=packet,page_size=page,data_directory=data,temporary_directory=temp)
    conditions = dict(server=server,session=setting["session"],optimizer_sha256=digest(setting["session"][3]),
                      host=dict(node=platform.node(),system=platform.system(),version=platform.version(),logical_cpus=os.cpu_count()))
    environment = dict(boot_epoch=int(now)-uptime,uptime_seconds=uptime,threads_running=threads,
                       resources=runner.check_resources())
    return bound, bindings, conditions, environment, audits


class Journal:
    """Append-only SQLite facts. A normal segment must end in a durable boundary."""

    def __init__(self, path, *, create=False):
        self.path = path
        if create == path.exists():
            raise ValueError("Refuse an existing new journal or a missing resume journal.")
        self.db = sqlite3.connect(path,timeout=5,isolation_level=None)
        self.db.execute("PRAGMA synchronous=FULL")
        if create:
            self.db.executescript("""
                CREATE TABLE manifest (slot INTEGER PRIMARY KEY CHECK(slot=1), payload TEXT NOT NULL);
                CREATE TABLE events (seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, segment TEXT NOT NULL,
                                     subject TEXT NOT NULL, payload TEXT NOT NULL,
                                     UNIQUE(kind,subject));
                CREATE TRIGGER immutable_event_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'immutable'); END;
                CREATE TRIGGER immutable_event_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'immutable'); END;
                CREATE TRIGGER immutable_manifest_update BEFORE UPDATE ON manifest BEGIN SELECT RAISE(ABORT,'immutable'); END;
                CREATE TRIGGER immutable_manifest_delete BEFORE DELETE ON manifest BEGIN SELECT RAISE(ABORT,'immutable'); END;
            """)

    def close(self):
        self.db.close()

    def initialize(self, manifest):
        self.db.execute("INSERT INTO manifest VALUES (1,?)",(encoded(manifest),))

    def manifest(self):
        row = self.db.execute("SELECT payload FROM manifest WHERE slot=1").fetchone()
        if row is None:
            raise ValueError("Missing run manifest.")
        return json.loads(row[0])

    def events(self):
        return [(kind,segment,subject,json.loads(payload)) for kind,segment,subject,payload in
                self.db.execute("SELECT kind,segment,subject,payload FROM events ORDER BY seq")]

    def append(self, kind, segment, subject, /, **payload):
        body = dict(payload,utc=utc())
        self.db.execute("INSERT INTO events(kind,segment,subject,payload) VALUES (?,?,?,?)",
                        (kind,segment,subject,encoded(body)))

    def pause_requested(self, segment):
        return self.db.execute("SELECT 1 FROM events WHERE kind='pause_request' AND subject=?",(segment,)).fetchone() is not None


def reconcile(entries, events):
    order = [e["attempt_id"] for e in entries]
    if len(order) != len(set(order)):
        raise ValueError("Duplicate scheduled identity.")
    dispatched, observed, completed = {}, {}, []
    identity = {item["attempt_id"]:item for item in entries}
    open_segment, last_checkpoint = None, None
    prefix = []
    for kind, segment, subject, body in events:
        if kind == "segment_start":
            if open_segment is not None or subject != segment:
                raise ValueError("Conflicting execution segments.")
            open_segment = segment
        elif open_segment != segment:
            raise ValueError("Journal fact outside its execution segment.")
        elif kind == "dispatch":
            if subject in dispatched or len(dispatched)>=len(order) or subject!=order[len(dispatched)]:
                raise ValueError("Duplicate or out-of-order dispatch.")
            if len(dispatched)!=len(completed):
                raise ValueError("A prior attempt has no terminal outcome.")
            if any(body.get(k)!=v for k,v in identity[subject].items()):
                raise ValueError("Dispatch identity differs from the immutable schedule.")
            dispatched[subject] = (segment,body)
        elif kind == "observation":
            dispatch = dispatched.get(subject)
            if (dispatch is None or dispatch[0]!=segment or subject in observed
                    or any(body.get(k)!=v for k,v in dispatch[1].items() if k!="utc")):
                raise ValueError("Observation has no unique dispatch.")
            observed[subject] = body
        elif kind == "terminal":
            if (subject not in observed or subject in completed
                    or subject!=order[len(completed)] or body.get("cleanup_status")!="PASS"
                    or any(body.get(k)!=v for k,v in observed[subject].items() if k!="utc")
                    or not all(body.get("proof",{}).get(key) for key in (
                        "server_operation_ended","q15_worker_lifecycle_clean",
                        "worker_closed_and_q15_independently_clean","active_registry_empty"))):
                raise ValueError("Duplicate or conflicting terminal outcome.")
            completed.append(subject)
        elif kind == "checkpoint":
            remaining = entries[len(completed):]
            if (subject!=segment or len(dispatched)!=len(completed) or body.get("remaining")!=remaining
                    or body.get("completed")!=len(completed) or not completed
                    or body.get("journal_prefix_sha256")!=digest(prefix)
                    or (remaining and entries[len(completed)-1]["block"]==remaining[0]["block"])):
                raise ValueError("Checkpoint is not a reconciled matched boundary.")
            open_segment, last_checkpoint = None, body
        elif kind == "incident":
            raise ValueError("Unresolved incident requires manual review.")
        elif kind not in {"pause_request","block_review"}:
            raise ValueError("Unknown journal event.")
        prefix.append((kind,segment,subject,body))
    if len(dispatched)!=len(completed):
        raise ValueError("Unresolved started attempt requires manual reconciliation.")
    if open_segment is not None:
        raise ValueError("Unclosed execution segment requires manual review.")
    return len(completed),last_checkpoint


def verify_resume(saved, run_id, manifest_sha, journal_id, path, entries, bindings, conditions, environment, head):
    if (digest(saved)!=manifest_sha or saved["run_id"]!=run_id or saved["journal_id"]!=journal_id
            or saved["implementation"]!=head or saved["entries"]!=entries
            or saved["schedule_sha256"]!=digest(entries) or saved["source_artifact_sha256"]!=SOURCE_SHA256
            or saved["bindings"]!=bindings or saved["conditions"]!=conditions
            or saved["targets"]!=formal.TARGETS or saved["policy"]!=POLICY
            or saved["journal_path"]!=str(path.resolve())
            or abs(saved["initial_environment"]["boot_epoch"]-environment["boot_epoch"])>3):
        raise ValueError("Run, implementation, workload, server start, policy or journal binding differs.")


def independent_cleanup(observer, worker_id, schema, number, result, conn):
    idle = (conn.is_connected() and not conn.unread_result and d0.worker_is_idle(observer,worker_id,schema))
    q15 = number != 15 or all(result.get(k) for k in
                              ("view_lock_acquired","view_created","view_removed","view_lock_released"))
    return dict(server_operation_ended=idle,worker_identity={"connection_id":worker_id,"schema":schema,"user":o.ACCOUNT},
                q15_worker_lifecycle_clean=q15)


def independently_absent(observer, worker_id, schema, query, report):
    started = monotonic()
    deadline = started + POLICY["worker_disappearance_deadline_seconds"]
    report.update(polls=0,final_observation="NOT OBSERVED",outcome="UNCERTAIN")
    try:
        while monotonic()<deadline:
            report["polls"] += 1
            observer.execute("SELECT ID,USER,DB,COMMAND FROM performance_schema.processlist WHERE ID=%s",(worker_id,))
            row = observer.fetchone()
            report["final_observation"] = row if row is not None else "ABSENT"
            if monotonic()>=deadline:
                break
            if row is None:
                report["outcome"] = "ABSENT"
                break
            if row[:3]!=(worker_id,o.ACCOUNT,schema):
                report["outcome"] = "IDENTITY_MISMATCH"
                break
            sleep(min(POLICY["worker_poll_seconds"],max(0,deadline-monotonic())))
        if report["outcome"]=="UNCERTAIN":
            report["outcome"] = "DEADLINE_EXPIRED"
    except o.mysql.connector.Error as error:
        report.update(outcome="OBSERVER_ERROR",error=o.error_summary(error))
    finally:
        report["elapsed_seconds"] = monotonic()-started
    if report["outcome"]!="ABSENT":
        return False
    if query!=15:
        return True
    try:
        observer.execute("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
                         (schema,formal.eq.m2.VIEW))
        report["q15_view_absent"] = observer.fetchone()==(0,)
        observer.execute("SELECT IS_FREE_LOCK(%s)",(schema+":m5:q15",))
        report["q15_lock_free"] = observer.fetchone()==(1,)
        return report["q15_view_absent"] and report["q15_lock_free"]
    except o.mysql.connector.Error as error:
        report.update(outcome="OBSERVER_ERROR",error=o.error_summary(error))
        return False


def attempt(journal, segment, item, bound, conditions, observer, active, run_id):
    s, stage, q, schema, aid = (item[k] for k in ("scale","stage","query","schema","attempt_id"))
    formal.target(s,stage,schema)
    b = bound[s]
    detail = dict(item,run_id=run_id,segment=segment,session=conditions["session"],
                  optimizer_sha256=conditions["optimizer_sha256"],timeout_ms=POLICY["timeout_ms"],
                  manifest=b["manifest"],binding=b["provenance"][str(q)][stage])
    with runner.worker(schema,condition="primary",session_manifest=conditions["session"],scale=s) as (conn,ident):
        detail.update(connection_id=ident,dispatched_utc=utc())
        journal.append("dispatch",segment,aid,**detail)
        start = perf_counter_ns()
        runner.benchmark_attempt(conn,ident,schema,b["queries"][q][stage],active,q,b["results"][str(q)][stage],detail)
        detail.update(elapsed_ns=perf_counter_ns()-start,observed_utc=utc())
        if detail["status"] in {"TIMEOUT","INTERRUPTED"}:
            detail.pop("fetch_latency_ns",None)
        code = re.search(r"MySQL error (\d+)\b",detail.get("error",""))
        detail["sql_error_code"] = int(code[1]) if code else None
        journal.append("observation",segment,aid,**detail)
        proof = independent_cleanup(observer,ident,schema,q,detail,conn)
        proof["worker_closure_requested_utc"] = utc()
    proof["disappearance"] = {}
    proof["worker_closed_and_q15_independently_clean"] = independently_absent(observer,ident,schema,q,proof["disappearance"])
    proof["active_registry_empty"] = not active.active
    expected_codes = {"TIMEOUT":3024,"INTERRUPTED":1317}
    if (not all(proof[k] for k in ("server_operation_ended","q15_worker_lifecycle_clean",
                                   "worker_closed_and_q15_independently_clean","active_registry_empty"))
            or (detail["status"] in expected_codes and detail.get("sql_error_code")!=expected_codes[detail["status"]])):
        journal.append("incident",segment,segment,attempt_id=aid,reason="Unconfirmed operation or cleanup",proof=proof)
        raise ValueError("Unresolved server operation or cleanup.")
    detail.update(proof=proof,cleanup_status="PASS",completed_utc=utc(),
                  correctness_status={"PASS":"PASS","INCORRECT_RESULT":"FAIL"}.get(detail["status"],"NOT RUN"))
    journal.append("terminal",segment,aid,**detail)
    if detail["status"] not in {"PASS","TIMEOUT"}:
        raise ValueError(f"Unsafe continuation after {detail['status']}.")
    return detail


def execute_segment(journal, saved, bound, conditions, environment, offset, checkpoint, *, blocks=None,
                    require_success=False):
    entries, segment = saved["entries"],uuid4().hex
    previous = entries[offset-1]["attempt_id"] if offset else None
    with journal.db:
        journal.db.execute("BEGIN IMMEDIATE")
        prior_events = journal.events()
        if reconcile(entries,prior_events) != (offset,checkpoint):
            raise ValueError("Another executor changed the durable checkpoint.")
        previous_operation = next((body for kind,_,aid,body in reversed(prior_events)
                                   if kind=="terminal" and aid==previous),None)
        journal.append("segment_start",segment,segment,environment=environment,previous_completed=previous,
                       previous_operation=previous_operation,previous_checkpoint=checkpoint["utc"] if checkpoint else None,
                       connections_recreated=True)
    start = monotonic()
    completed_blocks = 0
    try:
        with ExitStack() as stack:
            for scale, data in bound.items():
                for stage,schema in formal.TARGETS[scale].items():
                    a = stack.enter_context(formal.audited(scale,stage,schema,data["counts"][stage],lock=True))
                    if ((a["session"] != conditions["session"])
                            or any(conditions["server"].get(k)!=v for k,v in a["server"].items())
                            or (set(a["q15_rights"]) != {"CREATE VIEW","DROP","SHOW VIEW"})):
                        raise ValueError("Locked audit differs from the approved preflight.")
            active = runner.ActiveSelects()
            breached = stack.enter_context(runner.watch_resources(active,journal.path.parent/f"{segment}-resources.jsonl",Lock()))
            observer = stack.enter_context(closing(o.mysql.connector.connect(**o.connection_config(),read_timeout=2)))
            cursor = stack.enter_context(closing(observer.cursor(buffered=True)))
            for i in range(offset,len(entries)):
                if breached.is_set():
                    raise runner.ResourceStop("Resource watchdog stopped admissions.")
                result = attempt(journal,segment,entries[i],bound,conditions,cursor,active,saved["run_id"])
                if require_success and result["status"]!="PASS":
                    raise ValueError("Cleanup verification requires a correct successful result.")
                offset = i+1
                if breached.is_set():
                    raise runner.ResourceStop("Resource watchdog stopped continuation.")
                if offset==len(entries) or entries[offset]["block"]!=entries[i]["block"]:
                    completed_blocks += 1
                    journal.append("block_review",segment,entries[i]["block"],completed=offset,
                                   remaining=len(entries)-offset,elapsed_seconds=monotonic()-start,
                                   resources=runner.check_resources())
                    if (journal.pause_requested(segment) or (blocks is not None and completed_blocks>=blocks)
                            or monotonic()-start>=POLICY["operator_window_seconds"]):
                        break
        for scale, data in bound.items():
            for stage,schema in formal.TARGETS[scale].items():
                with formal.audited(scale,stage,schema,data["counts"][stage]):
                    pass
        with journal.db:
            journal.db.execute("BEGIN IMMEDIATE")
            journal.append("checkpoint",segment,segment,completed=offset,remaining=entries[offset:],
                           journal_prefix_sha256=digest(journal.events()),
                           status="COMPLETE" if offset==len(entries) else "PAUSED",resources=runner.check_resources())
    except (Exception, KeyboardInterrupt) as error:
        if not any(k=="incident" and sid==segment for k,sid,_,_ in journal.events()):
            journal.append("incident",segment,segment,reason=o.error_summary(error) or type(error).__name__)
        raise
    return offset


def request_pause(journal):
    with journal.db:
        journal.db.execute("BEGIN IMMEDIATE")
        events = journal.events()
        if not events:
            raise ValueError("No active execution segment.")
        segment = events[-1][1]
        if not any(k=="segment_start" and sid==segment for k,sid,_,_ in events) or any(
                k in {"checkpoint","incident"} and sid==segment for k,sid,_,_ in events):
            raise ValueError("No active execution segment.")
        journal.append("pause_request",segment,segment)


def cleanup_verification_entries():
    return [dict(item,position=i,attempt_id=f"cleanup/{item['scale']}/{item['stage']}/q{item['query']:02}",
                 block=f"cleanup/{item['scale']}/q{item['query']:02}",phase="cleanup-verification")
            for i,item in enumerate((e for e in accepted_schedule()
                                     if e["query"] in {6,15} and e["phase"]=="warmup"),1)]


def verification_evidence(directory):
    path = directory/"journal.sqlite3"
    entries = cleanup_verification_entries()
    with closing(Journal(path)) as journal:
        events = journal.events()
        saved = journal.manifest()
        count, checkpoint = reconcile(entries,events)
        results = [record for kind,_,_,record in events if kind=="terminal"]
        if (saved["entries"]!=entries or count!=12 or checkpoint["status"]!="COMPLETE"
                or any(x["status"]!="PASS" or x["correctness_status"]!="PASS" for x in results)):
            raise ValueError("The required cleanup verification did not complete successfully.")
    return dict(run_id=saved["run_id"],completed_utc=checkpoint["utc"],operations=count,
                relative_path=path.relative_to(formal.ROOT).as_posix() if path.is_absolute() else path.as_posix(),
                sha256=o.describe_file(path)["sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=("prepare","verify-cleanup","start","pause","resume"))
    parser.add_argument("--run-dir",type=Path)
    parser.add_argument("--approved-d1",action="store_true")
    parser.add_argument("--implementation-commit")
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--run-id")
    parser.add_argument("--journal-id")
    parser.add_argument("--max-blocks",type=int)
    args = parser.parse_args()
    try:
        if args.operation in {"start","resume"}:
            if not D1_GATE_OPEN:
                raise ValueError("The dedicated D1 latency gate is closed.")
            head = implementation()
            require_gate(args.approved_d1,args.implementation_commit,head)
        if args.operation=="verify-cleanup" and (not args.approved_d1 or not D1_GATE_OPEN):
            raise ValueError("Cleanup verification requires explicit authorization and the D1 gate.")
        if args.max_blocks is not None and args.max_blocks<1:
            raise ValueError("Maximum block count must be positive.")
        if args.operation == "pause":
            if args.run_dir is None:
                raise ValueError("Pause requires --run-dir.")
            with closing(Journal(args.run_dir/"journal.sqlite3")) as journal:
                request_pause(journal)
            print("Safe pause requested at the next matched boundary.")
            return
        entries = accepted_schedule()
        bound, bindings, conditions, environment, audits = preflight()
        verification_dir = runner.plan.ROOT / "d1-cleanup-verification"
        if args.operation=="verify-cleanup":
            if args.run_dir is not None or args.max_blocks is not None:
                raise ValueError("Cleanup verification has one fixed, complete engineering run.")
            verification_dir.mkdir()
            saved = dict(run_id=uuid4().hex,entries=cleanup_verification_entries(),
                         purpose="engineering-cleanup-verification",bindings=bindings,conditions=conditions,
                         environment=environment,implementation_sha256=o.describe_file(Path(__file__))["sha256"])
            with closing(Journal(verification_dir/"journal.sqlite3",create=True)) as journal:
                journal.initialize(saved)
                execute_segment(journal,saved,bound,conditions,environment,0,None,require_success=True)
            print(encoded(verification_evidence(verification_dir)))
            return
        if args.operation == "prepare":
            runner.plan.ROOT.mkdir(parents=True,exist_ok=True)
            path = runner.plan.ROOT / f"d1a-readiness-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}.json"
            formal.eq.write_json(path,dict(status="READ_ONLY",entries=entries,schedule_sha256=digest(entries),
                                     source_artifact_sha256=SOURCE_SHA256,bindings=bindings,conditions=conditions,
                                     environment=environment,audits=audits,gate_open=D1_GATE_OPEN))
            print(path)
            return
        if args.run_dir is None:
            raise ValueError("Use --run-dir for a live D1 journal.")
        if args.operation == "start":
            verified_cleanup = verification_evidence(verification_dir)
            args.run_dir.mkdir(parents=True)
            manifest = dict(run_id=uuid4().hex,journal_id=uuid4().hex,implementation=head,entries=entries,
                            journal_path=str((args.run_dir/"journal.sqlite3").resolve()),
                            schedule_sha256=digest(entries),source_artifact_sha256=SOURCE_SHA256,bindings=bindings,
                            conditions=conditions,initial_environment=environment,targets=formal.TARGETS,policy=POLICY,
                            preceding_cleanup_verification=verified_cleanup)
            with closing(Journal(args.run_dir/"journal.sqlite3",create=True)) as journal:
                journal.initialize(manifest)
                print(encoded(dict(run_id=manifest["run_id"],journal_id=manifest["journal_id"],
                                   manifest_sha256=digest(manifest))),flush=True)
                execute_segment(journal,manifest,bound,conditions,environment,0,None,blocks=args.max_blocks)
        else:
            with closing(Journal(args.run_dir/"journal.sqlite3")) as journal:
                manifest = journal.manifest()
                verify_resume(manifest,args.run_id,args.manifest_sha256,args.journal_id,journal.path,
                              entries,bindings,conditions,environment,head)
                offset, checkpoint = reconcile(entries,journal.events())
                if not checkpoint or offset==len(entries):
                    raise ValueError("Resume requires an incomplete, clean matched checkpoint.")
                execute_segment(journal,manifest,bound,conditions,environment,offset,checkpoint,blocks=args.max_blocks)
    except (ValueError,OSError,KeyError,sqlite3.Error,o.mysql.connector.Error) as error:
        parser.exit(1,f"[FAIL] {o.error_summary(error)}\n")


if __name__ == "__main__":
    main()
