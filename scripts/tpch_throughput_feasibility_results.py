"""Export the six cleanly terminal D2a windows, using read-only SQLite."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
if __package__:
    from . import tpch_throughput_feasibility as feasibility
else:
    import tpch_throughput_feasibility as feasibility


def fingerprint(path):
    with path.open("rb") as stream:
        digest = sha256()
        for chunk in iter(lambda:stream.read(4*1024*1024),b""):
            digest.update(chunk)
    return digest.hexdigest()


def export(directory, destination=None):
    destination = directory if destination is None else destination
    path = directory/"journal.sqlite3"
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchone()!=("ok",):
            raise ValueError("Feasibility journal integrity check failed.")
        saved = json.loads(conn.execute("SELECT payload FROM manifest WHERE slot=1").fetchone()[0])
        windows = feasibility.schedule()
        if saved["windows"]!=windows or saved["schedule_sha256"]!=feasibility.safety.digest(windows):
            raise ValueError("Feasibility schedule changed.")
        if conn.execute("SELECT 1 FROM events WHERE kind='incident'").fetchone() is not None:
            raise ValueError("The run contains an unresolved incident.")
        facts = conn.execute("SELECT kind,subject,payload FROM events WHERE kind IN "
                             "('segment_start','segment_end','window_start','window_terminal') ORDER BY seq").fetchall()
        segments, cases = [], []
        for kind, ident, payload in facts:
            if kind.startswith("segment"):
                segments.append(dict(kind=kind,identity=ident,**json.loads(payload)))
        if not segments or segments[-1]["kind"]!="segment_end" or segments[-1]["remaining"]:
            raise ValueError("The run has no complete final segment.")
        for window in windows:
            wid=window["window_id"]
            start=[json.loads(p) for k,i,p in facts if i==wid and k=="window_start"]
            end=[json.loads(p) for k,i,p in facts if i==wid and k=="window_terminal"]
            if len(start)!=1 or len(end)!=1 or end[0]["cleanup_status"]!="PASS":
                raise ValueError(f"{wid}: window did not finish cleanly.")
            a,b=start[0],end[0]
            if a["window"]!=window or b["window"]!=window:
                raise ValueError(f"{wid}: window definition changed.")
            terminal=[]
            dispatch,observations=set(),set()
            for kind,subject,payload in conn.execute("SELECT kind,subject,payload FROM events "
                    "WHERE subject LIKE ? ORDER BY seq",(wid+"/%",)):
                row=json.loads(payload)
                if kind=="dispatch":
                    dispatch.add(subject)
                elif kind=="observation":
                    observations.add(subject)
                elif kind=="terminal":
                    terminal.append(row)
                else:
                    raise ValueError(f"{wid}: unresolved operation.")
            if (len(dispatch)!=len(terminal) or dispatch!=observations or
                    dispatch!={r["attempt_id"] for r in terminal}):
                raise ValueError(f"{wid}: unmatched dispatch, observation or terminal record.")
            worker={r["connection_id"] for r in terminal}
            if (worker!={a["worker_id"]} or any(r["cleanup_status"]!="PASS" or not r["server_operation_ended"]
                                               for r in terminal)):
                raise ValueError(f"{wid}: invalid worker or operation reconciliation.")
            calculated=feasibility.metrics(terminal,b["started_ns"],b["measurement_start_ns"],
                                           b["deadline_ns"],b["drain_completed_ns"])
            if json.loads(feasibility.safety.encoded(calculated))!=b["metrics"]:
                raise ValueError(f"{wid}: stored metrics do not reconcile.")
            if [r["query"] for r in terminal]!=[window["queries"][i%22] for i in range(len(terminal))]:
                raise ValueError(f"{wid}: closed-loop permutation changed.")
            path_resources=directory/f"{wid}-resources.jsonl"
            resource=[json.loads(line) for line in path_resources.read_text(encoding="utf8").splitlines()]
            if any(item.get("status") in {"RESOURCE_STOP","CANCEL_ERROR"} for item in resource):
                raise ValueError(f"{wid}: unresolved monitor event.")
            cases.append(dict(window=window,worker_connection=a["worker_id"],outcomes=dict(Counter(r["status"] for r in terminal)),
                              q15_cleanup_count=sum(r["query"]==15 and r["q15_independent_absence"] and
                                                    r["q15_independent_lock_free"] for r in terminal),
                              closure=b["closure"],observations=len(terminal), start=a,end=b,
                              resource_samples=len(resource),resource_sha256=fingerprint(path_resources),
                              minimum_disk_bytes=min(r["free_disk"] for r in resource),
                              minimum_memory_bytes=min(r["available_memory"] for r in resource)))
    feasibility.formal.eq.write_json(destination/"feasibility-results.json",dict(manifest=saved,segments=segments,
                                      windows=cases,journal_sha256=fingerprint(path)))
    feasibility.formal.eq.write_json(destination/"plot-ready.json",[
        dict(window_id=c["window"]["window_id"],scale=c["window"]["scale"],stage=c["window"]["stage"],
             **c["end"]["metrics"]) for c in cases])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir",type=Path)
    parser.add_argument("--output-dir",type=Path)
    args=parser.parse_args()
    export(args.run_dir,args.output_dir)
