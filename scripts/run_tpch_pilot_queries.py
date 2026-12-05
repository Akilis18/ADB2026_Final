"""Adapt the hashed M1 raw pilot workload and run M2 functional checks."""

from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from hashlib import sha256
import json
import re
from time import perf_counter

import mysql.connector

if __package__:
    from .tpch_pilot import (
        REPORTS, arguments, artifacts, canonical, error_summary, pilot_session,
        schema_tables, source_rows, verify_content, verify_structure, warning_codes,
    )
else:
    from tpch_pilot import (
        REPORTS, arguments, artifacts, canonical, error_summary, pilot_session,
        schema_tables, source_rows, verify_content, verify_structure, warning_codes,
    )


VIEW = "m2_q15_revenue"
ROW_LIMITS = {2: 100, 3: 10, 10: 20, 18: 100, 21: 100}
COLUMN_COUNTS = (10, 8, 4, 2, 2, 1, 4, 2, 3, 8, 2, 3, 2, 1, 5, 4, 1, 6, 1, 2, 2, 3)
TAIL = re.compile(r"(?im)^set rowcount (-?\d+)[ \t]*\n[ \t]*go[ \t]*\s*\Z")


@dataclass(frozen=True)
class Query:
    select: str
    create_view: str | None = None


def adapt(raw, query):
    raw = raw.replace("\r\n", "\n")
    rowcount = TAIL.search(raw)
    if rowcount is None or int(rowcount[1]) != ROW_LIMITS.get(query, -1):
        raise ValueError(f"Unexpected Q{query} row-count directive.")
    body = re.sub(r"(?m)^-- .*\n", "", raw[:rowcount.start()]).strip()
    statements = [piece.strip() for piece in body.split(";") if piece.strip()]
    if query == 15:
        if (len(statements) != 3 or
                not re.match(r"create view revenue0 \(supplier_no, total_revenue\) as\s", statements[0], re.I) or
                not re.fullmatch(r"drop view revenue0", statements[2], re.I) or
                not re.match(r"select\s", statements[1], re.I)):
            raise ValueError("Unexpected Q15 view lifecycle.")
        create = re.sub(r"(?i)^create view revenue0\b", f"CREATE SQL SECURITY INVOKER VIEW {VIEW}",
                        statements[0], count=1)
        return Query(re.sub(r"(?i)\brevenue0\b", VIEW, statements[1]), create)
    if len(statements) != 1 or not re.match(r"select\s", statements[0], re.I):
        raise ValueError(f"Expected one analytical SELECT for Q{query}.")
    sql = statements[0]
    if query == 1:
        sql, count = re.subn(r"(interval\s+'\d+'\s+day)\s*\(3\)", r"\1", sql, flags=re.I)
        if count != 1:
            raise ValueError("Expected one Q1 interval precision suffix.")
    if query == 13:
        sql, aliases = re.subn(r"(?i)\bas c_orders\s*\(c_custkey, c_count\)", "as c_orders", sql)
        sql, inner = re.subn(r"(?i)\bcount\(o_orderkey\)", "count(o_orderkey) as c_count", sql)
        if (aliases, inner) != (1, 1):
            raise ValueError("Unexpected Q13 derived-table aliases.")
    if query in ROW_LIMITS:
        if not re.search(r"\border\s+by\b", sql, re.I):
            raise ValueError(f"Q{query} requires an ORDER BY before limiting output.")
        sql += f"\nLIMIT {ROW_LIMITS[query]}"
    return Query(sql)


def lifecycle(cur, query, warnings):
    created = False
    try:
        if query.create_view:
            cur.execute("SELECT COUNT(*) FROM information_schema.TABLES "
                        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s", (VIEW,))
            if cur.fetchone()[0]:
                raise ValueError(f"Reserved view name {VIEW} already exists. Inspect it before retrying.")
            cur.execute(query.create_view)
            created = True
            warnings.extend(warning_codes(cur))
        cur.execute(query.select)
        columns = list(cur.column_names)
        rows = cur.fetchall()
        warnings.extend(warning_codes(cur))
        return columns, rows
    finally:
        if created:
            try:
                cur.execute(f"DROP VIEW {VIEW}")
                warnings.extend(warning_codes(cur))
            except mysql.connector.Error as error:
                raise ValueError(f"Q15 cleanup failed for {VIEW}: {error_summary(error)}. "
                                 "Inspect the reserved view before retrying.") from error


def add_months(start, months):
    year, month = divmod(start.year * 12 + start.month - 1 + months, 12)
    return date(year, month + 1, start.day)


def expected_results(data, tables, parameters):
    by_name = {table.name: table for table in tables}

    def rows(name):
        return source_rows(data / f"{name}.tbl", by_name[name])

    q4_start = date.fromisoformat(parameters["4"][0])
    q6_start = date.fromisoformat(parameters["6"][0])
    q6_discount, q6_quantity = map(Decimal, parameters["6"][1:])
    q15_start = date.fromisoformat(parameters["15"][0])
    q4_end, q6_end, q15_end = (add_months(start, months)
                              for start, months in [(q4_start, 3), (q6_start, 12), (q15_start, 3)])
    late_orders = set()
    q6_revenue = None
    supplier_revenue = defaultdict(Decimal)
    for line in rows("lineitem"):
        if line[11] < line[12]:
            late_orders.add(line[0])
        if (q6_start <= line[10] < q6_end and line[4] < q6_quantity
                and abs(line[6] - q6_discount) <= Decimal("0.01")):
            q6_revenue = (q6_revenue or Decimal(0)) + line[5] * line[6]
        if q15_start <= line[10] < q15_end:
            supplier_revenue[line[2]] += line[5] * (1 - line[6])

    q4 = Counter()
    order_counts = dict.fromkeys((customer[0] for customer in rows("customer")), 0)
    words = re.compile(".*".join(map(re.escape, parameters["13"])))
    for order in rows("orders"):
        if q4_start <= order[4] < q4_end and order[0] in late_orders:
            q4[order[5].rstrip(" ")] += 1
        if not words.search(order[8]):
            order_counts[order[1]] += 1
    q13 = sorted(Counter(order_counts.values()).items(), key=lambda row: (row[1], row[0]), reverse=True)
    max_revenue = max(supplier_revenue.values(), default=None)
    q15 = [(supplier[0], supplier[1].rstrip(" "), supplier[2], supplier[4].rstrip(" "),
            supplier_revenue[supplier[0]])
           for supplier in rows("supplier")
           if supplier[0] in supplier_revenue and supplier_revenue[supplier[0]] == max_revenue]
    return {4: sorted(q4.items()), 6: [(q6_revenue,)], 13: q13, 15: sorted(q15)}


def inspect_result(query, columns, rows, expected):
    count = COLUMN_COUNTS[query - 1]
    if len(columns) != count or any(len(row) != count for row in rows):
        raise ValueError(f"Q{query} has unexpected result shape.")
    if query in ROW_LIMITS and len(rows) > ROW_LIMITS[query]:
        raise ValueError(f"Q{query} exceeded its row limit.")
    if expected is not None and rows != expected:
        raise ValueError(f"Q{query} differs from the independent source calculation.")
    digest = sha256()
    for row in rows:
        digest.update(json.dumps([canonical(value) for value in row], ensure_ascii=True,
                                 separators=(",", ":")).encode("ascii") + b"\n")
    return digest.hexdigest()


def main():
    parser = arguments(__doc__)
    parser.add_argument("--adapt-only", action="store_true", help="Write local MySQL SQL without a database connection.")
    args = parser.parse_args()
    REPORTS.mkdir(parents=True, exist_ok=True)
    report_file = REPORTS / ("adaptation.json" if args.adapt_only else "queries.json")
    sql_dir = REPORTS / "adapted"
    sql_dir.mkdir(exist_ok=True)
    report = {"scale_factor": args.scale_factor, "schema": args.schema, "queries": {}}
    try:
        data, queries, manifest, report["manifest_sha256"] = artifacts(include_queries=True)
        parameters = {q: entry["substitution_parameters"] for q, entry in manifest["queries"].items()}
        adapted = {}
        for number in range(1, 23):
            entry = manifest["queries"][str(number)]
            query = adapt((queries / entry["file"]).read_text(encoding="ascii"), number)
            adapted[number] = query
            statements = [query.select] if not query.create_view else [
                query.create_view, query.select, f"DROP VIEW {VIEW}"
            ]
            output = (";\n\n".join(statements) + ";\n").encode("ascii")
            (sql_dir / f"q{number:02}.sql").write_bytes(output)
            report["queries"][number] = {
                "raw_sha256": entry["sha256"], "adapted_sha256": sha256(output).hexdigest(),
                "parameters": parameters[str(number)], "status": "NOT RUN",
            }
        if args.adapt_only:
            report["status"] = "PASS"
        else:
            tables = schema_tables()
            expectations = expected_results(data, tables, parameters)
            report["independent_checks"] = sorted(expectations)
            with pilot_session(args.scale_factor, args.schema) as connection:
                with closing(connection.cursor(buffered=True)) as cur:
                    verify_structure(cur, tables)
                    verify_content(connection, data, tables)
                    for number, query in adapted.items():
                        entry = report["queries"][number]
                        entry["warnings"] = []
                        start = perf_counter()
                        try:
                            columns, rows = lifecycle(cur, query, entry["warnings"])
                            entry.update(columns=columns, rows=len(rows),
                                         result_sha256=inspect_result(number, columns, rows, expectations.get(number)))
                            if entry["warnings"]:
                                raise ValueError("MySQL reported warnings.")
                            entry["status"] = "PASS"
                        except (ValueError, mysql.connector.Error) as error:
                            entry.update(status="FAIL", error=error_summary(error))
                        finally:
                            entry["diagnostic_seconds"] = perf_counter() - start
            report["status"] = "PASS" if all(entry["status"] == "PASS" for entry in report["queries"].values()) else "FAIL"
    except (ValueError, KeyError, OSError, mysql.connector.Error) as error:
        report.update(status="FAIL", error=error_summary(error))
    report_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"[{report['status']}] {report.get('error', 'Pilot query workflow').rstrip('.')}. Report: {report_file}")
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
