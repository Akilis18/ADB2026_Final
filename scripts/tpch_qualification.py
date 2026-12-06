"""Compare MySQL SF 1 results with the toolkit's qualification answers."""

import argparse
from collections import defaultdict
from contextlib import closing
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from itertools import groupby
import json
from time import perf_counter

import mysql.connector

if __package__:
    from . import run_tpch_pilot_queries as runner
    from . import tpch_pilot as pilot
else:
    import run_tpch_pilot_queries as runner
    import tpch_pilot as pilot


# Per-column types and Clause 2.1.3.5 tolerances: t=text, i=integer,
# d=date, e=exact decimal, s=SUM, a=AVG, r=ratio, m=mixed ratio/SUM.
# Positive order positions are ascending, negative ones descending.
RULES = {
    1: ("ttesssaaai", (1, 2)), 2: ("ettitttt", (-1, 3, 2, 4)),
    3: ("isdi", (-2, 3)), 4: ("ti", (1,)), 5: ("ts", (-2,)),
    6: ("s", ()), 7: ("ttis", (1, 2, 3)), 8: ("im", (1,)),
    9: ("tis", (1, -2)), 10: ("itsetttt", (-3,)),
    11: ("is", (-2,)), 12: ("tii", (1,)), 13: ("ii", (-2, -1)),
    14: ("m", ()), 15: ("ittts", (1,)), 16: ("ttii", (-4, 1, 2, 3)),
    17: ("m", ()), 18: ("tiidee", (-5, 4)), 19: ("s", ()),
    20: ("tt", (1,)), 21: ("ti", (-2, 1)), 22: ("tis", (1,)),
}
EXACT = "tide"
ANSWERS = pilot.ROOT / "vendor" / "TPC-H V3.0.1" / "TPC-H V3.0.1" / "dbgen" / "answers"
REPORTS = pilot.REPORTS / "sf1"


def typed(value, kind, *, reference=False):
    if value is None:
        return None
    if reference:
        value = value.strip()
        if value == "NULL" and kind != "t":
            return None
        if kind == "i":
            return int(value)
        if kind == "d":
            return date.fromisoformat(value)
        if kind != "t":
            value = Decimal(value)
    if kind == "t" and isinstance(value, str):
        return value.strip(" ")
    if kind == "i" and isinstance(value, Decimal) and value.is_finite() and value == value.to_integral_value():
        return int(value)
    if (kind == "i" and type(value) is int) or (kind == "d" and type(value) is date):
        return value
    if kind in "esarm" and isinstance(value, (Decimal, int)):
        result = Decimal(value)
        if result.is_finite():
            return result
    raise ValueError(f"Unexpected {'reference' if reference else 'actual'} value for type {kind}")


def reference_rows(path, kinds):
    with path.open(encoding="ascii") as file:
        header = next(file, "").rstrip("\r\n").split("|")
        if len(header) != len(kinds):
            raise ValueError(f"{path.name}: header width mismatch")
        rows = []
        for line in file:
            fields = line.rstrip("\r\n").split("|")
            if len(fields) != len(kinds):
                raise ValueError(f"{path.name}: answer row has the wrong width")
            rows.append(tuple(typed(value, kind, reference=True)
                              for value, kind in zip(fields, kinds, strict=True)))
    return rows


def agrees(actual, expected, kind):
    if kind in EXACT or actual is None or expected is None:
        return actual == expected
    if kind in "sm" and abs(actual - expected) > 100:
        return False
    if kind in "arm":
        low, high = sorted((expected * Decimal("0.99"), expected * Decimal("1.01")))
        return low <= actual.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) <= high
    return True


def tie_key(row, order):
    return tuple(row[abs(position) - 1] for position in order)


def in_order(rows, order):
    for left, right in zip(rows, rows[1:]):
        for position, a, b in zip(order, tie_key(left, order), tie_key(right, order), strict=True):
            if a != b:
                # MySQL places NULL first ascending and last descending.
                ascending = b is not None and (a is None or a < b)
                if ascending != (position > 0):
                    return False
                break
    return True


def compare_group(actual, expected, kinds, observations=None):
    positions = tuple(i for i, kind in enumerate(kinds) if kind in EXACT)

    def identity(row):
        return tuple(row[i] for i in positions)

    references, observed = defaultdict(list), defaultdict(list)
    for row in expected:
        references[identity(row)].append(row)
    for row in actual:
        observed[identity(row)].append(row)
    if references.keys() != observed.keys():
        missing = list(references.keys() - observed.keys())[:3]
        extra = list(observed.keys() - references.keys())[:3]
        raise ValueError(f"Exact values differ; missing {missing!r}, extra {extra!r}")
    for key, wanted in references.items():
        rows = observed[key]
        if len(rows) != len(wanted):
            raise ValueError(f"Row multiplicity differs for {key!r}")
        if len(positions) == len(kinds):
            continue
        assigned = {}

        def match(index, visited):
            for candidate, target in enumerate(wanted):
                if candidate in visited or not all(
                    agrees(a, e, k) for a, e, k in zip(rows[index], target, kinds, strict=True)
                ):
                    continue
                visited.add(candidate)
                if candidate not in assigned or match(assigned[candidate], visited):
                    assigned[candidate] = index
                    return True
            return False

        for i, row in enumerate(rows):
            if not match(i, set()):
                raise ValueError(f"Numeric comparison differs for {row!r}; expected {wanted[:3]!r}")
        if observations is not None:
            for candidate, observed_index in assigned.items():
                for column, (a, e, kind) in enumerate(zip(rows[observed_index], wanted[candidate], kinds, strict=True)):
                    if kind not in EXACT and a is not None and e is not None:
                        observations[column] = max(observations.get(column, Decimal(0)), abs(a - e))


def compare(query, actual, expected, *, observations=None):
    kinds, order = RULES[query]
    if len(actual) != len(expected):
        raise ValueError(f"Row count differs: observed {len(actual)}, reference {len(expected)}")
    if any(len(row) != len(kinds) for row in actual):
        raise ValueError("Result column count differs.")
    actual = [tuple(typed(value, kind) for value, kind in zip(row, kinds, strict=True)) for row in actual]
    if not in_order(actual, order):
        raise ValueError("Actual rows violate the query's ORDER BY.")
    start = 0
    for _, block in groupby(expected, lambda row: tie_key(row, order)):
        group = list(block)
        try:
            compare_group(actual[start:start + len(group)], group, kinds, observations)
        except ValueError as error:
            raise ValueError(f"At reference row {start + 1}: {error}") from error
        start += len(group)


def prepare(raw, manifest, report):
    path = REPORTS / "adapted"
    path.mkdir(parents=True, exist_ok=True)
    prepared = {}
    for query, (kinds, ordering) in RULES.items():
        original = manifest["queries"][str(query)]
        answer = ANSWERS / f"q{query}.out"
        expected = reference_rows(answer, kinds)
        adapted = runner.adapt((raw / original["file"]).read_text(encoding="ascii"), query)
        statements = ([adapted.create_view, adapted.select, f"DROP VIEW {runner.VIEW}"]
                      if adapted.create_view else [adapted.select])
        sql = (";\n\n".join(statements) + ";\n").encode("ascii")
        (path / f"q{query:02}.sql").write_bytes(sql)
        report[str(query)] = {
            "execution": "NOT RUN", "comparison": "NOT RUN", "expected_rows": len(expected),
            "reference": pilot.describe_file(answer), "column_rules": kinds, "order_columns": ordering,
            "parameters": original["substitution_parameters"], "template": original["template"],
            "raw_sha256": original["sha256"], "adapted_sha256": sha256(sql).hexdigest(),
        }
        prepared[query] = adapted, expected
    return prepared


def execute(prepared, schema, report):
    results = REPORTS / "results"
    results.mkdir(exist_ok=True)
    with pilot.pilot_session("1", schema) as db, closing(db.cursor(buffered=True)) as cur:
        pilot.verify_structure(cur, pilot.schema_tables(), schema)
        for number, (query, expected) in prepared.items():
            entry = report[str(number)]
            warnings = entry["warnings"] = []
            start = perf_counter()
            try:
                columns, actual = runner.lifecycle(cur, query, warnings)
                entry.update(execution="PASS", columns=columns, actual_rows=len(actual))
                values = [[pilot.canonical(value) for value in row] for row in actual]
                payload = ("\n".join(json.dumps(row, ensure_ascii=True, separators=(",", ":"))
                                     for row in values) + ("\n" if values else "")).encode("ascii")
                (results / f"q{number:02}.jsonl").write_bytes(payload)
                entry["result_sha256"] = sha256(payload).hexdigest()
                if warnings:
                    raise ValueError("Query reported SQL warnings.")
                if len(columns) != len(RULES[number][0]):
                    raise ValueError("Result header width differs.")
                compare(number, actual, expected)
                entry["comparison"] = "PASS"
            except (ValueError, mysql.connector.Error) as error:
                if entry["execution"] == "PASS":
                    entry["comparison"] = "FAIL"
                else:
                    entry["execution"] = "FAIL"
                entry["error"] = pilot.error_summary(error)
            finally:
                entry["diagnostic_seconds"] = perf_counter() - start
        pilot.verify_structure(cur, pilot.schema_tables(), schema)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", required=True, choices=[pilot.TARGETS["1"]])
    parser.add_argument("--adapt-only", action="store_true")
    args = parser.parse_args()
    REPORTS.mkdir(parents=True, exist_ok=True)
    report = {"schema": args.schema, "scale_factor": "1", "queries": {}}
    run = REPORTS / ("adaptation.json" if args.adapt_only else "qualification.json")
    if run.exists() and not args.adapt_only:
        # Preserve previous observed failures and results before an explicit rerun.
        archive = REPORTS / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
        archive.mkdir()
        run.rename(archive / run.name)
        values = REPORTS / "results"
        if values.exists():
            values.rename(archive / values.name)
    try:
        _, raw, manifest, report["manifest_sha256"] = pilot.artifacts("1", include_queries=True)
        prepared = prepare(raw, manifest, report["queries"])
        if not args.adapt_only:
            execute(prepared, args.schema, report["queries"])
        report["status"] = ("PASS" if args.adapt_only or
                            all(q["comparison"] == "PASS" for q in report["queries"].values()) else "FAIL")
    except (ValueError, ArithmeticError, KeyError, OSError, mysql.connector.Error) as error:
        report.update(status="FAIL", error=pilot.error_summary(error))
    run.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"[{report['status']}] Qualification {'adaptation' if args.adapt_only else 'comparison'}. Report: {run}")
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
