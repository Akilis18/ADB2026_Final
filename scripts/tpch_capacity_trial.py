"""Prepare or, only with separate authorization, run one bounded SF 1 trial."""

import argparse
from contextlib import closing, contextmanager
import ctypes
from datetime import datetime, timezone
from hashlib import sha256
from itertools import zip_longest
import json
import os
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter

if __package__:
    from . import tpch_variants as variants
else:
    import tpch_variants as variants


original = variants.original
TARGETS = variants.SF1_TARGETS
ROOT = original.ROOT / "build" / "m4" / "sf1"
MANIFEST = "a648ec6c15220f922b778ca27b5466414787e63ad2ae3e78b606efce1a93c969"
REFERENCE = "98e823121d5159f8b1ba08d7f3ec381386a10554e478a594b0264df8a0348e0f"
QUALIFICATION = "92c9af7f0174d290a1d9c352328c236da990a3ffcecd1c731ef70cbf1595b4e8"
GIB = 1024**3
RESOURCE_FLOORS = {"start_disk": 30 * GIB, "stop_disk": 15 * GIB,
                   "start_memory": 4 * GIB, "stop_memory": 2 * GIB, "scratch": 8 * GIB}
MAX_BATCH_ROWS = 500
MAX_BATCH_BYTES = 4 * 1024**2
ORDER_WINDOW = 2048
MEMBER_CAP = 7
COUNTS = {"region": 5, "nation": 25, "supplier": 10000, "customer": 150000,
          "part": 200000, "partsupp": 800000, "orders": 1500000, "lineitem": 6001215}


def require_trial(scale, stage, schema, operation, approved, admin_empty):
    if scale != "1" or stage not in TARGETS or TARGETS[stage] != schema:
        raise ValueError("Use the exact SF 1 S0 or S1 trial target.")
    if operation in {"load", "verify"} and not approved:
        raise ValueError("The SF 1 live trial requires separate authorization.")
    if operation == "load" and not admin_empty:
        raise ValueError("A fresh administrator confirmation of an empty schema is required.")


def accepted_source():
    data, _, manifest, digest = original.artifacts("1", include_queries=True)
    reports = original.REPORTS / "sf1"
    verified = reports / "verify.json"
    qualified = reports / "qualification.json"
    if (digest, original.describe_file(verified)["sha256"], original.describe_file(qualified)["sha256"]) != (
        MANIFEST, REFERENCE, QUALIFICATION
    ):
        raise ValueError("The accepted SF 1 manifest or reference report changed.")
    expected = json.loads(verified.read_text(encoding="utf-8"))
    qualification = json.loads(qualified.read_text(encoding="utf-8"))
    if (expected["status"], expected["schema"], expected["manifest_sha256"],
            expected["customers_without_orders"]) != ("PASS", original.TARGETS["1"], MANIFEST, 50004):
        raise ValueError("The reference report does not identify the accepted SF 1 population.")
    if ({name: entry["rows"] for name, entry in expected["content"].items()} != COUNTS
            or {name: entry["rows"] for name, entry in manifest["tables"].items()} != COUNTS):
        raise ValueError("Unexpected SF 1 source cardinalities.")
    if (qualification["status"] != "PASS" or qualification["manifest_sha256"] != MANIFEST
            or len(qualification["queries"]) != 22
            or any(entry["execution"] != "PASS" or entry["comparison"] != "PASS" or entry["warnings"]
                   for entry in qualification["queries"].values())):
        raise ValueError("The accepted SF 1 qualification evidence is incomplete.")
    return data, expected["content"]


def row_budget(row):
    # Two bytes per wire byte covers quoting and backslash escaping.
    return 4 + sum(4 + 2 * len(str(value).encode("utf-8")) for value in row)


def packet_batches(records, packet, row_limit=MAX_BATCH_ROWS, *, metrics=None):
    budget = min(MAX_BATCH_BYTES, packet // 2)
    batch = []
    size = 1024  # Conservative allowance for INSERT prefix and separators.
    if budget <= size or row_limit < 1:
        raise ValueError("Unusable packet or row batch limit.")
    for row in records:
        needed = row_budget(row)
        if needed + 1024 > budget:
            raise ValueError("One transformed row exceeds the safe packet budget.")
        if batch and (len(batch) >= row_limit or size + needed > budget):
            if metrics is not None:
                metrics["max_batch_rows"] = max(metrics["max_batch_rows"], len(batch))
                metrics["max_estimated_statement_bytes"] = max(metrics["max_estimated_statement_bytes"], size)
            yield batch
            batch, size = [], 1024
        batch.append(row)
        size += needed
    if batch:
        if metrics is not None:
            metrics["max_batch_rows"] = max(metrics["max_batch_rows"], len(batch))
            metrics["max_estimated_statement_bytes"] = max(metrics["max_estimated_statement_bytes"], size)
        yield batch


def floors(volumes, memory, scratch, *, initial):
    disk_limit = RESOURCE_FLOORS["start_disk" if initial else "stop_disk"]
    memory_limit = RESOURCE_FLOORS["start_memory" if initial else "stop_memory"]
    if min(volumes.values()) < disk_limit:
        raise ValueError("SF 1 disk floor breached.")
    if memory < memory_limit:
        raise ValueError("SF 1 available-memory floor breached.")
    if scratch > RESOURCE_FLOORS["scratch"]:
        raise ValueError("SF 1 verification scratch budget exceeded.")


def host_memory():
    memory = original.WindowsMemory()
    memory.length = original.ctypes.sizeof(memory)
    if not original.ctypes.windll.kernel32.GlobalMemoryStatusEx(original.ctypes.byref(memory)):
        raise original.ctypes.WinError()
    return memory.available


class ProcessMemory(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [
        (name, ctypes.c_size_t) for name in
        ("peak", "working_set", "peak_paged", "paged", "peak_nonpaged", "nonpaged",
         "pagefile", "peak_pagefile")
    ]


def process_memory():
    counters = ProcessMemory()
    counters.length = ctypes.sizeof(counters)
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    if not ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(kernel.GetCurrentProcess()), ctypes.byref(counters), counters.length
    ):
        raise ctypes.WinError()
    return counters.working_set


class ResourceMonitor:
    def __init__(self, directory, paths):
        self.directory = directory
        self.paths = paths
        self.last = 0
        self.samples = []
        self.peaks = {"scratch_bytes": 0, "process_working_set_bytes": 0}

    def sample(self, *, initial=False, force=False):
        now = perf_counter()
        if not (initial or force) and now - self.last < 5:
            return
        self.last = now
        volume_free = {name: shutil.disk_usage(path).free for name, path in self.paths.items()}
        memory = host_memory()
        scratch = sum(p.stat().st_size for p in self.directory.glob("comparison-*/*") if p.is_file())
        process_bytes = process_memory()
        self.peaks["scratch_bytes"] = max(self.peaks["scratch_bytes"], scratch)
        self.peaks["process_working_set_bytes"] = max(self.peaks["process_working_set_bytes"], process_bytes)
        self.samples.append({"free_bytes": volume_free, "available_memory_bytes": memory,
                             "scratch_bytes": scratch, "process_working_set_bytes": process_bytes})
        floors(volume_free, memory, scratch, initial=initial)


def common_key(table):
    names = [column[0] for column in table.columns]
    offsets = [names.index(key) for key in table.primary]
    return lambda row: (row[offsets[0]], row[offsets[1]] if len(offsets) == 2 else 0)


def compare_ordered(index, actual, table, tick):
    digest = sha256()
    count = 0
    expected = index.execute("SELECT row FROM expected ORDER BY k1,k2")
    for count, (want, have) in enumerate(zip_longest(expected, actual), 1):
        tick()
        if want is None or have is None or want[0] != original.row_bytes(have, table.columns):
            raise ValueError(f"{table.name}: reconstructed canonical row {count} differs.")
        digest.update(want[0])
    return {"rows": count, "ordered_canonical_sha256": digest.hexdigest()}


def compare_headers(index, actual, table, tick):
    # Consume wide and residual streams sequentially on the same session,
    # including uncommitted rows, without buffering either stream.
    count = 0
    with index:
        for count, header in enumerate(actual, 1):
            tick()
            updated = index.execute("UPDATE expected SET seen=1 WHERE k1=? AND k2=0 AND seen=0 AND row=?",
                                    (header[0], original.row_bytes(header, table.columns)))
            if updated.rowcount != 1:
                raise ValueError("Missing, inconsistent or overlapping reconstructed S1 header.")
        if index.execute("SELECT 1 FROM expected WHERE seen=0 LIMIT 1").fetchone():
            raise ValueError("One or more source order headers were not reconstructed.")
    digest = sha256()
    for (payload,) in index.execute("SELECT row FROM expected ORDER BY k1,k2"):
        tick()
        digest.update(payload)
    return {"rows": count, "ordered_canonical_sha256": digest.hexdigest()}


@contextmanager
def streaming_cursor(connection):
    cur = connection.cursor()
    try:
        yield cur
    finally:
        # Closing a connector cursor with unread rows raises and can hide
        # the mismatch or stop condition that interrupted a scan.
        if not connection.unread_result:
            cur.close()


def s1_headers(connection, orders):
    with streaming_cursor(connection) as cur:
        wide = variants.rows(cur, "SELECT * FROM wide_lineitem ORDER BY l_orderkey,l_linenumber")
        yield from variants.reconstructed_headers(wide, (), orders)
    with streaming_cursor(connection) as cur:
        fields = ", ".join(col[0] for col in orders.columns)
        yield from variants.rows(cur, f"SELECT {fields} FROM residual_orders ORDER BY o_orderkey")


def order_windows(connection):
    previous = 0
    while True:
        with closing(connection.cursor(buffered=True)) as cur:
            cur.execute("SELECT o_orderkey FROM nested_orders WHERE o_orderkey>%s "
                        f"ORDER BY o_orderkey LIMIT {ORDER_WINDOW}", (previous,))
            keys = cur.fetchall()
            if cur.warnings:
                raise ValueError("Warning while reading S0 order window.")
        if not keys:
            break
        end = keys[-1][0]
        yield previous, end
        previous = end


def s0_lines(connection, table, metrics, tick):
    columns = table.columns[1:]
    paths = variants.line_projection("o.`lines`", columns)
    names = ", ".join(f"jt.{col[0]}" for col in columns)
    for bounds in order_windows(connection):
        with streaming_cursor(connection) as cur:
            cur.execute("SELECT o_orderkey, `lines` FROM nested_orders "
                        "WHERE o_orderkey>%s AND o_orderkey<=%s ORDER BY o_orderkey", bounds)
            for key, document in cur:
                tick()
                lines = variants.decode_lines(key, document, columns)
                length = len(lines)
                if length > MEMBER_CAP:
                    raise ValueError("Stored S0 order exceeds the accepted SF 1 member cap.")
                size = len(variants.encode_lines(key, lines, columns).encode("utf-8"))
                metrics["documents"] += 1
                metrics["expanded_lines"] += length
                metrics["serialized_bytes"] += size
                metrics["max_array"] = max(metrics["max_array"], length)
                metrics["min_array"] = min(metrics.get("min_array", length), length)
                metrics["max_document_bytes"] = max(metrics["max_document_bytes"], size)
                metrics["min_document_bytes"] = min(metrics.get("min_document_bytes", size), size)
                metrics["empty_arrays"] += int(not lines)
            if cur.warnings:
                raise ValueError("Warning while decoding stored S0 documents.")
        with streaming_cursor(connection) as cur:
            cur.execute(f"SELECT o.o_orderkey, {names} FROM nested_orders o CROSS JOIN {paths} "
                        "WHERE o.o_orderkey>%s AND o.o_orderkey<=%s "
                        "ORDER BY o.o_orderkey,jt.l_linenumber", bounds)
            yield from cur
            if cur.warnings:
                raise ValueError("Warning while projecting typed S0 lines.")


def ordered_relation(connection, stage, table):
    name = {("s0", "orders"): "nested_orders", ("s1", "lineitem"): "wide_lineitem"}.get(
        (stage, table.name), table.name
    )
    fields = ", ".join(col[0] for col in table.columns)
    keys = ", ".join(table.primary)
    with streaming_cursor(connection) as cur:
        yield from variants.rows(cur, f"SELECT {fields} FROM {name} ORDER BY {keys}")


def verify(connection, stage, data, tables, expected, directory, tick, report, *, expected_customers=50004):
    content = report.setdefault("content", {})
    for table in tables:
        with TemporaryDirectory(prefix="comparison-", dir=directory) as scratch, closing(
            sqlite3.connect(Path(scratch) / "comparison.sqlite")
        ) as index:
            index.executescript("PRAGMA cache_size=-65536; PRAGMA temp_store=FILE; "
                                "CREATE TABLE expected(k1 INTEGER,k2 INTEGER,row BLOB NOT NULL,"
                                "seen INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(k1,k2)) WITHOUT ROWID;")
            key = common_key(table)

            def source_records():
                for row in variants.source_rows(data, table):
                    tick()
                    yield (*key(row), original.row_bytes(row, table.columns))

            with index:
                index.executemany("INSERT INTO expected(k1,k2,row) VALUES(?,?,?)", source_records())
            if stage == "s1" and table.name == "orders":
                result = compare_headers(index, s1_headers(connection, table), table, tick)
            elif stage == "s0" and table.name == "lineitem":
                stats = dict.fromkeys(("documents", "expanded_lines", "serialized_bytes",
                                       "max_array", "max_document_bytes", "empty_arrays"), 0)
                report["json"] = stats
                result = compare_ordered(index, s0_lines(connection, table, stats, tick), table, tick)
                if stats["expanded_lines"] != result["rows"]:
                    raise ValueError("S0 structural and typed extraction line counts differ.")
                for count, total, mean in (
                    ("documents", "expanded_lines", "average_array"),
                    ("documents", "serialized_bytes", "average_document_bytes"),
                ):
                    stats[mean] = stats[total] / stats[count]
            else:
                result = compare_ordered(index, ordered_relation(connection, stage, table), table, tick)
            if result != expected[table.name]:
                raise ValueError(f"{table.name}: comparison differs from accepted SF 1 hash or cardinality.")
            content[table.name] = result
    with closing(connection.cursor(buffered=True)) as cur:
        predicates = ("NOT EXISTS (SELECT 1 FROM orders o WHERE o.o_custkey=c.c_custkey)" if stage == "s2" else
                      "NOT EXISTS (SELECT 1 FROM nested_orders o WHERE o.o_custkey=c.c_custkey)" if stage == "s0" else
                      "NOT EXISTS (SELECT 1 FROM wide_lineitem w WHERE w.o_custkey=c.c_custkey) "
                      "AND NOT EXISTS (SELECT 1 FROM residual_orders r WHERE r.o_custkey=c.c_custkey)")
        cur.execute(f"SELECT COUNT(*) FROM customer c WHERE {predicates}")
        (report["customers_without_orders"],) = cur.fetchone()
        if report["customers_without_orders"] != expected_customers or cur.warnings:
            raise ValueError("Customer participation differs from the accepted reference.")


def load(connection, stage, schema, data, tables, originals, expected, counts, directory, tick, report,
         *, manifest_sha256=MANIFEST, expected_customers=50004, inspect_empty=None, rollback_only=False,
         late_rollback=False):
    if late_rollback and (not rollback_only or len(originals) != 8
                          or set(expected) != {table.name for table in originals}):
        raise ValueError("Late rollback requires a complete canonical reference.")
    with closing(connection.cursor(buffered=True)) as cur:
        if original.schema_objects(cur):
            raise ValueError("SF 1 target must be empty. No SF 1 recovery mode is available.")
        variants.inspect_empty_object_categories(cur)
        if inspect_empty is not None:
            inspect_empty(cur)
        cur.execute("SELECT @@max_allowed_packet")
        (packet,) = cur.fetchone()
        metrics = report["transformation"] = {"packet_budget": min(packet // 2, MAX_BATCH_BYTES),
                                               "member_cap": MEMBER_CAP,
                                               "max_batch_rows": 0,
                                               "max_estimated_statement_bytes": 0,
                                               "encoding_seconds": 0, "serialized_json_bytes": 0,
                                               "max_serialized_document_bytes": 0,
                                               "max_collection": 0, "empty_collections": 0}
        for table in tables:
            tick()
            cur.execute(table.ddl)
            report["created_tables"].append(table.name)
            if cur.warnings:
                raise ValueError(f"DDL warning: {original.warning_codes(cur)}")
        variants.inspect_variant(connection, stage, schema, tables, report)
        connection.commit()
        connection.start_transaction()
        transaction_started = perf_counter()
        if rollback_only:
            report["transaction_started_utc"] = datetime.now(timezone.utc).isoformat()
        try:
            for table in tables:
                detail = report["load"][table.name] = {"rows": 0, "insert_seconds": 0, "warnings": []}
                sql = f"INSERT INTO {table.name} VALUES ({', '.join('%s' for _ in table.columns)})"
                start = perf_counter()
                for batch in packet_batches(variants.transform(table.name, data, originals, metrics), packet,
                                            metrics=metrics):
                    tick()
                    before = perf_counter()
                    cur.executemany(sql, batch)
                    detail["insert_seconds"] += perf_counter() - before
                    detail["warnings"].extend(original.warning_codes(cur))
                    if detail["warnings"] or cur.rowcount != len(batch):
                        raise ValueError(f"Insert warning or affected-row mismatch in {table.name}.")
                    detail["rows"] += cur.rowcount
                detail["transform_and_insert_seconds"] = perf_counter() - start
                if detail["rows"] != counts[table.name]:
                    raise ValueError(f"Unexpected inserted rows in {table.name}.")
            start = perf_counter()
            if rollback_only:
                report["insertion_completed_utc"] = datetime.now(timezone.utc).isoformat()
                report["uncommitted_rows"] = {}
                for table in tables:
                    tick()
                    cur.execute(f"SELECT COUNT(*) FROM {table.name}")
                    (count,) = cur.fetchone()
                    report["uncommitted_rows"][table.name] = count
                    if count != counts[table.name] or cur.warnings:
                        raise ValueError(f"Uncommitted population differs for {table.name}.")
                if late_rollback:
                    verified_from = perf_counter()
                    report["precommit_verify_started_utc"] = datetime.now(timezone.utc).isoformat()
                    verify(connection, stage, data, originals, expected, directory, tick, report,
                           expected_customers=expected_customers)
                    report["precommit_verify_seconds"] = perf_counter() - verified_from
                    report["precommit_verify_completed_utc"] = datetime.now(timezone.utc).isoformat()
                tick(force=True)
                if late_rollback:
                    report["final_resource_check_utc"] = datetime.now(timezone.utc).isoformat()
                report["transaction"] = "rollback_requested"
                before = perf_counter()
                report["pre_rollback_transaction_seconds"] = before - transaction_started
                report["rollback_requested_utc"] = datetime.now(timezone.utc).isoformat()
                connection.rollback()
                report["rollback_seconds"] = perf_counter() - before
                report["transaction_seconds"] = perf_counter() - transaction_started
                report["rollback_acknowledged_utc"] = datetime.now(timezone.utc).isoformat()
                report["transaction"] = "intentionally_rolled_back"
                return
            verify(connection, stage, data, originals, expected, directory, tick, report,
                   expected_customers=expected_customers)
            report["precommit_verify_seconds"] = perf_counter() - start
            tick(force=True)
            with (directory / "commit-intent.json").open("x", encoding="utf-8") as stream:
                json.dump({"schema": schema, "manifest_sha256": manifest_sha256, "content": report["content"]}, stream)
                stream.flush()
                os.fsync(stream.fileno())
        except BaseException:
            if rollback_only and report["transaction"] == "rollback_requested":
                connection.close()
                report["transaction"] = "rollback_acknowledgment_uncertain"
                raise
            report["transaction"] = "rollback_requested"
            try:
                if connection.unread_result:
                    connection.close()
                    report["transaction"] = "rollback_by_disconnect_unconfirmed"
                else:
                    connection.rollback()
                    report["transaction"] = "rolled_back"
            except original.mysql.connector.Error:
                connection.close()
                report["transaction"] = "rollback_by_disconnect_unconfirmed"
            raise
        report["transaction"] = "commit_requested"
        start = perf_counter()
        connection.commit()
        report["commit_seconds"] = perf_counter() - start
        report["transaction"] = "committed"


def source_preflight():
    schema = original.TARGETS["1"]
    with closing(original.mysql.connector.connect(**original.connection_config(schema=schema))) as conn:
        conn.start_transaction(consistent_snapshot=True, readonly=True)
        with closing(conn.cursor(buffered=True)) as cur:
            cur.execute("SELECT DATABASE(),CURRENT_USER()")
            if cur.fetchone() != (schema, f"{original.ACCOUNT}@127.0.0.1"):
                raise ValueError("Incorrect authenticated SF 1 reference identity.")
            original.verify_structure(cur, original.schema_tables(), schema)
            cur.execute("SELECT COUNT(*) FROM orders o WHERE NOT EXISTS "
                        "(SELECT 1 FROM lineitem l WHERE l.l_orderkey=o.o_orderkey)")
            (empty,) = cur.fetchone()
            if cur.warnings:
                raise ValueError("Reference order participation query warned.")
    return empty


def session_counters(connection):
    with closing(connection.cursor(buffered=True)) as cur:
        cur.execute("SHOW SESSION STATUS WHERE Variable_name IN "
                    "('Created_tmp_disk_tables','Created_tmp_tables','Sort_merge_passes')")
        return {name: int(value) for name, value in cur.fetchall()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["plan", "load", "verify"])
    parser.add_argument("--scale-factor", required=True)
    parser.add_argument("--stage", choices=TARGETS, required=True)
    parser.add_argument("--schema", required=True)
    parser.add_argument("--approved-live-trial", action="store_true")
    parser.add_argument("--admin-confirmed-empty", action="store_true")
    args = parser.parse_args()
    try:
        require_trial(args.scale_factor, args.stage, args.schema, args.operation,
                      args.approved_live_trial, args.admin_confirmed_empty)
    except ValueError as error:
        parser.error(str(error))
    stage, schema = args.stage, args.schema
    directory = ROOT / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + f"-{stage}-{args.operation}")
    directory.mkdir(parents=True)
    report = {"scale": "1", "stage": stage, "schema": schema, "operation": args.operation,
              "manifest_sha256": MANIFEST, "reference_sha256": REFERENCE, "qualification_sha256": QUALIFICATION,
              "created_tables": [], "load": {}, "transaction": "not_started"}
    start = perf_counter()
    try:
        data, expected = accepted_source()
        report["expected_content"] = expected
        originals = original.schema_tables()
        tables = variants.definitions(stage, original.ROOT / "sql" / "variants" / stage / "schema.sql")
        report["source_orders_without_lines"] = empty = source_preflight()
        counts = {table.name: COUNTS[table.name] for table in originals[:6]}
        counts.update({"nested_orders": COUNTS["orders"]} if stage == "s0" else
                      {"wide_lineitem": COUNTS["lineitem"], "residual_orders": empty})
        report["expected_physical_rows"] = counts
        if args.operation != "plan":
            with variants.variant_session(stage, schema, report.setdefault("lock", {}), scale="1") as conn:
                with closing(conn.cursor(buffered=True)) as cur:
                    cur.execute("SET SESSION information_schema_stats_expiry=0")
                    cur.execute("SELECT @@datadir,@@tmpdir,@@innodb_redo_log_capacity,@@innodb_buffer_pool_size,"
                                "@@max_allowed_packet,@@transaction_isolation,@@sql_mode")
                    datadir, tmpdir, redo, buffer_pool, packet, isolation, mode = cur.fetchone()
                    report["mysql"] = dict(datadir=datadir, tmpdir=tmpdir, redo_capacity=redo,
                                           buffer_pool=buffer_pool, packet=packet, isolation=isolation, mode=mode)
                volume_paths = {"mysql": Path(datadir).anchor, "workspace": directory}
                for i, path in enumerate(tmpdir.split(";"), 1):
                    volume_paths[f"mysql_tmp_{i}"] = Path(path).anchor
                if not all(volume_paths.values()):
                    raise ValueError("MySQL data and temporary volumes must resolve to local volume roots.")
                monitor = ResourceMonitor(directory, volume_paths)
                report["resource_samples"] = monitor.samples
                report["sampled_peaks"] = monitor.peaks
                monitor.sample(initial=True)
                report["resources_before"] = original.recovery_resources(conn, directory)
                report["session_counters_before"] = session_counters(conn)
                conn.commit()
                if args.operation == "load":
                    load(conn, stage, schema, data, tables, originals, expected, counts, directory, monitor.sample, report)
                else:
                    conn.start_transaction(consistent_snapshot=True, readonly=True)
                    variants.inspect_variant(conn, stage, schema, tables, report)
                    checkpoint = perf_counter()
                    verify(conn, stage, data, originals, expected, directory, monitor.sample, report)
                    report["postcommit_verify_seconds"] = perf_counter() - checkpoint
                variants.collect_metrics(conn, stage, tables, report, tick=monitor.sample)
                if report["physical_rows"] != counts:
                    raise ValueError("Physical counts differ from the SF 1 trial contract.")
                monitor.sample(force=True)
                report["resources_after"] = original.recovery_resources(conn, directory)
                report["session_counters_after"] = session_counters(conn)
        report["status"] = "PASS"
    except (ValueError, ArithmeticError, KeyError, OSError, sqlite3.Error, original.mysql.connector.Error,
            KeyboardInterrupt) as error:
        report.update(status="FAIL", error=original.error_summary(error) or type(error).__name__)
    report["wall_seconds"] = perf_counter() - start
    with (directory / "report.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, default=original.canonical, indent=2)
        stream.write("\n")
    print(f"[{report['status']}] {report.get('error', args.operation)} | {directory / 'report.json'}")
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
