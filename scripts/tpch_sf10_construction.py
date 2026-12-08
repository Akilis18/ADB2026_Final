"""Guarded SF 10 construction and isolated rollback rehearsal adapters."""

import argparse
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from itertools import islice, takewhile
import json
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter

if __package__:
    from . import tpch_capacity_trial as capacity, tpch_experiment_plan as plan
else:
    import tpch_capacity_trial as capacity
    import tpch_experiment_plan as plan

original = capacity.original
variants = capacity.variants
REHEARSAL = "tpch_s1_rollback_rehearsal"
LATE_REHEARSAL = "tpch_s1_late_rollback_rehearsal"
LATE_GATE_OPEN = False
LATE_START_GIB = 40
LATE_STOP_GIB = 30
LATE_SCRATCH_GIB = 4
REHEARSAL_ORDERS = 250_000
REHEARSAL_LINES = 1_000_049
LIVE_GATE_OPEN = False
REHEARSAL_GATE_OPEN = False
STEPS = {"s0": ("s2",), "s1": ("s2", "s0"), "s2": ()}
LOAD_START_GIB = {"s2": 137, "s0": 117, "s1": 97}


def require_operation(operation, stage, schema, scale, approval):
    if operation == "rehearse-late":
        if (stage, schema, scale) != ("s1", LATE_REHEARSAL, "1"):
            raise ValueError("Invalid isolated late rehearsal target.")
        if not approval or not LATE_GATE_OPEN:
            raise ValueError("The late rehearsal requires separate authorization.")
        return
    if operation == "rehearse":
        if (stage, schema, scale) != ("s1", REHEARSAL, "1"):
            raise ValueError("Invalid isolated SF 1 rehearsal target.")
        if not approval or not REHEARSAL_GATE_OPEN:
            raise ValueError("The isolated rehearsal requires separate authorization.")
        return
    else:
        plan.require_target(scale, stage, schema)
    if operation != "profile" and (not approval or not LIVE_GATE_OPEN):
        raise ValueError("Live construction, reconciliation and rehearsal are disabled pending gate review.")


def read_bound(path, fingerprint):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != fingerprint:
        raise ValueError(f"Pinned evidence hash does not match {path.name}.")
    return raw


def source_profile(data, originals, directory, tick):
    """Build expected content independently from approved flat source bytes."""
    content = {}
    for table in originals:
        with TemporaryDirectory(prefix="comparison-", dir=directory) as temp, closing(
                sqlite3.connect(Path(temp) / "source.sqlite")) as db:
            db.executescript("PRAGMA cache_size=-65536; PRAGMA temp_store=FILE; "
                             "CREATE TABLE ct(k1 INTEGER,k2 INTEGER,row BLOB,PRIMARY KEY(k1,k2)) WITHOUT ROWID;")
            key = capacity.common_key(table)

            def records():
                for row in variants.source_rows(data, table):
                    tick()
                    yield (*key(row), original.row_bytes(row, table.columns))

            with db:
                db.executemany("INSERT INTO ct VALUES(?,?,?)", records())
            count = 0
            digest = sha256()
            for count, (row,) in enumerate(db.execute("SELECT row FROM ct ORDER BY k1,k2"), 1):
                tick()
                digest.update(row)
            content[table.name] = {"rows": count, "ordered_canonical_sha256": digest.hexdigest()}
    headers, lines = originals[-2:]
    empty = 0
    for _, members in variants.order_groups(variants.source_rows(data, headers), variants.source_rows(data, lines),
                                             member_cap=capacity.MEMBER_CAP):
        tick()
        empty += not members
    customer = next(t for t in originals if t.name == "customer")
    # One bit per approved key, using disk-backed membership and streaming updates.
    with TemporaryDirectory(prefix="comparison-", dir=directory) as temp, closing(
            sqlite3.connect(Path(temp) / "participation.sqlite")) as db:
        db.executescript("PRAGMA cache_size=-65536; CREATE TABLE customer(k INTEGER PRIMARY KEY, seen INTEGER);")

        def customer_keys():
            for row in variants.source_rows(data, customer):
                tick()
                yield (row[0],)

        with db:
            db.executemany("INSERT INTO customer VALUES(?,0)", customer_keys())
            for row in variants.source_rows(data, headers):
                tick()
                if db.execute("UPDATE customer SET seen=1 WHERE k=?", (row[1],)).rowcount != 1:
                    raise ValueError("Source order references an unknown customer.")
        orderless = db.execute("SELECT COUNT(*) FROM customer WHERE seen=0").fetchone()[0]
    return {"content": content, "zero_line_orders": empty, "customers_without_orders": orderless}


def stored_counts(stage, profile):
    counts = {name: item["rows"] for name, item in profile["content"].items()}
    if stage == "s2":
        return counts
    orders, lines = counts.pop("orders"), counts.pop("lineitem")
    if stage == "s0":
        counts["nested_orders"] = orders
    elif stage == "s1":
        counts.update(wide_lineitem=lines, residual_orders=profile["zero_line_orders"])
    else:
        raise ValueError("Unknown construction stage.")
    return counts


def classify(inventory, planned, counts, verified):
    if not inventory:
        return "empty_schema"
    if set(inventory) != set(planned):
        return "partial_or_unexpected_ddl"
    if counts == dict.fromkeys(planned, 0):
        return "empty_tables_rollback_compatible"
    if counts == planned and verified:
        return "complete_verified_population"
    return "inconsistent_or_unverified_population"


@contextmanager
def session(stage, schema, evidence, *, rehearsal=False, write=False):
    allowed = ({REHEARSAL, LATE_REHEARSAL} if stage == "s1" else set()) if rehearsal else {plan.TARGETS.get(stage)}
    if not schema or schema not in allowed:
        raise ValueError("Connection refused for nonexperimental target.")
    with closing(original.mysql.connector.connect(**original.connection_config(schema=schema))) as conn:
        with closing(conn.cursor(buffered=True)) as cur:
            cur.execute("SELECT DATABASE(),CURRENT_USER(),@@foreign_key_checks,@@sql_mode")
            target, user, fk, mode = cur.fetchone()
            if (target, user, fk) != (schema, f"{original.ACCOUNT}@127.0.0.1", 1) or not (
                    {"STRICT_TRANS_TABLES", "STRICT_ALL_TABLES"} & set(mode.split(","))):
                raise ValueError("Unexpected target, loader identity, FK checking or SQL mode.")
            cur.execute("SELECT DEFAULT_CHARACTER_SET_NAME,DEFAULT_COLLATION_NAME FROM information_schema.SCHEMATA "
                        "WHERE SCHEMA_NAME=DATABASE()")
            if cur.fetchone() != ("utf8mb4", original.COLLATION):
                raise ValueError("Unexpected target character set or collation.")
            cur.execute("SELECT @@datadir,@@tmpdir")
            datadir, tempdir = cur.fetchone()
            roots = {Path(p).anchor.lower() for p in (datadir, *tempdir.split(";"), str(plan.ROOT))}
            if len(roots) != 1 or not all(roots):
                raise ValueError("Shared-volume resource policy does not cover the current data or temporary volumes.")
            if write:
                cur.execute("SELECT @@partial_revokes")
                literal = schema if cur.fetchone()[0] else schema.replace("_", "\\_")
                cur.execute("SHOW GRANTS")
                quoted = chr(96)
                required = (f"GRANT SELECT, INSERT, CREATE, REFERENCES ON {quoted}{literal}{quoted}.* "
                            f"TO {quoted}{original.ACCOUNT}{quoted}@{quoted}127.0.0.1{quoted}")
                if (required,) not in cur.fetchall():
                    raise ValueError("Required exact-schema loader grant is missing.")
            cur.execute("SET SESSION lock_wait_timeout=30")
            cur.execute("SET SESSION innodb_lock_wait_timeout=30")
            cur.execute("SET SESSION information_schema_stats_expiry=0")
            marker = f"{schema}:m5"
            cur.execute("SELECT GET_LOCK(%s,5)", (marker,))
            if cur.fetchone() != (1,):
                raise ValueError("The target is locked by another project operation.")
            evidence.update(name=marker, acquired=True)
            conn.commit()
        try:
            yield conn
        finally:
            if conn.unread_result or not conn.is_connected():
                conn.close()
                evidence["release_by_disconnect"] = True
            else:
                conn.rollback()
                with closing(conn.cursor(buffered=True)) as cur:
                    cur.execute("SELECT RELEASE_LOCK(%s)", (marker,))
                    evidence["released"] = cur.fetchone() == (1,)


def inspect_empty(cur):
    cur.execute("SELECT ID FROM performance_schema.processlist "
                "WHERE DB=DATABASE() AND ID<>CONNECTION_ID() AND COMMAND<>'Sleep'")
    if cur.fetchall():
        raise ValueError("Another visible target operation is active.")


def table_counts(conn, tables):
    counts = {}
    with closing(conn.cursor(buffered=True)) as cur:
        for table in tables:
            cur.execute(f"SELECT COUNT(*) FROM {table.name}")
            counts[table.name] = cur.fetchone()[0]
    return counts


def reconcile(conn, stage, schema, tables, planned, full_verify, report):
    conn.start_transaction(consistent_snapshot=True, readonly=True)
    with closing(conn.cursor(buffered=True)) as cur:
        inventory = [row[0] for row in original.schema_objects(cur)]
    report["objects"] = inventory
    if set(inventory) != set(planned):
        return classify(inventory, planned, {}, False)
    variants.inspect_variant(conn, stage, schema, tables, report)
    report["physical_rows"] = counts = table_counts(conn, tables)
    verified = counts == planned
    if verified:
        full_verify()
    return classify(inventory, planned, counts, verified)


def rehearsal_input(data, target, tick):
    """Copy accepted dimensions and the first 250,000 complete SF 1 orders."""
    counts = {k: v for k, v in capacity.COUNTS.items() if k not in {"orders", "lineitem"}}
    for name in counts:
        tick()
        shutil.copyfile(data / f"{name}.tbl", target / f"{name}.tbl")
    end = count = 0
    with (data / "orders.tbl").open("rb") as src, (target / "orders.tbl").open("xb") as dst:
        for count, row in enumerate(islice(src, REHEARSAL_ORDERS), 1):
            tick()
            end = int(row.partition(b"|")[0])
            dst.write(row)
    if count != REHEARSAL_ORDERS:
        raise ValueError("Rehearsal source order prefix is incomplete.")
    lines = 0
    with (data / "lineitem.tbl").open("rb") as src, (target / "lineitem.tbl").open("xb") as dst:
        for row in takewhile(lambda row: int(row.partition(b"|")[0]) <= end, src):
            tick()
            dst.write(row)
            lines += 1
    return {**counts, "wide_lineitem": lines, "residual_orders": 0}


def monitor_for(directory, *, start_gib=54, stop_gib=30, scratch_gib=16):
    # Stage A2 inspection confirmed a shared Windows data/workspace/temp volume.
    drive = Path(directory).anchor
    last, minimum, observations = 0, None, []

    def tick(*, force=False, require_start=False):
        nonlocal last, minimum
        now = perf_counter()
        if not force and minimum is not None and now - last < 5:
            return
        last = now
        free, memory = shutil.disk_usage(drive).free, capacity.host_memory()
        scratch = sum(p.stat().st_size for p in directory.glob("comparison-*/*") if p.is_file())
        observations.append({"disk_free": free, "memory_available": memory, "scratch_bytes": scratch,
                             "runner_working_set": capacity.process_memory()})
        starting = minimum is None or require_start
        limit = (start_gib if starting else stop_gib) * plan.GIB
        if free < limit or memory < (8 if starting else 4) * plan.GIB or scratch > scratch_gib * plan.GIB:
            raise ValueError("Construction resource floor or scratch ceiling breached.")
        minimum = free if minimum is None else min(minimum, free)

    return tick, observations


def execute(args, directory, report):
    late = args.operation == "rehearse-late"
    rehearsal = args.operation in {"rehearse", "rehearse-late"}
    stage, schema = args.stage, args.schema
    originals = original.schema_tables()
    tables = originals if stage == "s2" else variants.definitions(
        stage, original.ROOT / "sql" / "variants" / stage / "schema.sql")
    start_gib = LATE_START_GIB if late else 30 if rehearsal else LOAD_START_GIB[stage] if args.operation=="load" else 54
    stop_gib = LATE_STOP_GIB if late else 15 if rehearsal else 30
    scratch_gib = LATE_SCRATCH_GIB if late else 16
    report["resource_policy"] = {"start_disk_gib":start_gib,"stop_disk_gib":stop_gib,
                                 "start_memory_gib":8,"stop_memory_gib":4,"scratch_ceiling_gib":scratch_gib}
    tick, report["resources"] = monitor_for(directory, start_gib=start_gib, stop_gib=stop_gib, scratch_gib=scratch_gib)
    tick(force=True)
    if rehearsal:
        source, expected = capacity.accepted_source()
        report["manifest_sha256"] = capacity.MANIFEST
        with session(stage, schema, report.setdefault("lock", {}), rehearsal=True, write=True) as conn:
            with closing(conn.cursor(buffered=True)) as cur:
                if original.schema_objects(cur):
                    raise ValueError("Rehearsal target contains objects.")
                variants.inspect_empty_object_categories(cur)
                inspect_empty(cur)
                cur.execute("SHOW GRANTS")
                grants = [row[0] for row in cur.fetchall() if schema in row[0].replace("\\", "")]
                if len(grants) != 1 or "GRANT SELECT, INSERT, CREATE, REFERENCES ON " not in grants[0]:
                    raise ValueError("Unexpected privileges on the isolated rehearsal target.")
            with TemporaryDirectory(prefix="rehearsal-source-", dir=directory) as temp:
                data = source if late else Path(temp)
                if late:
                    counts = {name: count for name, count in capacity.COUNTS.items()
                              if name not in {"orders", "lineitem"}}
                    counts.update(wide_lineitem=capacity.COUNTS["lineitem"], residual_orders=0)
                    if sum(counts.values()) != 7_161_245 or sum(entry["rows"] for entry in expected.values()) != 8_661_245:
                        raise ValueError("Unexpected complete SF 1 population.")
                else:
                    counts = rehearsal_input(source, data, tick)
                    if counts["wide_lineitem"] != REHEARSAL_LINES:
                        raise ValueError("Rehearsal prefix differs from expected line cardinality.")
                report["expected_physical_rows"] = counts
                report["session_before"] = capacity.session_counters(conn)
                report["mysql_resources_before"] = original.recovery_resources(conn, directory)
                if late:
                    tick(force=True, require_start=True)
                capacity.load(conn, stage, schema, data, tables, originals, expected if late else {},
                              counts, directory, tick, report,
                              inspect_empty=inspect_empty, rollback_only=True, late_rollback=late)
            report["session_after"] = capacity.session_counters(conn)
            report["mysql_resources_after"] = original.recovery_resources(conn, directory)
        with session(stage, schema, report.setdefault("independent_lock", {}), rehearsal=True) as conn:
            conn.start_transaction(consistent_snapshot=True, readonly=True)
            variants.inspect_variant(conn, stage, schema, tables, report)
            report["physical_rows"] = table_counts(conn, tables)
            with closing(conn.cursor(buffered=True)) as cur:
                cur.execute("SELECT TABLE_NAME,DATA_LENGTH,INDEX_LENGTH,DATA_FREE "
                            "FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME")
                report["post_rollback_allocation"] = cur.fetchall()
                inspect_empty(cur)
                variants.inspect_empty_object_categories(cur)
            if any(report["physical_rows"].values()):
                raise ValueError("Rehearsal unexpectedly left committed rows.")
        if not all(report[key].get("released") for key in ("lock", "independent_lock")):
            raise ValueError("Both rehearsal advisory-lock releases must be confirmed.")
        tick(force=True)
        return

    raw = read_bound(args.manifest, args.manifest_sha256)
    digest = plan.source_manifest(raw, args.manifest_sha256)
    plan.verify_source_files(raw, args.data_directory, args.manifest.parent)
    report["manifest_sha256"] = digest
    if args.operation == "profile":
        report.update(source_profile(args.data_directory, originals, directory, tick))
        declared = {k: v["rows"] for k, v in json.loads(raw)["tables"].items()}
        if {k: v["rows"] for k, v in report["content"].items()} != declared:
            raise ValueError("Canonical source counts differ from the pinned manifest.")
        return
    profile = json.loads(read_bound(args.profile, args.profile_sha256))
    if profile["manifest_sha256"] != digest or profile["status"] != "PASS" or profile["operation"] != "profile":
        raise ValueError("Source profile is not bound to the accepted input.")
    counts = stored_counts(stage, profile)
    for predecessor in STEPS[stage] if args.operation == "load" else ():
        path, fingerprint = args.predecessors[predecessor]
        evidence = json.loads(read_bound(Path(path), fingerprint))
        if ((evidence["stage"], evidence["schema"], evidence["operation"], evidence["status"])
                != (predecessor, plan.TARGETS[predecessor], "verify", "PASS")
                or evidence["manifest_sha256"] != digest or evidence["content"] != profile["content"]
                or not evidence["lock"]["released"]):
            raise ValueError("Required predecessor verification evidence is missing.")
        report.setdefault("predecessor_sha256", {})[predecessor] = fingerprint
    report["expected_physical_rows"] = counts
    report["profile_sha256"] = args.profile_sha256
    with session(stage, schema, report.setdefault("lock", {}), write=args.operation=="load") as conn:
        report["mysql_resources_before"] = original.recovery_resources(conn,directory)
        report["session_before"] = capacity.session_counters(conn)
        def full_verify():
            capacity.verify(conn, stage, args.data_directory, originals, profile["content"], directory,
                            tick, report, expected_customers=profile["customers_without_orders"])

        if args.operation == "load":
            capacity.load(conn, stage, schema, args.data_directory, tables, originals, profile["content"], counts,
                          directory, tick, report, manifest_sha256=digest, inspect_empty=inspect_empty,
                          expected_customers=profile["customers_without_orders"])
        elif args.operation == "reconcile":
            report["reconciliation"] = reconcile(conn, stage, schema, tables, counts, full_verify, report)
        else:
            conn.start_transaction(consistent_snapshot=True, readonly=True)
            variants.inspect_variant(conn, stage, schema, tables, report)
            report["physical_rows"] = table_counts(conn, tables)
            if report["physical_rows"] != counts:
                raise ValueError("Target stored counts differ from the profile.")
            full_verify()
            variants.collect_metrics(conn, stage, tables, report, tick=tick)
        tick(force=True)
        report["mysql_resources_after"] = original.recovery_resources(conn,directory)
        report["session_after"] = capacity.session_counters(conn)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("profile","load","verify","reconcile","rehearse","rehearse-late"))
    parser.add_argument("--scale-factor", required=True)
    parser.add_argument("--stage", choices=plan.TARGETS, required=True)
    parser.add_argument("--schema", required=True)
    parser.add_argument("--approved-live-phase", action="store_true")
    parser.add_argument("--admin-confirmed-empty", action="store_true")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--data-directory", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--profile-sha256")
    parser.add_argument("--predecessor", nargs=3, action="append", metavar=("STAGE","REPORT","SHA256"), default=[])
    args = parser.parse_args()
    try:
        require_operation(args.operation, args.stage, args.schema, args.scale_factor, args.approved_live_phase)
        if args.operation in {"load", "rehearse", "rehearse-late"} and not args.admin_confirmed_empty:
            raise ValueError("Require fresh administrator empty-target confirmation.")
        if args.operation not in {"rehearse", "rehearse-late"} and not all((args.manifest,args.manifest_sha256,args.data_directory)):
            raise ValueError("Require manifest path, accepted hash and data directory.")
        if args.operation in {"load","verify","reconcile"} and not all((args.profile,args.profile_sha256)):
            raise ValueError("Require approved canonical source profile and hash.")
        args.predecessors = {stage:(path,digest) for stage,path,digest in args.predecessor}
    except ValueError as error:
        parser.error(str(error))
    directory = plan.ROOT / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + args.operation)
    directory.mkdir(parents=True)
    started = perf_counter()
    report = {k:getattr(args,k) for k in ("operation","stage","schema")}
    report.update(created_tables=[],load={},transaction="not_started",status="FAIL")
    report["implementation_sha256"] = original.describe_file(Path(__file__))["sha256"]
    try:
        execute(args,directory,report)
        report["status"] = "PASS"
    except (Exception, KeyboardInterrupt) as error:
        report["error"] = original.error_summary(error) or type(error).__name__
    finally:
        report["wall_seconds"] = perf_counter() - started
        if samples := report.get("resources"):
            report["sampled_extrema"] = {
                "minimum_free_bytes": min(s["disk_free"] for s in samples),
                "minimum_available_memory_bytes": min(s["memory_available"] for s in samples),
                "peak_scratch_bytes": max(s["scratch_bytes"] for s in samples),
                "peak_working_set_bytes": max(s["runner_working_set"] for s in samples),
            }
        with (directory/"report.json").open("x",encoding="utf-8") as stream:
            json.dump(report,stream,default=original.canonical,indent=2)
    print(f"[{report['status']}] {directory}")
    return int(report["status"]!="PASS")


if __name__ == "__main__":
    raise SystemExit(main())
