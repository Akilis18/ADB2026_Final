"""Prepare offline SF 10 schedules. This entry point has no database adapter."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from itertools import cycle, islice
import json
from pathlib import Path
from random import Random
import re
from threading import Barrier, Lock
from time import perf_counter_ns

if __package__:
    from .validate_tpch import TABLES, describe_file, expected_rows
else:
    from validate_tpch import TABLES, describe_file, expected_rows

TARGETS = {"s0": "tpch_s0_sf10", "s1": "tpch_s1_sf10", "s2": "tpch_original_sf10"}
ROOT = Path(__file__).resolve().parents[1] / "build" / "m5"
SEED = 271828
QUERY_SEED = 1729
GIB = 1024**3


def require_target(scale, stage, schema, *, live=False):
    if scale != "10" or stage not in TARGETS or TARGETS[stage] != schema:
        raise ValueError("Expected the exact SF 10 experimental target.")
    if live:
        raise ValueError("Live execution is disabled pending separate authorization and adapter review.")


def source_manifest(raw, approved_sha256):
    digest = sha256(raw).hexdigest()
    if digest != approved_sha256:
        raise ValueError("Manifest does not match the explicitly supplied fingerprint.")
    manifest = json.loads(raw)
    if (manifest.get("scale_factor"), manifest.get("qgen_seed"), manifest.get("parameter_mode", "seeded")) != (
            "10", QUERY_SEED, "seeded"):
        raise ValueError("Expected the SF 10 seeded parameter manifest.")
    tables, queries = manifest.get("tables", {}), manifest.get("queries", {})
    if set(tables) != set(TABLES) or set(queries) != {str(i) for i in range(1, 23)}:
        raise ValueError("Expected eight relations and all 22 query artifacts.")
    for name, entry in tables.items():
        expected, rows = expected_rows(name, "10"), entry.get("rows")
        if type(rows) is not int or rows <= 0 or (expected is not None and rows != expected):
            raise ValueError(f"Invalid SF 10 cardinality for {name}.")
    for item in (*tables.values(), *queries.values(), *(q.get("parameter_log", {}) for q in queries.values())):
        if not re.fullmatch(r"[a-f0-9]{64}", item.get("sha256", "")):
            raise ValueError("Missing source or parameter SHA-256.")
    return digest


def verify_source_files(raw, data, query_dir):
    """Rehash bound local files without generating or normalizing artifacts."""
    manifest = json.loads(raw)
    for name, entry in manifest["tables"].items():
        if any(entry.get(key) != value for key, value in describe_file(data / f"{name}.tbl").items()):
            raise ValueError(f"Source artifact fingerprint mismatch for {name}.")
    for number, entry in manifest["queries"].items():
        stem = f"q{int(number):02}"
        if (any(entry.get(key) != value for key, value in describe_file(query_dir / f"{stem}.sql").items())
                or entry["parameter_log"] != describe_file(query_dir / f"{stem}.parameters.tsv")):
            raise ValueError(f"Query or parameter artifact fingerprint mismatch for {stem}.")


def plan(kind, repetitions, workers, seed=SEED, manifest_sha256=None):
    if kind not in {"latency", "throughput", "sensitivity"}:
        raise ValueError("Unknown experiment identity.")
    if not 1 <= repetitions <= 30 or workers not in (1, 4, 8) or (kind != "throughput" and workers != 1):
        raise ValueError("Unsupported repetition or concurrency.")
    stages = list(TARGETS)
    Random(seed).shuffle(stages)
    blocks = []
    for repetition in range(repetitions):
        rotation = repetition % len(stages)
        visit_order = stages[rotation:] + stages[:rotation]
        queries = [17, 20] if kind == "sensitivity" else list(range(1, 23))
        Random(seed + repetition).shuffle(queries)
        orders = []
        for worker in range(workers):
            offset = worker * len(queries) // workers
            orders.append(queries[offset:] + queries[:offset])
        blocks.append({"repetition": repetition + 1, "schema_order": visit_order, "worker_orders": orders})
    phases = ({"warmup_seconds": 300, "measurement_seconds": 1800} if kind == "throughput" else
              {"warmup_attempts_per_schema_query": 1})
    return {"scale": "10", "mode": "offline-preparation", "experiment": kind,
            "targets": TARGETS, "source_manifest_sha256": manifest_sha256,
            "schedule_seed": seed, "qgen_seed": QUERY_SEED, "workers": workers,
            "optimizer": "derived_merge=off" if kind == "sensitivity" else "captured common default",
            "statement_timeout_ms": 900_000, "repetitions": repetitions, "phases": phases, "schedule": blocks}


def check_preparation_floors(volume_free, memory):
    if not volume_free or min(volume_free.values()) < 150 * GIB or memory < 8 * GIB:
        raise ValueError("Resource snapshot is below the proposed shared-volume SF 10 planning floors.")


def write_report(path, report):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")


@contextmanager
def temporary_optimizer(get_setting, set_setting, replacement):
    previous = get_setting()
    try:
        set_setting(replacement)
        yield
    finally:
        set_setting(previous)


@contextmanager
def q15_lifecycle(lock, create, drop):
    """Exercise ownership and cleanup with injected offline operations."""
    with lock:
        create()
        try:
            yield
        finally:
            drop()


def observe(operation, query, *, clock=perf_counter_ns):
    started = clock()
    rows = 0
    try:
        for _ in operation(query):
            rows += 1
    except TimeoutError:
        return {"query": query, "status": "TIMEOUT", "partial_rows": rows,
                "attempt_elapsed_ns": clock() - started}
    except Exception as error:
        return {"query": query, "status": "ERROR", "partial_rows": rows,
                "error_class": type(error).__name__, "attempt_elapsed_ns": clock() - started}
    return {"query": query, "status": "PASS", "rows": rows, "fetch_latency_ns": clock() - started}


def simulate_workers(worker_orders, operation, *, attempts):
    """Exercise concurrent closed-loop workers with synthetic operations."""
    if not 1 <= attempts <= 1000 or len(worker_orders) not in (1, 4, 8) or not all(worker_orders):
        raise ValueError("Invalid offline simulation size.")
    start = Barrier(len(worker_orders))
    q15_lock = Lock()

    def run(worker, order):
        start.wait()
        return [observe(lambda n: operation(worker, n, q15_lock), query)
                for query in islice(cycle(order), attempts)]

    with ThreadPoolExecutor(max_workers=len(worker_orders)) as pool:
        jobs = [pool.submit(run, worker, order) for worker, order in enumerate(worker_orders)]
        return [job.result() for job in jobs]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale-factor", required=True)
    parser.add_argument("--stage", choices=TARGETS, required=True)
    parser.add_argument("--schema", required=True)
    parser.add_argument("--kind", choices=("latency", "throughput", "sensitivity"), required=True)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--data-directory", type=Path, default=ROOT.parents[1] / "data" / "sf10")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    try:
        require_target(args.scale_factor, args.stage, args.schema, live=args.live)
        if bool(args.manifest) != bool(args.manifest_sha256):
            raise ValueError("Provide both manifest path and accepted SHA-256.")
        digest = None
        if args.manifest:
            raw = args.manifest.read_bytes()
            digest = source_manifest(raw, args.manifest_sha256)
            verify_source_files(raw, args.data_directory, args.manifest.parent)
        report = plan(args.kind, args.repetitions, args.workers, args.seed, digest)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    ROOT.mkdir(parents=True, exist_ok=True)
    path = ROOT / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + args.kind + "-offline.json")
    write_report(path, report)
    print(f"Offline schedule: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
