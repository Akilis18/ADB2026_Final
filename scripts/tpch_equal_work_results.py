"""Export completed one-client equal-work evidence without writing to the journal."""

import argparse
from collections import Counter
from contextlib import closing
from hashlib import file_digest
import json
from pathlib import Path
import sqlite3
from statistics import median

if __package__:
    from . import tpch_equal_work as equal
else:
    import tpch_equal_work as equal


def fingerprint(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def export(directory, destination):
    journal = (directory / "journal.sqlite3").resolve()
    with closing(sqlite3.connect(journal.as_uri() + "?mode=ro", uri=True)) as db:
        manifest = json.loads(db.execute("SELECT payload FROM manifest WHERE slot=1").fetchone()[0])
        events = [(kind, segment, subject, json.loads(payload)) for kind, segment, subject, payload in
                  db.execute("SELECT kind,segment,subject,payload FROM events ORDER BY seq")]
    schedule = manifest["manifest"]["schedule"]
    if (manifest["manifest"]["clients"] != 1 or len(schedule) != 18
            or equal.prefix(schedule, events) != len(schedule)):
        raise ValueError("A complete one-client journal is required.")

    completed, attempts, segments, cleanup = [], [], [], []
    expected = sum(len(run["workers"][0]["operations"]) for run in schedule)
    for kind, segment, subject, body in events:
        if kind in ("segment_start", "segment_end"):
            segments.append(dict(kind=kind, segment=segment, **body))
        elif kind == "worker_closed":
            cleanup.append(dict(worker=subject, segment=segment, **body))
        elif kind == "terminal":
            attempts.append(body)
        elif kind == "run_terminal":
            completed.append(body)

    if expected != 4158 or len(attempts) != expected or len(cleanup) != len(schedule):
        raise ValueError("Incomplete attempt or worker accounting.")
    for record in attempts:
        success = record["status"] == "PASS" and record["correctness_status"] == "PASS"
        timeout = (record["status"] == "TIMEOUT" and record.get("sql_error_code") == 3024
                   and "fetch_latency_ns" not in record)
        if not (success or timeout) or record["cleanup_status"] != "PASS":
            raise ValueError(f"Unaccepted terminal outcome for {record['attempt_id']}.")

    summaries = equal.run_summaries(completed)
    rows = []
    for item, prescribed in zip(completed, schedule, strict=True):
        run, metrics = item["run"], item["metrics"]
        if run != prescribed:
            raise ValueError("Run terminal state does not match its approved schedule.")
        records = [r for r in attempts if r["run_id"] == run["run"]]
        operations = run["workers"][0]["operations"]
        if len(records) != len(operations) or any(
                any(record[key] != value for key, value in operation.items())
                for record, operation in zip(records, operations, strict=True)):
            raise ValueError(f"Terminal operations are out of schedule order for {run['run']}.")
        outcomes = Counter(r["status"] for r in records)
        if (len(records) != metrics["offered"] or outcomes["PASS"] != metrics["correct"]
                or outcomes["TIMEOUT"] != metrics["timeouts"]):
            raise ValueError(f"Metrics disagree with terminal evidence for {run['run']}.")
        path = directory / f"{run['run']}-resources.jsonl"
        samples = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
        if any(s.get("status") in {"RESOURCE_STOP", "CANCEL_ERROR"} for s in samples):
            raise ValueError(f"Resource stop evidence for {run['run']}.")
        rows.append(dict(run_id=run["run"], scale=run["scale"], stage=run["stage"],
                         repetition=run["repetition"], unattempted=0, **metrics,
                         resource_samples=len(samples), resource_sha256=fingerprint(path),
                         minimum_disk_bytes=min(s["free_disk"] for s in samples),
                         minimum_memory_bytes=min(s["available_memory"] for s in samples)))
    relative = []
    for row in rows:
        base = next(r for r in rows if (r["scale"], r["stage"], r["repetition"])
                    == (row["scale"], "s2", row["repetition"]))
        prior = next(r for r in rows if (r["scale"], r["stage"], r["repetition"])
                     == ("0.01", row["stage"], row["repetition"]))
        relative.append(dict(run_id=row["run_id"], versus_matched_s2=row["successful_qps"]/base["successful_qps"],
                             versus_matched_pilot=row["successful_qps"]/prior["successful_qps"]))
    for group, summary in summaries.items():
        group_runs = [r for r in rows if f"{r['scale']}/{r['stage']}/1" == group]
        times = [r["total_operation_seconds"] for r in group_runs]
        summary["total_operation_seconds"] = dict(median=median(times), minimum=min(times), maximum=max(times))
        summary["timeouts"] = sum(r["timeouts"] for r in group_runs)
        summary["per_query_outcomes"] = {str(query): dict(Counter(
            r["status"] for r in attempts if r["query"] == query and f"{r['scale']}/{r['stage']}/1" == group))
            for query in range(1, 23)}
    q15 = [r for r in attempts if r["query"] == 15]
    if len(q15) != 189 or any(not all(r.get(k) for k in (
            "view_removed", "view_lock_released", "independent_q15_view_absent",
            "independent_q15_lock_owner")) for r in q15):
        raise ValueError("Missing or unverified Q15 lifecycle.")
    equal.formal.eq.write_json(destination / "formal-results.json", dict(
        journal_sha256=fingerprint(journal), manifest=manifest, runs=rows, groups=summaries,
        relative=relative, attempts=attempts, segments=segments, worker_cleanup=cleanup,
        totals=dict(offered=expected, admitted=len(attempts), unresolved=0, unattempted=0,
                    outcomes=dict(Counter(r["status"] for r in attempts)))))
    equal.formal.eq.write_json(destination / "plot-ready.json", dict(runs=rows, groups=summaries,
                                                                      relative=relative))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(args.run_directory, args.destination)
