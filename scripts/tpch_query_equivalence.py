"""Run the approved cross-schema workloads and retain local evidence."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing, contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from itertools import groupby
import json
import re
from time import perf_counter
from warnings import catch_warnings, filterwarnings

from mysql.connector.constants import FieldType

if __package__:
    from . import run_tpch_pilot_queries as m2, tpch_variants as variants
    from . import tpch_capacity_trial as capacity, tpch_qualification as qualification
else:
    import run_tpch_pilot_queries as m2
    import tpch_variants as variants
    import tpch_capacity_trial as capacity
    import tpch_qualification as qualification

original = variants.original
TARGETS = {**variants.TARGETS, "s2": original.SCHEMA}
SF1_TARGETS = {**variants.SF1_TARGETS, "s2": original.TARGETS["1"]}
SF1_VERIFIED = {
    "s0": ("20261206T063647071971Z-s0-verify", "942e7b29a066609d916ca79885b447fdcc791e0676e6248c08f4e0c0604f5832"),
    "s1": ("20261206T095642370521Z-s1-verify", "9e6db27cc8ca5dda0b9e36bd1304e4ea58b15a4681a1f72d37cdf940d2647e3d"),
}
QUERY_TIMEOUT_MS = 900_000
ROOT = original.ROOT / "build" / "m4"
VERSION = 1
COMBINED = {3, 5, 7, 8, 9, 10, 12, 18}
ORDERS = {
    1: (0, 1), 2: (0, 2, 1, 3), 3: (1, 2), 4: (0,), 5: (1,),
    7: (0, 1, 2), 8: (0,), 9: (0, 1), 10: (2,), 11: (1,), 12: (0,),
    13: (1, 0), 15: (0,), 16: (3, 0, 1, 2), 18: (4, 3), 20: (0,),
    21: (1, 0), 22: (0,),
}
BASE_NAMES = {
    "region", "nation", "customer", "supplier", "part", "partsupp", "orders", "lineitem",
    "nested_orders", "wide_lineitem", "residual_orders",
}
TOKEN = re.compile(r"'(?:[^']|'')*'|`[^`]+`|[A-Za-z_][A-Za-z_0-9]*|[(),]")


def replace_one(sql, pattern, replacement):
    result, count = re.subn(pattern, replacement, sql, count=1, flags=re.I)
    if count != 1:
        raise ValueError(f"Expected adaptation site: {pattern}")
    return result


def omit_relation(sql, name):
    return replace_one(sql, rf"\b{name}\s*,|,\s*{name}(?=\s+where\b)", "")


def omit_match(sql, left, right):
    predicate = rf"(?:{left}\s*=\s*{right}|{right}\s*=\s*{left})\b"
    if re.search(rf"\bwhere\s+{predicate}", sql, re.I):
        return replace_one(sql, rf"\bwhere\s+{predicate}\s+and\s+", "where ")
    return replace_one(sql, rf"\band\s+{predicate}", "")


def typed_lines(sql, anchor="ord", alias="jt"):
    line_columns = original.schema_tables()[-1].columns[1:]
    # Preserve original positional paths even when requesting only used attributes.
    used = set(re.findall(r"\bl_\w+\b", sql.lower()))
    fields = []
    for index, (name, kind, _) in enumerate(line_columns):
        if name in used:
            kind = kind.replace("CHAR(", "VARCHAR(") if kind.startswith("CHAR(") else kind
            collation = f" CHARACTER SET utf8mb4 COLLATE {original.COLLATION}" if "CHAR(" in kind else ""
            fields.append(f"{name} {kind}{collation} PATH '$[{index}]' ERROR ON EMPTY ERROR ON ERROR")
    fields = fields or ["member_ordinal FOR ORDINALITY"]
    return f"JSON_TABLE({anchor}.`lines`, '$[*]' COLUMNS ({', '.join(fields)})) AS {alias}"


def with_lines(sql):
    expansion = typed_lines(sql)
    return ("WITH m4_lines AS (SELECT ord.o_orderkey AS l_orderkey, jt.* "
            f"FROM nested_orders AS ord CROSS JOIN {expansion})\n"
            + re.sub(r"\blineitem\b", "m4_lines", sql, flags=re.I))


def s0_query(sql, number):
    if number == 21:
        sql = omit_relation(sql, "orders")
        sql = omit_match(sql, "o_orderkey", r"l1\.l_orderkey")
        sql = replace_one(sql, r"\blineitem\s+l1\b",
                          "nested_orders AS ord CROSS JOIN " + typed_lines(sql, alias="l1"))
        for alias in ("l2", "l3"):
            sql = replace_one(sql, rf"\blineitem\s+{alias}\b", typed_lines(sql, alias=alias))
            sql = replace_one(sql, rf"\b{alias}\.l_orderkey\s*=\s*l1\.l_orderkey\s+and\s+", "")
        return sql
    if number == 4:
        sql = replace_one(sql, r"\borders\b", "nested_orders AS ord")
        sql = replace_one(sql, r"\blineitem\b", typed_lines(sql))
        sql = replace_one(sql, r"\bl_orderkey\s*=\s*o_orderkey\s+and\s+", "")
        # Keep order-local evaluation when MySQL rewrites a correlated EXISTS.
        sql = replace_one(sql, r"\bexists\s*\(\s*select\s+\*", "(SELECT COUNT(*)")
        return replace_one(sql, r"(l_commitdate\s*<\s*l_receiptdate\s*\))", r"\1 > 0")
    if number in COMBINED:
        sql = omit_relation(sql, "lineitem")
        sql = omit_match(sql, "l_orderkey", "o_orderkey")
        sql = replace_one(sql, r"\borders\b", "nested_orders AS ord CROSS JOIN "
                          + typed_lines(sql))
        if number == 18:
            return with_lines(sql)
        # Keep the original output name for Q3's line order identity.
        sql = re.sub(r"\bl_orderkey\b", "ord.o_orderkey", sql)
        return replace_one(sql, r"\bord\.o_orderkey\s*,", "ord.o_orderkey AS l_orderkey,") if number == 3 else sql
    if number in {13, 22}:
        return replace_one(sql, r"\borders\b", "nested_orders")
    if re.search(r"\blineitem\b", sql):
        return with_lines(sql)
    return sql


def s1_query(sql, number):
    if number in COMBINED | {21}:
        sql = omit_relation(sql, "orders")
        sql = omit_match(sql, "o_orderkey", r"l1\.l_orderkey" if number == 21 else "l_orderkey")
        if number == 21:
            sql = replace_one(sql, r"\bo_orderstatus\b", "l1.o_orderstatus")
        if number == 18:
            sql = re.sub(r"\bo_orderkey\b", "l_orderkey", sql)
            sql = replace_one(sql, r"\bl_orderkey\s*,", "l_orderkey AS o_orderkey,")
    elif number in {4, 13, 22}:
        columns = [name for name, _, _ in original.schema_tables()[-2].columns
                   if name == "o_orderkey" or re.search(rf"\b{name}\b", sql)]
        values = ", ".join(columns)
        sql = replace_one(sql, r"\borders\b", "m4_headers")
        wide_values = values.replace("o_orderkey", "l_orderkey AS o_orderkey")
        sql = (f"WITH m4_headers AS (SELECT DISTINCT {wide_values} FROM wide_lineitem "
               f"UNION ALL SELECT {values} FROM residual_orders)\n{sql}")
    return re.sub(r"\blineitem\b", "wide_lineitem", sql)


def adapt(query, number, stage):
    if stage == "s2":
        return query
    rewrite = {"s0": s0_query, "s1": s1_query}[stage]
    if query.create_view:
        header, body = re.split(r"\bas\s+(?=select\b)", query.create_view, maxsplit=1, flags=re.I)
        return m2.Query(query.select, f"{header}AS\n{rewrite(body, number)}")
    return m2.Query(rewrite(query.select, number))


def value_key(value):
    if isinstance(value, Decimal):
        sign, digits, exponent = value.as_tuple()
        while digits and digits[-1] == 0:
            digits, exponent = digits[:-1], exponent + 1
        return ("decimal", sign if digits else 0, digits, exponent if digits else 0)
    return (type(value).__name__, original.canonical(value))


def multiset(rows):
    return Counter(tuple(map(value_key, row)) for row in rows)


def groups(number, rows):
    indexes = ORDERS[number]
    return [(key, multiset(group)) for key, group in
            groupby(rows, lambda row: tuple(value_key(row[i]) for i in indexes))]


def equivalent(number, reference, candidate):
    if len(reference) != len(candidate):
        return False
    if number in ORDERS:
        return groups(number, reference) == groups(number, candidate)
    return multiset(reference) == multiset(candidate)


def valid_limit(number, full, limited):
    """Validate an ordered prefix, allowing any eligible subset of its final tie."""
    limit = m2.ROW_LIMITS[number]
    if len(limited) != min(limit, len(full)):
        return False
    candidates, observed = groups(number, full), groups(number, limited)
    if not observed:
        return not candidates
    if len(observed) > len(candidates) or observed[:-1] != candidates[:len(observed)-1]:
        return False
    key, rows = observed[-1]
    expected_key, eligible = candidates[len(observed)-1]
    return key == expected_key and not (rows - eligible)


def complexity(query, number):
    sql = "\n".join(filter(None, (query.create_view, query.select)))
    tokens = [token.lower().strip("`") for token in TOKEN.findall(sql)]
    referenced = []
    from_depths = set()
    joins = 0
    depth = 0
    expecting = False
    for token in tokens:
        if expecting:
            if token in BASE_NAMES:
                referenced.append(token)
            expecting = False
        if token == "(":
            depth += 1
        elif token == ")":
            from_depths.discard(depth)
            depth -= 1
        elif token in {"where", "group", "order", "having", "limit", "union"}:
            from_depths.discard(depth)
        elif token == "from":
            from_depths.add(depth)
            expecting = True
        elif token == "join" or (token == "," and depth in from_depths):
            joins += 1
            expecting = True
    correlated = ({2: 1, 4: 1, 17: 1, 20: 1, 21: 2, 22: 1}).get(number, 0)
    return {
        "base_references": referenced, "distinct_base_tables": sorted(set(referenced)),
        "joins_including_json": joins, "selections": tokens.count("where") + tokens.count("having"),
        "relational_joins": joins - sum(a == "join" and b == "json_table" for a, b in zip(tokens, tokens[1:])),
        "json_expansions": tokens.count("json_table"), "json_typed_paths": tokens.count("path"),
        "distinct_modifiers": tokens.count("distinct"), "set_operations": tokens.count("union"),
        "aggregates": sum(tokens.count(t) for t in ("sum", "avg", "min", "max", "count")),
        "correlated_subqueries": correlated,
        "derived_relations": len(re.findall(r"\(\s*select\b.*?\)\s+as\s+\w+", sql, re.I | re.S))
        + int(sql.lower().startswith("with ") or bool(re.search(r"\bas\s+with\b", sql, re.I))),
        "view_definitions": int(query.create_view is not None),
    }


def targets_for(scale):
    if scale == original.SCALE:
        return TARGETS
    if scale == "1":
        return SF1_TARGETS
    raise ValueError("Unsupported query scale.")


def require_workload(scale, live, approved):
    targets_for(scale)
    if scale == "1" and live and not approved:
        raise ValueError("SF 1 live query qualification requires explicit authorization.")


def workload(scale=original.SCALE):
    targets = targets_for(scale)
    data, raw_dir, manifest, digest = original.artifacts(scale, include_queries=True)
    if digest != (capacity.MANIFEST if scale == "1" else variants.MANIFEST_SHA256):
        raise ValueError("The accepted workload manifest hash differs.")
    queries = {}
    for number in range(1, 23):
        entry = manifest["queries"][str(number)]
        query = m2.adapt((raw_dir / entry["file"]).read_text(encoding="ascii"), number)
        if scale == "1" and number == 11 and not re.search(r"\*\s*0\.0001000000\b", query.select):
            raise ValueError("Q11 must use the accepted SF 1 stock threshold.")
        queries[number] = ({stage: adapt(query, number, stage) for stage in targets}, {
            "raw_sha256": entry["sha256"], "parameter_log_sha256": entry["parameter_log"]["sha256"],
            "parameters": entry["substitution_parameters"], "qgen_seed": manifest["qgen_seed"],
        })
    return data, digest, queries


def accepted_qualification(queries):
    path = qualification.REPORTS / "qualification.json"
    if original.describe_file(path)["sha256"] != capacity.QUALIFICATION:
        raise ValueError("The accepted M2 qualification report was changed.")
    accepted = json.loads(path.read_text(encoding="utf-8"))
    references = {}
    for number, (_, provenance) in queries.items():
        item = accepted["queries"][str(number)]
        answer = qualification.ANSWERS / f"q{number}.out"
        if (original.describe_file(answer), provenance["parameters"], provenance["raw_sha256"]) != (
            item["reference"], item["parameters"], item["raw_sha256"]
        ):
            raise ValueError(f"Q{number:02}: the accepted reference or input provenance differs.")
        references[number] = qualification.reference_rows(answer, qualification.RULES[number][0]), item["reference"]
    return references


def sf1_population():
    _, expected = capacity.accepted_source()
    physical = {"s2": capacity.COUNTS}
    for stage, (folder, digest) in SF1_VERIFIED.items():
        path = capacity.ROOT / folder / "report.json"
        if original.describe_file(path)["sha256"] != digest:
            raise ValueError(f"Accepted {stage} SF 1 verification report was changed.")
        saved = json.loads(path.read_text(encoding="utf-8"))
        if (saved["status"], saved["schema"], saved["content"], saved["customers_without_orders"],
                saved["lock"]["released"]) != ("PASS", SF1_TARGETS[stage], expected, 50004, True):
            raise ValueError(f"{stage} SF 1 verification evidence differs.")
        physical[stage] = saved["physical_rows"]
    return expected, physical


def write_json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, default=original.canonical, ensure_ascii=True, indent=2)
        stream.write("\n")


def preflight(connection, stage, data, tables, expected, metrics, *, scale=original.SCALE, physical=None):
    schema = targets_for(scale)[stage]
    stage_tables = (tables if stage == "s2" else
                    variants.definitions(stage, original.ROOT / "sql" / "variants" / stage / "schema.sql"))
    with closing(connection.cursor(buffered=True)) as cur:
        indexes = original.verify_structure(cur, stage_tables, schema)
        if scale == "1":
            variants.inspect_keys(cur, stage_tables, indexes, stage == "s0")
        cur.execute("SHOW GRANTS")
        grants = {row[0] for row in cur.fetchall()}
        tail = f" ON `{schema}`.`{m2.VIEW}` TO `{original.ACCOUNT}`@`127.0.0.1`"
        view_permissions = {permission.strip() for grant in grants if grant.endswith(tail)
                            for permission in grant[6:-len(tail)].split(",")}
        cur.execute("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s",
                    (m2.VIEW,))
        if cur.fetchone() != (0,):
            raise ValueError(f"{schema} contains an unexpected Q15 object.")
        metrics["q15_grant"] = {"DROP", "CREATE VIEW"} <= view_permissions
        metrics["q15_show_view"] = "SHOW VIEW" in view_permissions
        metrics["resources"] = original.recovery_resources(connection, ROOT)
        resources = metrics["resources"]
        if resources["workspace_free"] < 512 * 1024**2 or resources["physical_memory_available"] < 512 * 1024**2:
            raise ValueError("Insufficient space or memory for SF 0.01 query validation.")
        if scale == "1":
            metrics["physical_rows"] = {}
            for table in stage_tables:
                cur.execute(f"SELECT COUNT(*) FROM {table.name}")
                metrics["physical_rows"][table.name] = cur.fetchone()[0]
            if metrics["physical_rows"] != physical:
                raise ValueError(f"{schema} live counts differ from the accepted SF 1 verification.")
            cur.execute("SELECT @@sql_mode,@@transaction_isolation,@@max_execution_time,"
                        "@@div_precision_increment,@@tmpdir,@@foreign_key_checks")
            metrics["session"] = cur.fetchone()
            cur.execute("SELECT ID FROM performance_schema.processlist "
                        "WHERE DB=DATABASE() AND ID<>CONNECTION_ID() AND COMMAND<>'Sleep'")
            if cur.fetchall():
                raise ValueError(f"{schema} has a visible conflicting operation.")
            metrics["content"] = expected
            metrics["content_basis"] = "Pinned complete prior canonical verification plus current metadata and exact counts."
            return
    if stage == "s2":
        content, customers = original.verify_content(connection, data, tables)
        if customers != 500:
            raise ValueError("S2 orderless customer count differs.")
    else:
        content = variants.verify_variant(connection, stage, data, tables, expected)
    if content != expected:
        raise ValueError(f"{schema} does not match the accepted content hashes.")
    metrics["content"] = content


@contextmanager
def pilot_connection(stage, evidence, scale=original.SCALE):
    schema = targets_for(scale)[stage]
    session = (original.pilot_session(scale, schema, evidence) if stage == "s2"
               else variants.variant_session(stage, schema, evidence, scale=scale))
    with session as connection:
        yield connection


@contextmanager
def revenue_view(cur, query, detail):
    if not query.create_view:
        yield
        return
    warnings = detail["warnings"]
    cur.execute("SELECT COUNT(*) FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s", (m2.VIEW,))
    if cur.fetchone() != (0,):
        raise ValueError("Reserved Q15 object already exists.")
    cur.execute(query.create_view)
    detail["view_created"] = True
    try:
        warnings.extend(original.warning_codes(cur))
        yield
    finally:
        cur.execute(f"DROP VIEW {m2.VIEW}")
        warnings.extend(original.warning_codes(cur))
        cur.execute("SELECT COUNT(*) FROM information_schema.TABLES "
                    "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s", (m2.VIEW,))
        detail["view_removed"] = cur.fetchone() == (0,)
        if not detail["view_removed"]:
            raise ValueError("Q15 view remains after cleanup.")


def output_type(code):
    name = FieldType.get_info(code)
    if name in {"STRING", "VAR_STRING", "VARCHAR"}:
        return "TEXT"
    if name in {"TINY", "SHORT", "LONG", "LONGLONG", "INT24"}:
        return "INTEGER"
    return "DECIMAL" if name in {"DECIMAL", "NEWDECIMAL"} else name


def execute(connection, query, number, detail, directory):
    with closing(connection.cursor(buffered=True)) as cur:
        detail["warnings"] = []
        with revenue_view(cur, query, detail):
            start = perf_counter()
            cur.execute(query.select)
            columns = list(cur.column_names)
            types = [output_type(col[1]) for col in cur.description]
            rows = cur.fetchall()
            detail["diagnostic_seconds"] = perf_counter() - start
            detail["warnings"].extend(original.warning_codes(cur))
            explain(cur, query, detail, directory)
        detail["types"] = types
        detail.update(columns=columns, rows=len(rows), result_sha256=m2.inspect_result(number, columns, rows, None))
        write_json(directory / "rows.json", rows)
        if detail["warnings"]:
            raise ValueError("MySQL reported query warnings.")
        full = None
        if number in m2.ROW_LIMITS:
            sql = re.sub(r"\nLIMIT \d+\Z", "", query.select)
            if sql == query.select:
                raise ValueError("Missing accepted ordered LIMIT.")
            cur.execute(sql)
            full = cur.fetchall()
            if original.warning_codes(cur) or not valid_limit(number, full, rows):
                raise ValueError("Ordered LIMIT result is inconsistent with complete eligible results.")
            detail["limit_inventory"] = len(full)
            write_json(directory / "ordered_candidates.json", full)
        return columns, rows, full


def explain(cur, query, detail, directory):
    try:
        with catch_warnings():
            filterwarnings("ignore", category=UserWarning, module=r"mysql\.connector\..*")
            cur.execute("EXPLAIN FORMAT=JSON " + query.select)
        plan = cur.fetchone()
        decoded = json.loads(plan[0])
        write_json(directory / "explain.json", decoded)
        detail["plan_summary"] = describe_plan(decoded)
        detail["explain_warnings"] = original.warning_codes(cur)
        detail["explain"] = "PASS"
    except (ValueError, original.mysql.connector.Error) as error:
        detail["explain"] = original.error_summary(error)


def describe_plan(plan):
    """Summarize operators present in MySQL's legacy JSON plan representation."""
    features = Counter()
    accesses = []

    def visit(node):
        if isinstance(node, list):
            for item in node:
                visit(item)
        elif isinstance(node, dict):
            if "table_name" in node:
                accesses.append({k: node[k] for k in (
                    "table_name", "access_type", "key", "rows_examined_per_scan",
                    "rows_produced_per_join", "filtered", "using_join_buffer", "table_function"
                ) if k in node})
            if isinstance(node.get("nested_loop"), list):
                features["nested_loop_edges"] += max(0, len(node["nested_loop"]) - 1)
            for name in ("using_filesort", "using_temporary_table", "dependent"):
                features[name] += node.get(name) is True
            for name in ("grouping_operation", "materialized_from_subquery", "table_function",
                         "duplicates_removal", "union_result", "using_join_buffer"):
                features[name] += name in node
            for value in node.values():
                visit(value)

    visit(plan)
    return {"accesses": accesses, "features": dict(features)}


def compare(number, reference, candidate):
    ref_columns, ref_rows, ref_full = reference
    columns, rows, full = candidate
    if columns != ref_columns:
        return "FAIL", "Column identities differ."
    if ref_full is not None and not equivalent(number, ref_full, full):
        return "FAIL", "Complete ordered LIMIT candidates differ."
    if equivalent(number, ref_rows, rows):
        return "PASS", "Required ordering and exact typed multiset agree."
    if ref_full is not None and valid_limit(number, ref_full, rows) and valid_limit(number, ref_full, ref_rows):
        return "PASS", "Different members of a verified boundary tie."
    return "FAIL", "Ordered groups, multiplicity or exact typed values differ."


def run(directory, report, data, queries, *, scale=original.SCALE, references=None):
    tables = original.schema_tables()
    targets = targets_for(scale)
    if scale == "1":
        expected, physical = sf1_population()
    else:
        _, expected = variants.accepted_source()
        physical = None
    report["preflight"] = {}
    report["comparisons"] = {}
    reference = {}
    with ExitStack() as stack:
        connections = {}
        for stage in ("s2", "s0", "s1"):
            pre = report["preflight"][stage] = {}
            connection = connections[stage] = stack.enter_context(
                pilot_connection(stage, pre.setdefault("lock", {}), scale)
            )
            if scale == "1":
                with closing(connection.cursor()) as cur:
                    cur.execute(f"SET SESSION max_execution_time={QUERY_TIMEOUT_MS}")
                    cur.execute("SET SESSION lock_wait_timeout=30")
                    connection.commit()
            connection.start_transaction(consistent_snapshot=True, readonly=True)
            preflight(connection, stage, data, tables, expected, pre, scale=scale,
                      physical=physical[stage] if physical else None)
            if scale == "1":
                check_resources(connection, directory, initial=True)
        for stage, connection in connections.items():
            for number, (adaptations, _) in queries.items():
                detail = report["queries"][str(number)][stage]
                if scale == "1":
                    detail["resources_before"] = check_resources(connection, directory, initial=False)
                if number == 15 and not report["preflight"][stage]["q15_grant"]:
                    detail.update(status="BLOCKED", error=f"Missing exact Q15 view grant on {targets[stage]}.")
                    if references:
                        detail["qualification"] = "BLOCKED"
                    if stage != "s2":
                        report["comparisons"][f"{stage}-q{number:02}"] = {"status": "BLOCKED", "reason": detail["error"]}
                    continue
                query = adaptations[stage]
                try:
                    if number == 15:
                        connection.rollback()
                    result = execute(connection, query, number, detail, directory / stage / f"q{number:02}")
                    detail["status"] = "PASS"
                    if references:
                        expected_rows, answer = references[number]
                        deviations = {}
                        detail.update(answer=answer, qualification_column_rules=qualification.RULES[number][0])
                        try:
                            qualification.compare(number, result[1], expected_rows, observations=deviations)
                        except ValueError as error:
                            detail.update(qualification="FAIL", qualification_error=str(error))
                        else:
                            detail.update(qualification="PASS", max_absolute_deviation=deviations)
                    if stage == "s2":
                        reference[number] = result
                    elif number in reference:
                        status, reason = compare(number, reference[number], result)
                        if detail["types"] != report["queries"][str(number)]["s2"]["types"]:
                            status, reason = "FAIL", "Result datatype families differ."
                        report["comparisons"][f"{stage}-q{number:02}"] = {
                            "status": status, "reason": reason, "raw_rows_equal": reference[number][1] == result[1],
                            "raw_result_hash_equal": report["queries"][str(number)]["s2"]["result_sha256"]
                            == detail["result_sha256"],
                        }
                    elif stage != "s2":
                        report["comparisons"][f"{stage}-q{number:02}"] = {
                            "status": "BLOCKED", "reason": "No successful S2 result."
                        }
                except (ValueError, original.mysql.connector.Error) as error:
                    detail.update(status="TIMEOUT" if getattr(error, "errno", None) == 3024 else "FAIL",
                                  error=original.error_summary(error))
                    if references:
                        detail.setdefault("qualification", "NOT RUN")
                finally:
                    if number == 15:
                        connection.rollback()
                        connection.start_transaction(consistent_snapshot=True, readonly=True)
                    if scale == "1":
                        with (directory / "progress.jsonl").open("a", encoding="utf-8") as stream:
                            stream.write(json.dumps({"stage": stage, "query": number, **detail},
                                                    default=original.canonical) + "\n")
            with closing(connection.cursor(buffered=True)) as cur:
                original.verify_structure(cur, tables if stage == "s2" else variants.definitions(
                    stage, original.ROOT / "sql" / "variants" / stage / "schema.sql"), targets[stage])
            report["preflight"][stage]["final_inventory_verified"] = True
    outcomes = list(report["comparisons"].values())
    states = [detail[stage]["status"] for detail in report["queries"].values() for stage in targets]
    if references:
        states += [detail[stage].get("qualification", "NOT RUN")
                   for detail in report["queries"].values() for stage in targets]
    if {"FAIL", "TIMEOUT"}.intersection(states) or any(outcome["status"] == "FAIL" for outcome in outcomes):
        return "FAIL"
    return "PASS" if len(outcomes) == 2 * len(queries) and all(state == "PASS" for state in states) else "BLOCKED"


def check_resources(connection, directory, *, initial):
    resources = original.recovery_resources(connection, directory)
    capacity.floors({"mysql": resources["mysql_volume_free"], "workspace": resources["workspace_free"]},
                    resources["physical_memory_available"], 0, initial=initial)
    return resources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale-factor", required=True, choices=[original.SCALE, "1"])
    parser.add_argument("--adapt-only", action="store_true")
    parser.add_argument("--approved-sf1-qualification", action="store_true")
    parser.add_argument("--query", type=int, choices=range(1, 23), action="append")
    args = parser.parse_args()
    try:
        require_workload(args.scale_factor, not args.adapt_only, args.approved_sf1_qualification)
    except ValueError as error:
        parser.error(str(error))
    targets = targets_for(args.scale_factor)
    directory = ROOT / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    directory.mkdir(parents=True)
    report = {"scale": args.scale_factor, "version": VERSION, "queries": {}}
    try:
        data, report["manifest_sha256"], queries = workload(args.scale_factor)
        references = accepted_qualification(queries) if args.scale_factor == "1" else None
        if references:
            report["qualification_reference_sha256"] = capacity.QUALIFICATION
        if args.query:
            queries = {number: query for number, query in queries.items() if number in args.query}
        for number, (adaptations, provenance) in queries.items():
            entry = report["queries"][str(number)] = {"provenance": provenance}
            if references:
                entry["answer"] = references[number][1]
            for stage, query in adaptations.items():
                location = directory / stage / f"q{number:02}"
                location.mkdir(parents=True)
                statements = [query.create_view, query.select, f"DROP VIEW {m2.VIEW}"] if query.create_view else [query.select]
                sql = (";\n\n".join(statements) + ";\n").encode("ascii")
                (location / "query.sql").write_bytes(sql)
                entry[stage] = {"schema": targets[stage], "sql_sha256": sha256(sql).hexdigest(),
                                "ordered_output_positions": ORDERS.get(number),
                                "row_limit": m2.ROW_LIMITS.get(number), "numeric_rule": "exact Decimal value",
                                "complexity": complexity(query, number), "status": "NOT RUN"}
        report["status"] = ("PASS" if args.adapt_only else
                            run(directory, report, data, queries, scale=args.scale_factor, references=references))
    except (ValueError, KeyError, OSError, original.mysql.connector.Error) as error:
        report.update(status="FAIL", error=original.error_summary(error))
    write_json(directory / "report.json", report)
    print(f"[{report['status']}] {report.get('error', 'Query equivalence')} | {directory / 'report.json'}")
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
