"""Load and verify the approved SF 0.01 S0 and S1 representations."""

import argparse
from contextlib import closing, contextmanager
from datetime import date, datetime, timezone
from decimal import Decimal
from hashlib import sha256
from heapq import merge
from itertools import batched, groupby, islice, pairwise, zip_longest
import json
from operator import itemgetter
import re
from time import perf_counter

import mysql.connector

if __package__:
    from . import tpch_pilot as original
else:
    import tpch_pilot as original


TARGETS = {"s0": "tpch_s0_sf001", "s1": "tpch_s1_sf001"}
SF1_TARGETS = {"s0": "tpch_s0_sf1", "s1": "tpch_s1_sf1"}
REPORTS = original.ROOT / "build" / "m3"
MANIFEST_SHA256 = "bd5e455aae52e0443f15725896309835e58db6e20956dc78582aca484443bf49"
PILOT_EVIDENCE_SHA256 = "3d66f0b618fa89cca60dc36430e802c6fe992428137ad5b494cc8e2f804efb3a"


def require_target(scale, stage, schema):
    if scale != original.SCALE or stage not in TARGETS or TARGETS[stage] != schema:
        raise ValueError("Use the exact Stage C SF 0.01 variant target for the selected stage.")


def definitions(stage, source):
    tables = original.schema_tables()
    orders, lines = tables[-2:]
    foreign = lambda name: (name, ("o_custkey",), "customer", ("c_custkey",))
    if stage == "s0":
        special = [original.Table("nested_orders", "", orders.columns + (("lines", "JSON", "NOT NULL"),),
                                  orders.primary, (foreign("fk_nested_customer"),))]
    else:
        special = [
            original.Table("wide_lineitem", "", lines.columns + orders.columns[1:], lines.primary,
                           (foreign("fk_wide_customer"), ("fk_wide_partsupp", ("l_partkey", "l_suppkey"),
                                                          "partsupp", ("ps_partkey", "ps_suppkey")))),
            original.Table("residual_orders", "", orders.columns, orders.primary, (foreign("fk_residual_customer"),)),
        ]
    statements = [s.strip() for s in source.read_text(encoding="ascii").split(";") if s.strip()]
    if statements[:6] != [t.ddl for t in tables[:6]] or len(statements) != 6 + len(special):
        raise ValueError("The six common DDL definitions or variant table inventory differ.")
    resolved = tables[:6]
    for table, ddl in zip(special, statements[6:], strict=True):
        fields = [f"{'`lines`' if name == 'lines' else name} {kind} {null}"
                  for name, kind, null in table.columns]
        fields.append(f"PRIMARY KEY ({', '.join(table.primary)})")
        for key, cols, parent, refs in table.foreign:
            fields.append(f"CONSTRAINT {key} FOREIGN KEY ({', '.join(cols)}) "
                          f"REFERENCES {parent} ({', '.join(refs)})")
        if table.name == "nested_orders":
            fields.append("CONSTRAINT ck_nested_lines_array CHECK (JSON_TYPE(`lines`) = 'ARRAY')")
        wanted = (f"CREATE TABLE {table.name} ({', '.join(fields)}) ENGINE=InnoDB "
                  f"DEFAULT CHARSET=utf8mb4 COLLATE={original.COLLATION}")
        actual = re.sub(r"^CREATE TABLE (\w+) \(\s*", r"CREATE TABLE \1 (", " ".join(ddl.split()))
        if actual.replace(" ) ENGINE", ") ENGINE") != wanted:
            raise ValueError(f"Offline DDL contract mismatch: {table.name}")
        resolved.append(original.Table(table.name, ddl, table.columns, table.primary, table.foreign))
    return resolved


def text_value(value, kind):
    if kind == "INT" and type(value) is int and -(2**31) <= value < 2**31:
        return str(value)
    if kind.startswith("DECIMAL") and isinstance(value, Decimal) and value.is_finite():
        exact = value.quantize(Decimal("0.01"))
        if exact == value and abs(exact) < 10**13:
            return format(exact if exact else Decimal("0.00"), "f")
    if kind == "DATE" and type(value) is date and value.year >= 1000:
        return value.isoformat()
    if kind.startswith(("CHAR(", "VARCHAR(")) and isinstance(value, str):
        width = int(kind.partition("(")[2][:-1])
        if len(value) <= width:
            value.encode("utf-8", errors="strict")
            return value
    raise ValueError(f"Invalid non-null {kind} line attribute.")


def encode_lines(order_key, lines, columns):
    members = []
    last = None
    for row in lines:
        if row[0] != order_key or (last is not None and row[3] <= last):
            raise ValueError("Wrong order, duplicate line key, or noncanonical line order.")
        last = row[3]
        members.append([text_value(v, c[1]) for v, c in zip(row[1:], columns, strict=True)])
    return json.dumps(members, ensure_ascii=False, separators=(",", ":"))


def decode_lines(order_key, document, columns):
    if not isinstance(document, str):
        raise ValueError("Expected a non-null JSON document.")
    members = json.loads(document)
    if not isinstance(members, list):
        raise ValueError("Expected a JSON array.")
    result = []
    for member in members:
        if not isinstance(member, list) or len(member) != len(columns):
            raise ValueError("Invalid line record width.")
        row = [order_key]
        for value, (_, kind, _) in zip(member, columns, strict=True):
            if not isinstance(value, str):
                raise ValueError("Expected canonical JSON string scalars.")
            typed = (int(value) if kind == "INT" else date.fromisoformat(value) if kind == "DATE"
                     else Decimal(value) if kind.startswith("DECIMAL") else value)
            if text_value(typed, kind) != value:
                raise ValueError(f"Noncanonical {kind} scalar.")
            row.append(typed)
        result.append(tuple(row))
    # Reuse order/member identity checks while accepting MySQL's output whitespace.
    encode_lines(order_key, result, columns)
    return result


def order_groups(headers, lines, *, member_cap=None):
    groups = iter(groupby(lines, key=itemgetter(0)))
    next_group = next(groups, None)
    previous = None
    for header in headers:
        key = header[0]
        if member_cap is not None and previous is not None and key <= previous:
            raise ValueError("Source header keys are not strictly increasing.")
        previous = key
        if next_group and next_group[0] < key:
            raise ValueError("Line references an absent or out-of-order header.")
        members = ()
        if next_group and next_group[0] == key:
            members = tuple(next_group[1] if member_cap is None else islice(next_group[1], member_cap + 1))
            if member_cap is not None and (len(members) > member_cap or any(
                left[3] >= right[3] for left, right in pairwise(members)
            )):
                raise ValueError("Source order exceeds its member cap or has unordered line identities.")
        yield header, members
        if members:
            next_group = next(groups, None)
    if next_group:
        raise ValueError("Line references a missing header.")


def reconstructed_headers(wide, residual, orders):
    def participating():
        for key, group in groupby(wide, key=itemgetter(0)):
            first = next(group)
            header = (key, *first[16:])
            first_bytes = original.row_bytes(header, orders.columns)
            last_line = first[3]
            for row in group:
                if row[3] <= last_line:
                    raise ValueError("Duplicate or unordered wide line identity.")
                last_line = row[3]
                if original.row_bytes((key, *row[16:]), orders.columns) != first_bytes:
                    raise ValueError(f"Conflicting copied header for order {key}.")
            yield header

    previous = None
    for header in merge(participating(), residual, key=itemgetter(0)):
        if previous is not None and previous >= header[0]:
            raise ValueError("Overlapping or duplicate reconstructed orders.")
        previous = header[0]
        yield header


def source_rows(data, table):
    return original.source_rows(data / f"{table.name}.tbl", table)


def transform(name, data, tables, metrics):
    originals = {t.name: t for t in tables}
    if name in originals:
        yield from source_rows(data, originals[name])
        return
    headers, lines = tables[-2:]
    for header, members in order_groups(source_rows(data, headers), source_rows(data, lines),
                                        member_cap=metrics.get("member_cap")):
        if name == "nested_orders":
            start = perf_counter()
            document = encode_lines(header[0], members, lines.columns[1:])
            metrics["encoding_seconds"] += perf_counter() - start
            size = len(document.encode("utf-8"))
            if size > metrics["packet_budget"]:
                raise ValueError(f"Order {header[0]} JSON exceeds the safe packet budget.")
            metrics["serialized_json_bytes"] += size
            metrics["max_serialized_document_bytes"] = max(size, metrics["max_serialized_document_bytes"])
            metrics["max_collection"] = max(len(members), metrics["max_collection"])
            metrics["empty_collections"] += not members
            yield (*header, document)
        elif name == "wide_lineitem":
            for line in members:
                yield (*line, *header[1:])
        elif not members:
            yield header


def rows(cur, query):
    cur.execute(query)
    yield from cur
    if cur.warnings:
        raise ValueError(f"Read warning: {original.warning_codes(cur)}")


def line_projection(document_sql, columns):
    fields = []
    for position, (name, kind, _) in enumerate(columns):
        kind = kind.replace("CHAR(", "VARCHAR(") if kind.startswith("CHAR(") else kind
        fields.append(f"{name} {kind} PATH '$[{position}]' ERROR ON EMPTY ERROR ON ERROR")
    return f"JSON_TABLE({document_sql}, '$[*]' COLUMNS ({', '.join(fields)})) AS jt"


def excess_header_bytes(wide, orders):
    previous = None
    excess = payload = 0
    for row in wide:
        key = row[0]
        if key == previous:
            excess += 1
            payload += sum(len(text_value(value, column[1]).encode("utf-8"))
                           for value, column in zip(row[16:], orders.columns[1:], strict=True))
        previous = key
    return excess, payload


def original_rows(connection, stage, table):
    name = table.name
    columns = ", ".join(column[0] for column in table.columns)
    ordering = ", ".join(table.primary)
    if stage == "s1" and name == "orders":
        with closing(connection.cursor(buffered=True)) as residual, closing(connection.cursor()) as wide:
            anchors = list(rows(residual, f"SELECT {columns} FROM residual_orders ORDER BY {ordering}"))
            stored = rows(wide, "SELECT * FROM wide_lineitem ORDER BY l_orderkey, l_linenumber")
            yield from reconstructed_headers(stored, anchors, table)
        return
    if name == "lineitem" and stage == "s0":
        paths = line_projection("o.`lines`", table.columns[1:])
        query = (f"SELECT o.o_orderkey, {', '.join('jt.'+c[0] for c in table.columns[1:])} "
                 f"FROM nested_orders AS o CROSS JOIN {paths} ORDER BY o.o_orderkey, jt.l_linenumber")
    else:
        stored = {"nested": "nested_orders", "wide": "wide_lineitem"}
        name = stored["nested"] if name == "orders" and stage == "s0" else (
            stored["wide"] if name == "lineitem" and stage == "s1" else name
        )
        query = f"SELECT {columns} FROM {name} ORDER BY {ordering}"
    with closing(connection.cursor()) as cur:
        yield from rows(cur, query)


def verify_variant(connection, stage, data, tables, expected, metrics=None):
    result = {}
    if stage == "s0":
        with closing(connection.cursor()) as cur:
            count = 0
            sizes = []
            for key, document in rows(cur, "SELECT o_orderkey, `lines` FROM nested_orders ORDER BY o_orderkey"):
                columns = tables[-1].columns[1:]
                decoded = decode_lines(key, document, columns)
                count += len(decoded)
                sizes.append(len(encode_lines(key, decoded, columns).encode("utf-8")))
            if count != expected["lineitem"]["rows"]:
                raise ValueError("Python-decoded line count differs from the accepted reference.")
            if metrics is not None:
                metrics.update(documents=len(sizes), expanded_lines=count, min_bytes=min(sizes),
                               max_bytes=max(sizes), average_bytes=sum(sizes) / len(sizes),
                               total_bytes=sum(sizes))
    for table in tables:
        names = [col[0] for col in table.columns]
        key = itemgetter(*(names.index(name) for name in table.primary))
        # SF 0.01 only: bound sorting by one accepted reference relation.
        reference = sorted(source_rows(data, table), key=key)
        digest = sha256()
        mismatch = None
        count = 0
        for count, (wanted, actual) in enumerate(
            zip_longest(reference, original_rows(connection, stage, table)), 1
        ):
            if wanted is None or actual is None or original.row_bytes(
                wanted, table.columns
            ) != original.row_bytes(actual, table.columns):
                mismatch = mismatch or count
            if actual is not None:
                digest.update(original.row_bytes(actual, table.columns))
        result[table.name] = {"rows": count, "ordered_canonical_sha256": digest.hexdigest()}
        if mismatch or result[table.name] != expected[table.name]:
            raise ValueError(f"Reconstructed {table.name} differs at row {mismatch} or in its accepted manifest.")
    return result


@contextmanager
def variant_session(stage, schema, lock=None, *, scale=original.SCALE):
    if scale != "1" or SF1_TARGETS.get(stage) != schema or stage not in SF1_TARGETS:
        require_target(scale, stage, schema)
    with closing(mysql.connector.connect(**original.connection_config(schema=schema))) as connection:
        with closing(connection.cursor(buffered=True)) as cur:
            cur.execute("SELECT DATABASE(), CURRENT_USER(), @@foreign_key_checks, @@sql_mode, @@partial_revokes")
            actual, account, fks, mode, partial = cur.fetchone()
            if actual != schema or account != f"{original.ACCOUNT}@127.0.0.1" or fks != 1:
                raise ValueError("Unexpected target, authenticated account, or FK settings.")
            if not {"STRICT_TRANS_TABLES", "STRICT_ALL_TABLES"}.intersection(mode.split(",")):
                raise ValueError("Strict SQL mode is required.")
            cur.execute("SHOW GRANTS")
            literal = schema if partial else schema.replace("_", "\\_")
            grant = f"GRANT SELECT, INSERT, CREATE, REFERENCES ON `{literal}`.* TO `{original.ACCOUNT}`@`127.0.0.1`"
            if (grant,) not in cur.fetchall():
                raise ValueError("Missing exact-schema CREATE, INSERT, SELECT and REFERENCES grants.")
            cur.execute("SELECT GET_LOCK(%s, 5)", (f"{schema}:m3",))
            if cur.fetchone() != (1,):
                raise ValueError("Another variant operation owns the advisory lock.")
            if lock is not None:
                lock["acquired"] = True
            connection.commit()
        try:
            yield connection
        finally:
            if scale == "1" and (connection.unread_result or not connection.is_connected()):
                connection.close()
                if lock is not None:
                    lock["release_by_disconnect"] = True
            else:
                with closing(connection.cursor(buffered=True)) as cur:
                    cur.execute("SELECT RELEASE_LOCK(%s)", (f"{schema}:m3",))
                    released = cur.fetchone() == (1,)
                    if lock is not None:
                        lock["released"] = released


def inspect_keys(cur, tables, indexes, include_json_check=False):
    constraints = set()
    for table in tables:
        constraints.add((table.name, "PRIMARY", "PRIMARY KEY"))
        expected = [("PRIMARY", 0, i, col) for i, col in enumerate(table.primary, 1)]
        for fk, cols, _, _ in table.foreign:
            constraints.add((table.name, fk, "FOREIGN KEY"))
            if table.primary[:len(cols)] != cols:
                expected.extend((fk, 1, i, col) for i, col in enumerate(cols, 1))
        if sorted(indexes[table.name]) != sorted(expected):
            raise ValueError(f"Unexpected index definition for {table.name}.")
    if include_json_check:
        constraints.add(("nested_orders", "ck_nested_lines_array", "CHECK"))
    cur.execute("SELECT TABLE_NAME, CONSTRAINT_NAME, CONSTRAINT_TYPE FROM information_schema.TABLE_CONSTRAINTS "
                "WHERE CONSTRAINT_SCHEMA=DATABASE()")
    if set(cur.fetchall()) != constraints:
        raise ValueError("Unexpected schema constraint inventory.")
    cur.execute("SELECT UPDATE_RULE, DELETE_RULE FROM information_schema.REFERENTIAL_CONSTRAINTS "
                "WHERE CONSTRAINT_SCHEMA=DATABASE()")
    if any(rule not in {"RESTRICT", "NO ACTION"} for row in cur.fetchall() for rule in row):
        raise ValueError("Unexpected foreign-key action.")


def inspect_variant(connection, stage, schema, tables, report):
    with closing(connection.cursor(buffered=True)) as cur:
        report["indexes"] = original.verify_structure(cur, tables, schema)
        inspect_keys(cur, tables, report["indexes"], stage == "s0")
        if stage == "s0":
            cur.execute("SELECT ENFORCED FROM information_schema.TABLE_CONSTRAINTS "
                        "WHERE CONSTRAINT_SCHEMA=DATABASE() AND TABLE_NAME='nested_orders' "
                        "AND CONSTRAINT_NAME='ck_nested_lines_array'")
            if cur.fetchone() != ("YES",):
                raise ValueError("The JSON array constraint is not enforced.")
        report["objects"] = original.schema_objects(cur)


def inspect_empty_tables(cur, tables):
    counts = {}
    for table in tables:
        cur.execute(f"SELECT COUNT(*) FROM {table.name} FORCE INDEX (PRIMARY) FOR SHARE")
        (counts[table.name],) = cur.fetchone()
        if counts[table.name]:
            raise ValueError(f"Recovery table {table.name} contains rows.")
    return counts


def inspect_empty_object_categories(cur):
    for kind in ("TRIGGER", "ROUTINE", "EVENT"):
        cur.execute(f"SELECT COUNT(*) FROM information_schema.{kind}S WHERE {kind}_SCHEMA=DATABASE()")
        if cur.fetchone() != (0,):
            raise ValueError(f"Unexpected {kind.lower()} in the variant target.")


def require_partial_s0(scale, stage, schema, operation):
    if (scale, stage, schema, operation) != (original.SCALE, "s0", TARGETS["s0"], "load"):
        raise ValueError("Partial-DDL recovery requires the exact S0 pilot load target.")


def require_resources(resources, raw_bytes):
    if min(resources[key] for key in ("mysql_volume_free", "workspace_free")) < 16 * raw_bytes:
        raise ValueError("Insufficient variant-load disk headroom.")
    if resources["physical_memory_available"] < 512 * 1024**2:
        raise ValueError("Insufficient variant-load memory headroom.")


def collect_metrics(connection, stage, tables, report, *, tick=None):
    with closing(connection.cursor(buffered=True)) as cur:
        actual = {}
        for table in tables:
            if tick is not None:
                tick()
            cur.execute(f"SELECT COUNT(*) FROM {table.name}")
            actual[table.name] = cur.fetchone()[0]
        report["physical_rows"] = actual
        cur.execute("SELECT TABLE_NAME, DATA_LENGTH, INDEX_LENGTH, DATA_FREE FROM information_schema.TABLES "
                    "WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME")
        report["storage_estimates"] = cur.fetchall()
        report["storage_totals"] = {
            "clustered_bytes": sum(row[1] for row in report["storage_estimates"]),
            "secondary_bytes": sum(row[2] for row in report["storage_estimates"]),
            "combined_bytes": sum(row[1] + row[2] for row in report["storage_estimates"]),
        }
        if stage == "s0":
            cur.execute("SELECT SUM(JSON_STORAGE_SIZE(`lines`)), MIN(JSON_STORAGE_SIZE(`lines`)), "
                        "AVG(JSON_STORAGE_SIZE(`lines`)), MAX(JSON_STORAGE_SIZE(`lines`)), "
                        "MIN(JSON_LENGTH(`lines`)), AVG(JSON_LENGTH(`lines`)), "
                        "MAX(JSON_LENGTH(`lines`)), SUM(JSON_LENGTH(`lines`)=0) FROM nested_orders")
            report["json_storage"] = dict(zip(("total_bytes", "min_bytes", "average_bytes", "max_bytes",
                                               "min_collection", "average_collection", "max_collection",
                                               "empty_arrays"),
                                               cur.fetchone(), strict=True))
            report["redundancy"] = {"header_facts": actual["nested_orders"], "excess_headers": 0,
                                    "redundant_nonkey_values": 0, "redundant_payload_bytes": 0}
    if stage == "s1":
        orders = original.schema_tables()[-2]
        with closing(connection.cursor()) as cur:
            wide = rows(cur, "SELECT * FROM wide_lineitem ORDER BY l_orderkey, l_linenumber")
            if tick is not None:
                wide = monitored_rows(wide, tick)
            excess, payload = excess_header_bytes(wide, orders)
        occurrences = actual["wide_lineitem"] + actual["residual_orders"]
        if occurrences - report["content"]["orders"]["rows"] != excess:
            raise ValueError("Measured header excess differs from the residual-aware count.")
        report["redundancy"] = {"header_facts": occurrences, "excess_headers": excess,
                                "redundant_nonkey_values": 8 * excess, "redundant_payload_bytes": payload}


def monitored_rows(source, tick):
    for row in source:
        tick()
        yield row


def load(connection, stage, schema, data, tables, originals, expected, report, *, recover=False):
    with closing(connection.cursor(buffered=True)) as cur:
        if recover:
            require_partial_s0(original.SCALE, stage, schema, "load")
            retained = tables[:6]
            report["retained_objects"] = original.schema_objects(cur)
            report["retained_indexes"] = original.verify_structure(cur, retained, schema)
            inspect_keys(cur, retained, report["retained_indexes"])
            cur.execute("SELECT ID FROM performance_schema.processlist WHERE DB=DATABASE() "
                        "AND ID<>CONNECTION_ID() AND COMMAND<>'Sleep'")
            if cur.fetchall():
                raise ValueError("Another visible session is active against the S0 schema.")
            report["retained_rows"] = inspect_empty_tables(cur, retained)
        elif original.schema_objects(cur):
            raise ValueError("Variant target already has objects. Review before any retry.")
        inspect_empty_object_categories(cur)
        cur.execute("SELECT @@max_allowed_packet")
        budget = cur.fetchone()[0] // 2
        metrics = report["transformation"] = {
            "packet_budget": budget, "encoding_seconds": 0, "serialized_json_bytes": 0,
            "max_serialized_document_bytes": 0, "max_collection": 0, "empty_collections": 0,
        }
        create_tables = tables[6:] if recover else tables
        if recover:
            report["missing_table_ddl"] = create_tables[0].ddl
        for table in create_tables:
            cur.execute(table.ddl)
            report["created_tables"].append(table.name)
            if cur.warnings:
                raise ValueError(f"DDL warning: {original.warning_codes(cur)}")
        inspect_variant(connection, stage, schema, tables, report)
        connection.commit()
        connection.start_transaction()
        try:
            if recover:
                inspect_empty_object_categories(cur)
                report["preload_rows"] = inspect_empty_tables(cur, tables)
            for table in tables:
                start = perf_counter()
                placeholders = ", ".join("%s" for _ in table.columns)
                detail = report["load"][table.name] = {"rows": 0, "insert_seconds": 0, "warnings": []}
                # Single-document batches keep worst-case packet size bounded.
                batch_size = 1 if table.name == "nested_orders" else 500
                for batch in batched(transform(table.name, data, originals, metrics), batch_size):
                    before = perf_counter()
                    cur.executemany(f"INSERT INTO {table.name} VALUES ({placeholders})", batch)
                    detail["insert_seconds"] += perf_counter() - before
                    detail["warnings"].extend(original.warning_codes(cur))
                    if cur.rowcount != len(batch) or detail["warnings"]:
                        raise ValueError(f"Warning or affected-row mismatch in {table.name}.")
                    detail["rows"] += cur.rowcount
                detail["transform_and_insert_seconds"] = perf_counter() - start
            start = perf_counter()
            report["content"] = verify_variant(connection, stage, data, originals, expected)
            report["precommit_verify_seconds"] = perf_counter() - start
        except Exception:
            connection.rollback()
            report["transaction"] = "rolled_back"
            raise
        report["transaction"] = "commit_requested"
        connection.commit()
        report["transaction"] = "committed"


def accepted_source():
    data, _, _, digest = original.artifacts()
    evidence = original.REPORTS / "verify.json"
    if digest != MANIFEST_SHA256 or original.describe_file(evidence)["sha256"] != PILOT_EVIDENCE_SHA256:
        raise ValueError("Pilot manifest or original verification evidence differs from M2.")
    return data, json.loads(evidence.read_text(encoding="utf-8"))["content"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["load", "verify"])
    parser.add_argument("--stage", required=True, choices=TARGETS)
    parser.add_argument("--scale-factor", required=True, choices=[original.SCALE])
    parser.add_argument("--schema", required=True, choices=TARGETS.values())
    parser.add_argument("--recover-partial-s0-ddl", action="store_true")
    args = parser.parse_args()
    REPORTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = REPORTS / f"{args.stage}-{args.operation}-{stamp}.json"
    report = {"stage": args.stage, "schema": args.schema, "source_manifest_sha256": MANIFEST_SHA256,
              "created_tables": [], "load": {}, "transaction": "not_started"}
    start = perf_counter()
    try:
        require_target(args.scale_factor, args.stage, args.schema)
        if args.recover_partial_s0_ddl:
            require_partial_s0(args.scale_factor, args.stage, args.schema, args.operation)
            report["administrator_metadata"] = "User confirmed all categories empty before the recorded DDL attempt."
        ddl = original.ROOT / "sql" / "variants" / args.stage / "schema.sql"
        tables = definitions(args.stage, ddl)
        report["ddl_sha256"] = original.describe_file(ddl)["sha256"]
        originals = original.schema_tables()
        data, expected = accepted_source()
        report["source_content"] = expected
        with closing(mysql.connector.connect(**original.connection_config())) as s2:
            s2.start_transaction(consistent_snapshot=True, readonly=True)
            with closing(s2.cursor(buffered=True)) as cur:
                original.verify_structure(cur, originals)
                cur.execute("SELECT COUNT(*) FROM orders o WHERE NOT EXISTS "
                            "(SELECT 1 FROM lineitem l WHERE l.l_orderkey=o.o_orderkey)")
                empty_orders = cur.fetchone()[0]
            source_content, customers = original.verify_content(s2, data, originals)
            if source_content != expected or customers != 500:
                raise ValueError("Live S2 pilot differs from accepted evidence.")
            report["customers_without_orders"] = customers
            report["source_orders_without_lines"] = empty_orders
        with variant_session(args.stage, args.schema, report.setdefault("lock", {})) as connection:
            with closing(connection.cursor()) as cur:
                cur.execute("SET SESSION information_schema_stats_expiry=0")
            report["resources_before"] = original.recovery_resources(connection, REPORTS)
            if args.operation == "load":
                raw_bytes = sum((data / f"{t.name}.tbl").stat().st_size for t in originals)
                require_resources(report["resources_before"], raw_bytes)
                connection.commit()
                load(connection, args.stage, args.schema, data, tables, originals, expected, report,
                     recover=args.recover_partial_s0_ddl)
            else:
                connection.commit()
                connection.start_transaction(consistent_snapshot=True, readonly=True)
                inspect_variant(connection, args.stage, args.schema, tables, report)
                before = perf_counter()
                report["content"] = verify_variant(connection, args.stage, data, originals, expected,
                                                   report.setdefault("serialized_json", {})
                                                   if args.stage == "s0" else None)
                report["verification_seconds"] = perf_counter() - before
            collect_metrics(connection, args.stage, tables, report)
            expected_rows = {table.name: expected[table.name]["rows"] for table in originals[:6]}
            expected_rows.update({"nested_orders": expected["orders"]["rows"]} if args.stage == "s0"
                                 else {"wide_lineitem": expected["lineitem"]["rows"],
                                       "residual_orders": empty_orders})
            report["expected_physical_rows"] = expected_rows
            if report["physical_rows"] != expected_rows:
                raise ValueError("Variant physical relation counts differ from the accepted source.")
            report["resources_after"] = original.recovery_resources(connection, REPORTS)
        report["status"] = "PASS"
    except (ArithmeticError, ValueError, KeyError, OSError, mysql.connector.Error) as error:
        report.update(status="FAIL", error=original.error_summary(error))
    report["wall_seconds"] = perf_counter() - start
    with output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(report, default=original.canonical, indent=2) + "\n")
    print(f"[{report['status']}] {report.get('error', args.operation)} | {output}")
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
