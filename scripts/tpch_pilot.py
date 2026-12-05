"""Schema, loading, and exact integrity checks for the M2 MySQL pilot."""

import argparse
from contextlib import closing, contextmanager
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from hashlib import sha256
from itertools import batched, zip_longest
import json
from pathlib import Path
import re
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter

from dotenv import dotenv_values
import mysql.connector

if __package__:
    from .generate_tpch import ROOT, SEED, output_paths
    from .validate_tpch import describe_file, expected_rows
else:
    from generate_tpch import ROOT, SEED, output_paths
    from validate_tpch import describe_file, expected_rows


SCALE = "0.01"
SCHEMA = "tpch_original_sf001"
TARGETS = {SCALE: SCHEMA, "1": "tpch_original_sf1"}
QUALIFICATION_MANIFEST = "a648ec6c15220f922b778ca27b5466414787e63ad2ae3e78b606efce1a93c969"
SECONDARY = {
    "nation": ("fk_nation_region", ("n_regionkey",)),
    "supplier": ("fk_supplier_nation", ("s_nationkey",)),
    "customer": ("fk_customer_nation", ("c_nationkey",)),
    "partsupp": ("fk_partsupp_supplier", ("ps_suppkey",)),
    "orders": ("fk_orders_customer", ("o_custkey",)),
    "lineitem": ("fk_lineitem_partsupp", ("l_partkey", "l_suppkey")),
}
ACCOUNT = "tpch_m2_loader"
COLLATION = "utf8mb4_0900_bin"
DDL = ROOT / "sql" / "original" / "schema.sql"
REPORTS = ROOT / "build" / "m2"
TABLE_ORDER = ("region", "part", "nation", "supplier", "customer", "partsupp", "orders", "lineitem")
COUNTS = dict(zip(TABLE_ORDER, (5, 2000, 25, 100, 1500, 8000, 15000, 60175), strict=True))


@dataclass(frozen=True)
class Table:
    name: str
    ddl: str
    columns: tuple
    primary: tuple
    foreign: tuple


def schema_tables():
    tables = []
    for statement in DDL.read_text(encoding="ascii").split(";"):
        if not statement.strip():
            continue
        name, body = re.fullmatch(
            rf"CREATE TABLE ([a-z]+) \((.*)\) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE={COLLATION}",
            statement.strip(), re.DOTALL,
        ).groups()
        columns = tuple(re.findall(r"^    (\w+) (INT|DATE|(?:VAR)?CHAR\(\d+\)|DECIMAL\(15,2\)) "
                                   r"(NOT NULL|NULL),?$", body, re.MULTILINE))
        primary = tuple(re.search(r"PRIMARY KEY \(([^)]+)\)", body)[1].split(", "))
        foreign = tuple((fk, tuple(cols.split(", ")), parent, tuple(refs.split(", ")))
                        for fk, cols, parent, refs in re.findall(
                            r"CONSTRAINT (\w+) FOREIGN KEY \(([^)]+)\)\s+REFERENCES (\w+) \(([^)]+)\)", body
                        ))
        if len(columns) + len(foreign) + 1 != len(re.split(r",\n(?=    \S)", body.strip("\n"))):
            raise ValueError(f"Unrecognized DDL in {name}")
        tables.append(Table(name, statement.strip(), columns, primary, foreign))
    if tuple(table.name for table in tables) != TABLE_ORDER:
        raise ValueError("Unexpected table creation order")
    return tables


def record(line, table):
    if not line.endswith("|\n"):
        raise ValueError("expected a trailing pipe and newline")
    values = line[:-2].split("|")
    if len(values) != len(table.columns):
        raise ValueError("unexpected field count")
    parsed = []
    for value, (_, kind, _) in zip(values, table.columns, strict=True):
        if kind == "INT":
            if not re.fullmatch(r"-?[0-9]+", value) or not -(2**31) <= int(value) < 2**31:
                raise ValueError("invalid signed INT")
            parsed.append(int(value))
        elif kind.startswith("DECIMAL"):
            if not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,2})?", value):
                raise ValueError("invalid DECIMAL(15,2)")
            parsed.append(Decimal(value))
        elif kind == "DATE":
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                raise ValueError("invalid DATE format")
            parsed.append(date.fromisoformat(value))
        else:
            width = int(kind.partition("(")[2][:-1])
            if not value.isprintable() or len(value) > width:
                raise ValueError(f"invalid {kind} text")
            parsed.append(value)
    return tuple(parsed)


def source_rows(path, table):
    with path.open(encoding="ascii") as stream:
        for number, line in enumerate(stream, 1):
            try:
                yield record(line, table)
            except ValueError as error:
                raise ValueError(f"{path.name}:{number}: {error}") from error


def artifacts(scale=SCALE, *, include_queries=False):
    if scale not in TARGETS:
        raise ValueError("Unsupported M2 scale.")
    data, queries = output_paths(scale, False)
    manifest_path = queries / "artifact-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["scale_factor"] != scale:
        raise ValueError("Artifact scale does not match the requested database.")
    if scale == SCALE and (manifest["qgen_seed"], manifest["repeat_matches"]) != (SEED, True):
        raise ValueError("Expected the repeat-verified M1 pilot manifest and seed.")
    if scale == "1" and (manifest.get("parameter_mode"), manifest["qgen_seed"]) != ("qualification", None):
        raise ValueError("Expected a default-parameter SF 1 qualification manifest.")
    if set(manifest["tables"]) != set(TABLE_ORDER):
        raise ValueError("Manifest must declare exactly the eight original tables.")
    for name in TABLE_ORDER:
        entry = manifest["tables"][name]
        count = entry["rows"]
        expected = COUNTS[name] if scale == SCALE else expected_rows(name, scale)
        if not isinstance(count, int) or count <= 0 or (expected is not None and count != expected):
            raise ValueError(f"Unexpected row count in manifest for {name}")
        if any(entry.get(key) != val for key, val in describe_file(data / f"{name}.tbl").items()):
            raise ValueError(f"Manifest file size or hash mismatch for {name}")
    if include_queries:
        if set(manifest["queries"]) != {str(q) for q in range(1, 23)}:
            raise ValueError("Pilot manifest must cover Q1–Q22.")
        for q, entry in manifest["queries"].items():
            stem = f"q{int(q):02}"
            if (any(entry.get(k) != v for k, v in describe_file(queries / f"{stem}.sql").items())
                    or entry["parameter_log"] != describe_file(queries / f"{stem}.parameters.tsv")):
                raise ValueError(f"Raw SQL or parameter hash mismatch for {stem}")
    return data, queries, manifest, describe_file(manifest_path)["sha256"]


def require_target(scale, schema):
    if scale not in TARGETS or schema != TARGETS[scale]:
        raise ValueError(f"M2 requires an approved scale-to-schema mapping: {TARGETS}.")


def connection_config(env_file=ROOT / ".env", *, schema=SCHEMA):
    with env_file.open(encoding="utf-8-sig") as stream:
        env = dotenv_values(stream=stream, interpolate=False)
    if env.get("MYSQL_M2_USER") != ACCOUNT or not env.get("MYSQL_M2_PASSWORD"):
        raise ValueError("Set MYSQL_M2_USER and MYSQL_M2_PASSWORD locally after Workbench provisioning.")
    if env.get("MYSQL_HOST") != "127.0.0.1" or not re.fullmatch(r"[0-9]{1,5}", env.get("MYSQL_PORT") or ""):
        raise ValueError("M2 requires MYSQL_HOST=127.0.0.1 and a valid MYSQL_PORT.")
    port = int(env["MYSQL_PORT"])
    if not 1 <= port <= 65535:
        raise ValueError("MYSQL_PORT is outside 1–65535.")
    return dict(host="127.0.0.1", port=port, user=ACCOUNT, password=env["MYSQL_M2_PASSWORD"],
                database=schema, connection_timeout=5, get_warnings=True, allow_local_infile=False,
                charset="utf8mb4", collation=COLLATION)


@contextmanager
def pilot_session(scale, schema, lock_report=None):
    require_target(scale, schema)
    with closing(mysql.connector.connect(**connection_config(schema=schema))) as connection:
        with closing(connection.cursor(buffered=True)) as cur:
            cur.execute("SELECT DATABASE(), CURRENT_USER(), @@session.foreign_key_checks, @@session.sql_mode")
            selected, account, fk, mode = cur.fetchone()
            if selected != schema or account != f"{ACCOUNT}@127.0.0.1" or fk != 1:
                raise ValueError("Unexpected schema, authenticated account, or foreign_key_checks setting.")
            if not {"STRICT_TRANS_TABLES", "STRICT_ALL_TABLES"}.intersection(mode.split(",")):
                raise ValueError("Strict session SQL mode is required.")
            cur.execute("SELECT GET_LOCK(%s, 5)", (f"{schema}:m2",))
            if cur.fetchone() != (1,):
                raise ValueError("Another M2 operation has the pilot schema lock.")
            if lock_report is not None:
                lock_report.update(name=f"{schema}:m2", acquired=True, released=False)
            connection.commit()
        try:
            yield connection
        finally:
            if lock_report is not None and connection.in_transaction:
                # Keep the advisory lock until any outstanding DML rolls back.
                connection.rollback()
            if lock_report is not None and connection.is_connected():
                try:
                    with closing(connection.cursor(buffered=True)) as cur:
                        cur.execute("SELECT RELEASE_LOCK(%s)", (f"{schema}:m2",))
                        lock_report["released"] = cur.fetchone() == (1,)
                except mysql.connector.Error:
                    lock_report["released_by_connection_close"] = True


def schema_objects(cur):
    cur.execute("SELECT TABLE_NAME, TABLE_TYPE, ENGINE, TABLE_COLLATION FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA = DATABASE() ORDER BY TABLE_NAME")
    return cur.fetchall()


def verify_structure(cur, tables, schema=SCHEMA):
    if schema_objects(cur) != sorted((t.name, "BASE TABLE", "InnoDB", COLLATION) for t in tables):
        raise ValueError("Expected exactly the eight InnoDB tables with the approved collation.")
    all_indexes = {}
    for table in tables:
        cur.execute("SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, CHARACTER_SET_NAME, COLLATION_NAME, "
                    "COLUMN_DEFAULT, EXTRA "
                    "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                    "AND TABLE_NAME = %s ORDER BY ORDINAL_POSITION", (table.name,))
        expected = [(name, kind.lower(), "YES" if null == "NULL" else "NO",
                     "utf8mb4" if "CHAR" in kind else None, COLLATION if "CHAR" in kind else None,
                     None, "") for name, kind, null in table.columns]
        if cur.fetchall() != expected:
            raise ValueError(f"Column metadata differs for {table.name}")
        cur.execute("SELECT CONSTRAINT_NAME, COLUMN_NAME, REFERENCED_TABLE_SCHEMA, REFERENCED_TABLE_NAME, "
                    "REFERENCED_COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE "
                    "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s "
                    "ORDER BY CONSTRAINT_NAME, ORDINAL_POSITION", (table.name,))
        expected_keys = [("PRIMARY", column, None, None, None) for column in table.primary]
        for fk, cols, parent, refs in table.foreign:
            expected_keys.extend((fk, col, schema, parent, ref) for col, ref in zip(cols, refs, strict=True))
        if cur.fetchall() != sorted(expected_keys, key=lambda row: row[0].lower()):
            raise ValueError(f"Primary or foreign-key metadata differs for {table.name}")
        cur.execute("SELECT INDEX_NAME, NON_UNIQUE, SEQ_IN_INDEX, COLUMN_NAME "
                    "FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = DATABASE() "
                    "AND TABLE_NAME = %s ORDER BY INDEX_NAME, SEQ_IN_INDEX", (table.name,))
        all_indexes[table.name] = cur.fetchall()
    return all_indexes


class WindowsMemory(ctypes.Structure):
    _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD)] + [
        (name, ctypes.c_ulonglong) for name in (
            "total", "available", "page_total", "page_available",
            "virtual_total", "virtual_available", "extended",
        )
    ]


def recovery_resources(connection, scratch):
    memory = WindowsMemory()
    memory.length = ctypes.sizeof(memory)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise ctypes.WinError()
    with closing(connection.cursor(buffered=True)) as cur:
        cur.execute("SELECT @@datadir")
        volume = Path(cur.fetchone()[0]).anchor
        cur.execute("SHOW GLOBAL STATUS LIKE 'Innodb_os_log_written'")
        redo = cur.fetchone()
    return {
        "mysql_volume": volume, "mysql_volume_free": shutil.disk_usage(volume).free,
        "workspace_free": shutil.disk_usage(scratch).free, "physical_memory_available": memory.available,
        "server_redo_bytes_written": int(redo[1]) if redo else None,
    }


def require_recovery(scale, schema, operation, admin_metadata_checked):
    if (scale, schema, operation) != ("1", TARGETS["1"], "load"):
        raise ValueError("Empty-table recovery is restricted to load on tpch_original_sf1 at SF 1.")
    if not admin_metadata_checked:
        raise ValueError("Recovery requires confirmation of the administrator metadata check.")


def verify_recovery(cur, tables, schema, report):
    objects = schema_objects(cur)
    report["existing_objects"] = objects
    if objects != sorted((t.name, "BASE TABLE", "InnoDB", COLLATION) for t in tables):
        raise ValueError("Recovery requires exactly the approved eight base tables.")
    for kind in ("TRIGGER", "ROUTINE", "EVENT"):
        cur.execute(f"SELECT COUNT(*) FROM information_schema.{kind}S WHERE {kind}_SCHEMA = DATABASE()")
        if cur.fetchone() != (0,):
            raise ValueError(f"Unexpected {kind.lower()} in recovery schema.")
    cur.execute("SELECT ID FROM performance_schema.processlist WHERE DB=DATABASE() "
                "AND ID<>CONNECTION_ID() AND COMMAND<>'Sleep'")
    if cur.fetchall():
        raise ValueError("Another visible connection is active against the recovery schema.")
    report["preload_rows"] = {}
    for table in tables:
        # InnoDB REPEATABLE READ locking scans also block inserts into empty key ranges.
        cur.execute(f"SELECT COUNT(*) FROM {table.name} FORCE INDEX (PRIMARY) FOR SHARE")
        count = cur.fetchone()[0]
        report["preload_rows"][table.name] = count
        if count:
            raise ValueError(f"Recovery table {table.name} contains rows.")
    indexes = verify_structure(cur, tables, schema)
    for table in tables:
        expected = [("PRIMARY", 0, i, name) for i, name in enumerate(table.primary, 1)]
        if table.name in SECONDARY:
            index, cols = SECONDARY[table.name]
            expected.extend((index, 1, i, name) for i, name in enumerate(cols, 1))
        if sorted(indexes[table.name]) != sorted(expected):
            raise ValueError(f"Unexpected index definition in {table.name}.")
    cur.execute("SELECT TABLE_NAME, CONSTRAINT_NAME, CONSTRAINT_TYPE FROM information_schema.TABLE_CONSTRAINTS "
                "WHERE CONSTRAINT_SCHEMA = DATABASE()")
    expected = {(t.name, "PRIMARY", "PRIMARY KEY") for t in tables}
    expected.update((t.name, fk, "FOREIGN KEY") for t in tables for fk, *_ in t.foreign)
    if set(cur.fetchall()) != expected:
        raise ValueError("Unexpected additional or missing constraint in recovery schema.")
    cur.execute("SELECT UPDATE_RULE, DELETE_RULE FROM information_schema.REFERENTIAL_CONSTRAINTS "
                "WHERE CONSTRAINT_SCHEMA = DATABASE()")
    if any(rule not in {"RESTRICT", "NO ACTION"} for row in cur.fetchall() for rule in row):
        raise ValueError("Foreign-key referential actions differ from the accepted DDL.")
    cur.execute("SELECT @@GLOBAL.partial_revokes")
    partial_revokes = cur.fetchone()[0]
    cur.execute("SHOW GRANTS")
    grants = {row[0] for row in cur.fetchall()}
    grant_name = schema if partial_revokes else schema.replace("_", "\\_")
    grantee = f"`{ACCOUNT}`@`127.0.0.1`"
    required = {
        f"GRANT SELECT, INSERT, CREATE, REFERENCES ON `{grant_name}`.* TO {grantee}",
        f"GRANT DROP, CREATE VIEW ON `{schema}`.`m2_q15_revenue` TO {grantee}",
    }
    if not required.issubset(grants):
        raise ValueError("Required exact-schema and Q15 object grants are missing.")
    report["required_grants_verified"] = True
    report["schema_verified"] = True
    return indexes


def canonical(value):
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, date):
        return value.isoformat()
    if value is None or isinstance(value, (str, int)):
        return value
    raise ValueError(f"Unexpected result type {type(value).__name__}")


def row_bytes(row, columns):
    values = []
    for (_, kind, _), value in zip(columns, row, strict=True):
        if kind.startswith("CHAR(") and isinstance(value, str):
            value = value.rstrip(" ")
        elif kind.startswith("DECIMAL") and isinstance(value, Decimal):
            value = value.quantize(Decimal("0.01"))
        values.append(canonical(value))
    return json.dumps(values, ensure_ascii=True, separators=(",", ":")).encode("ascii") + b"\n"


def verify_content(connection, data, tables, counts=COUNTS, scratch=REPORTS):
    result = {}
    with TemporaryDirectory(dir=scratch) as temp, closing(
        sqlite3.connect(Path(temp) / "comparison.sqlite")
    ) as index, closing(connection.cursor()) as cur:
        index.execute("PRAGMA cache_size = -32768")
        index.execute("PRAGMA temp_store = FILE")
        index.execute("CREATE TABLE expected (k1 INTEGER, k2 INTEGER, row BLOB NOT NULL, "
                      "PRIMARY KEY(k1,k2)) WITHOUT ROWID")
        for table in tables:
            names = [name for name, _, _ in table.columns]
            keys = [names.index(key) for key in table.primary]
            digest = sha256()
            with index:
                index.execute("DELETE FROM expected")
                index.executemany(
                    "INSERT INTO expected VALUES (?, ?, ?)",
                    ((row[keys[0]], row[keys[1]] if len(keys) == 2 else 0, row_bytes(row, table.columns))
                     for row in source_rows(data / f"{table.name}.tbl", table)),
                )
            cur.execute(f"SELECT {', '.join(names)} FROM {table.name} ORDER BY {', '.join(table.primary)}")
            expected = index.execute("SELECT row FROM expected ORDER BY k1, k2")
            rows = 0
            mismatch = None
            for rows, (source, actual) in enumerate(zip_longest(expected, cur), 1):
                if source is None or actual is None or source[0] != row_bytes(actual, table.columns):
                    mismatch = mismatch or rows
                if source is not None:
                    digest.update(source[0])
            if mismatch or rows != counts[table.name]:
                raise ValueError(f"{table.name}: content/count differs, first differing row {mismatch}")
            result[table.name] = {"rows": rows, "ordered_canonical_sha256": digest.hexdigest()}
        expected_customers = {row[0] for row in source_rows(data / "customer.tbl", tables[4])}
        expected_customers.difference_update(row[1] for row in source_rows(data / "orders.tbl", tables[6]))
        cur.execute("SELECT COUNT(*) FROM customer AS c WHERE NOT EXISTS "
                    "(SELECT 1 FROM orders AS o WHERE o.o_custkey = c.c_custkey)")
        no_orders = cur.fetchone()[0]
        if no_orders != len(expected_customers):
            raise ValueError("Customers without orders differ from the source count.")
        return result, no_orders


def load(connection, data, tables, report, batch_size, counts=COUNTS, schema=SCHEMA, scratch=REPORTS,
         *, reuse_empty_tables=False):
    with closing(connection.cursor(buffered=True)) as cur:
        if not reuse_empty_tables:
            if schema_objects(cur):
                raise ValueError("Pilot schema is not empty. Inspect existing objects before retrying.")
            for table in tables:
                cur.execute(table.ddl)
                report["created_tables"].append(table.name)
                if cur.warnings:
                    raise ValueError(f"DDL warning for {table.name}: {warning_codes(cur)}")
            report["indexes"] = verify_structure(cur, tables, schema)
            connection.commit()
            connection.start_transaction()
        else:
            cur.execute("SET SESSION innodb_lock_wait_timeout = 5")
            connection.commit()
            connection.start_transaction(isolation_level="REPEATABLE READ")
        try:
            if reuse_empty_tables:
                report["indexes"] = verify_recovery(cur, tables, schema, report)
            for table in tables:
                start = perf_counter()
                names = ", ".join(name for name, _, _ in table.columns)
                params = ", ".join("%s" for _ in table.columns)
                progress = report["load"][table.name] = {"inserted_before_commit": 0, "warnings": []}
                for batch in batched(source_rows(data / f"{table.name}.tbl", table), batch_size):
                    cur.executemany(f"INSERT INTO {table.name} ({names}) VALUES ({params})", batch)
                    progress["warnings"].extend(warning_codes(cur))
                    if cur.rowcount != len(batch) or progress["warnings"]:
                        raise ValueError(f"Insert warning or affected row mismatch for {table.name}")
                    progress["inserted_before_commit"] += cur.rowcount
                progress["seconds"] = perf_counter() - start
                if progress["inserted_before_commit"] != counts[table.name]:
                    raise ValueError(f"Unexpected inserted row count for {table.name}")
                if reuse_empty_tables:
                    print(f"[STAGED] {table.name}: {progress['inserted_before_commit']:,} rows", flush=True)
            started = perf_counter()
            report["content"], report["customers_without_orders"] = verify_content(connection, data, tables, counts, scratch)
            report["precommit_verification_seconds"] = perf_counter() - started
        except Exception:
            connection.rollback()
            report["data_transaction"] = "rolled_back"
            raise
        report["data_transaction"] = "commit_requested"
        connection.commit()
        report["data_transaction"] = "committed"


def warning_codes(cur):
    return [{"level": level, "code": code} for level, code, _ in cur.warnings or ()]


def error_summary(error):
    if isinstance(error, mysql.connector.Error):
        return f"MySQL error {error.errno} (SQLSTATE {error.sqlstate})"
    return str(error)


def arguments(description, *, qualification=False):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--scale-factor", required=True, choices=TARGETS if qualification else [SCALE])
    parser.add_argument("--schema", required=True, choices=TARGETS.values() if qualification else [SCHEMA])
    return parser


def main():
    parser = arguments(__doc__, qualification=True)
    parser.add_argument("operation", choices=["load", "verify"])
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--reuse-empty-tables", action="store_true")
    parser.add_argument("--admin-metadata-checked", action="store_true",
                        help="Confirm administrator verified zero triggers, routines and events.")
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 1000:
        parser.error("--batch-size must be 1–1000")
    report_dir = REPORTS / "sf1" if args.scale_factor == "1" else REPORTS
    report_dir.mkdir(parents=True, exist_ok=True)
    if args.reuse_empty_tables:
        suffix = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        report_file = report_dir / f"recovery-load-{suffix}.json"
    else:
        report_file = report_dir / f"{args.operation}.json"
    report = {"schema": args.schema, "scale_factor": args.scale_factor, "account": ACCOUNT,
              "created_tables": [], "load": {}, "data_transaction": "not_started",
              "batch_size": args.batch_size, "loader_sha256": describe_file(Path(__file__))["sha256"]}
    started = perf_counter()
    report["workspace_free_before"] = shutil.disk_usage(report_dir).free
    try:
        require_target(args.scale_factor, args.schema)
        if args.reuse_empty_tables:
            require_recovery(args.scale_factor, args.schema, args.operation, args.admin_metadata_checked)
            report.update(recovery=True, admin_metadata_checked=True, advisory_lock={"acquired": False})
        data, _, manifest, report["manifest_sha256"] = artifacts(args.scale_factor)
        if args.reuse_empty_tables and report["manifest_sha256"] != QUALIFICATION_MANIFEST:
            raise ValueError("Recovery requires the accepted SF 1 manifest SHA-256.")
        counts = {name: entry["rows"] for name, entry in manifest["tables"].items()}
        tables = schema_tables()
        with pilot_session(args.scale_factor, args.schema, report.get("advisory_lock")) as connection:
            if args.operation == "load":
                if args.scale_factor == "1":
                    with closing(connection.cursor(buffered=True)) as cur:
                        cur.execute("SELECT @@datadir")
                        volume = Path(cur.fetchone()[0]).anchor
                    connection.commit()
                    report["mysql_volume_free_before"] = shutil.disk_usage(volume).free
                    if min(report["workspace_free_before"], report["mysql_volume_free_before"]) < 30 * 1024**3:
                        raise ValueError("SF 1 load requires 30 GiB free on the workspace and MySQL volumes.")
                if args.reuse_empty_tables:
                    resources = report["resources_before"] = recovery_resources(connection, report_dir)
                    if min(resources["mysql_volume_free"], resources["workspace_free"]) < 30 * 1024**3:
                        raise ValueError("Recovery requires 30 GiB free on both volumes.")
                    if resources["physical_memory_available"] < 8 * 1024**3:
                        raise ValueError("Recovery requires at least 8 GiB available physical memory.")
                load(connection, data, tables, report, args.batch_size, counts, args.schema, report_dir,
                     reuse_empty_tables=args.reuse_empty_tables)
                if args.reuse_empty_tables:
                    try:
                        report["resources_after"] = recovery_resources(connection, report_dir)
                    except (OSError, mysql.connector.Error) as error:
                        report["resources_after_error"] = error_summary(error)
            else:
                connection.start_transaction(consistent_snapshot=True, readonly=True)
                with closing(connection.cursor(buffered=True)) as cur:
                    report["indexes"] = verify_structure(cur, tables, args.schema)
                report["content"], report["customers_without_orders"] = verify_content(
                    connection, data, tables, counts, report_dir
                )
        report["status"] = "PASS"
    except (ValueError, KeyError, OSError, mysql.connector.Error, sqlite3.Error) as error:
        report.update(status="FAIL", error=error_summary(error))
    report["wall_seconds"] = perf_counter() - started
    report["workspace_free_after"] = shutil.disk_usage(report_dir).free
    report_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"[{report['status']}] {report.get('error', args.operation).rstrip('.')}. Report: {report_file}")
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
