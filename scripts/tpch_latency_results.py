"""Export completed D1 evidence without running any MySQL statements."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from statistics import median
if __package__:
    from . import tpch_formal_latency as d1
else:
    import tpch_formal_latency as d1


def summarize(entries, terminal):
    groups = {}
    for item in entries:
        if item["phase"] != "measured":
            continue
        key = (item["scale"], item["stage"], item["query"])
        groups.setdefault(key, []).append(terminal[item["attempt_id"]])
    summaries = {}
    for key, records in groups.items():
        passed = [r for r in records if r["status"]=="PASS" and r["correctness_status"]=="PASS"]
        fetch = [r["fetch_latency_ns"] for r in passed]
        ends = [r["operation_ns"] for r in passed]
        counts = Counter(r["status"] for r in records)
        scale, stage, query = key
        summaries[key] = dict(scale=scale,stage=stage,query=query,scheduled=len(records),attempted=len(records),
                              successful=len(passed),completion_rate=len(passed)/len(records),outcomes=dict(counts),
                              median_fetch_ns=median(fetch) if fetch else None,min_fetch_ns=min(fetch) if fetch else None,
                              max_fetch_ns=max(fetch) if fetch else None,median_operation_ns=median(ends) if ends else None)
    for (scale,stage,query), row in summaries.items():
        ref = summaries[(scale,"s2",query)]["median_fetch_ns"]
        row["relative_latency_design_over_s2"] = ratio(row["median_fetch_ns"],ref)
        row["speedup_of_s2_over_design"] = row["relative_latency_design_over_s2"]
        row["cross_scale_sf1_over_sf001"] = (ratio(row["median_fetch_ns"],summaries[("0.01",stage,query)]["median_fetch_ns"])
                                            if scale=="1" else None)
    for scale in ("0.01","1"):
        for query in range(1,23):
            group = [summaries[(scale,s,query)] for s in ("s0","s1","s2")]
            ranked = sorted((v for v in group if v["median_fetch_ns"] is not None),key=lambda v:v["median_fetch_ns"])
            for row in group:
                row["rank_among_successful"] = (1+sum(v["median_fetch_ns"]<row["median_fetch_ns"] for v in ranked)
                                                if row["median_fetch_ns"] is not None else None)
                row["ranked_groups"] = len(ranked)
    return list(summaries.values())


def ratio(a,b):
    return a/b if a is not None and b else None


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def export(directory):
    path = directory/"journal.sqlite3"
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("D1 journal integrity check failed.")
        saved = json.loads(conn.execute("SELECT payload FROM manifest WHERE slot=1").fetchone()[0])
        events = [(k,s,i,json.loads(p)) for k,s,i,p in conn.execute(
            "SELECT kind,segment,subject,payload FROM events ORDER BY seq")]
    entries = saved["entries"]
    count, checkpoint = d1.reconcile(entries,events)
    if (entries!=d1.accepted_schedule() or saved["schedule_sha256"]!=d1.digest(entries)
            or count!=528 or checkpoint["status"]!="COMPLETE"):
        raise ValueError("D1 must have 528 immutable terminal observations and an independent clean checkpoint.")
    terminals = {i:r for k,_,i,r in events if k=="terminal"}
    observations = [terminals[e["attempt_id"]] for e in entries]
    if any(r["status"]!="PASS" and "fetch_latency_ns" in r for r in observations):
        raise ValueError("Failed observations may not have a completed fetch time.")
    accounting = {}
    for phase in ("warmup","measured"):
        matches = [r for r in observations if r["phase"]==phase]
        accounting[phase] = dict(scheduled=len(matches),terminal=len(matches),outcomes=dict(Counter(r["status"] for r in matches)))
    summary = summarize(entries,terminals)
    q15 = [r for r in observations if r["query"]==15]
    resources = []
    hashes = {"journal.sqlite3":fingerprint(path)}
    for resource_log in sorted(directory.glob("*-resources.jsonl")):
        hashes[resource_log.name] = fingerprint(resource_log)
        resources.extend(dict(segment=resource_log.name.removesuffix("-resources.jsonl"),**json.loads(line))
                         for line in resource_log.read_text(encoding="utf8").splitlines())
    d1.formal.eq.write_json(directory/"formal-results.json",{
        "status":"PASS","manifest_sha256":d1.digest(saved),"manifest":saved,"raw_fingerprints":hashes,
        "accounting":accounting,"attempts":observations,"measured_summaries":summary,"q15":q15,"resources":resources,
        "segments":[dict(kind=k,segment=s,**p) for k,s,_,p in events if k in {"segment_start","checkpoint"}],
        "final_cleanup":checkpoint})
    d1.formal.eq.write_json(directory/"plot-ready.json",{
        "heatmap_relative_and_cross_scale":summary,
        "q15_lifecycle":[{k:r[k] for k in ("scale","stage","phase","repetition","view_lock_wait_ns","view_create_ns",
                                           "fetch_latency_ns","view_cleanup_ns","operation_ns")}
                         for r in q15 if r["phase"]=="measured" and r["status"]=="PASS"],
        "completion":[{k:r[k] for k in ("scale","stage","query","scheduled","successful","outcomes","completion_rate")} for r in summary]})


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir",type=Path)
    export(parser.parse_args().run_dir)
