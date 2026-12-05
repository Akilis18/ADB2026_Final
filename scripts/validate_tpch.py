"""Validate the M1 pilot and record local data and raw query manifests."""

import argparse
from contextlib import closing
from datetime import date
from decimal import Decimal
from hashlib import file_digest
import json
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory

if __package__:
    from .generate_tpch import BUILD, QUERY_IDS, SEED, SOURCE, output_paths, scale_factor
else:
    from generate_tpch import BUILD, QUERY_IDS, SEED, SOURCE, output_paths, scale_factor


# Dependency order, field types, key columns and SF 1 base cardinalities.
TABLES = {
    "region": ("itt", (0,), 5),
    "nation": ("itit", (0,), 25),
    "supplier": ("ittitmt", (0,), 10_000),
    "customer": ("ittitmtt", (0,), 150_000),
    "part": ("ittttitmt", (0,), 200_000),
    "partsupp": ("iiimt", (0, 1), None),
    "orders": ("iitmdttit", (0,), 1_500_000),
    "lineitem": ("iiiiimmmttdddttt", (0, 3), None),
}
REFERENCES = {
    "nation": {"region": (2,)},
    "supplier": {"nation": (3,)},
    "customer": {"nation": (3,)},
    "partsupp": {"part": (0,), "supplier": (1,)},
    "orders": {"customer": (1,)},
    "lineitem": {"orders": (0,), "partsupp": (1, 2)},
}
FIELD_PATTERNS = {
    "i": re.compile(r"[0-9]+"),
    "m": re.compile(r"-?[0-9]{1,13}\.[0-9]{2}"),
    "d": re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}"),
}
PLACEHOLDER = re.compile(r":(?:[0-9]+|[bcenoqsx])(?=\b|[^A-Za-z0-9_]|$)")
PARAMETER_COUNTS = (1, 3, 2, 1, 2, 3, 2, 3, 1, 1, 2, 3, 2, 1, 1, 10, 2, 1, 6, 3, 1, 7)


def describe_file(path):
    with path.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": digest}


def parse_record(line, fields):
    if not line.endswith("|\n"):
        raise ValueError("expected a trailing pipe and line break")
    values = line[:-2].split("|")
    if len(values) != len(fields):
        raise ValueError(f"expected {len(fields)} fields, found {len(values)}")
    for value, kind in zip(values, fields, strict=True):
        if kind == "t":
            if not value.strip() or not value.isprintable():
                raise ValueError("expected a printable, nonempty text field")
        elif not FIELD_PATTERNS[kind].fullmatch(value):
            raise ValueError(f"invalid field of type {kind}")
        elif kind == "d":
            date.fromisoformat(value)
    return values


def expected_rows(table, scale):
    base = TABLES[table][2]
    if table in {"region", "nation", "lineitem"}:
        return base
    if table == "partsupp":
        return 4 * expected_rows("part", scale)
    if Decimal(scale) < 1:
        # Match driver.c: parse as double, truncate the thousandths, then
        # rescale and clamp the base. REGION and NATION are excluded.
        return max(1, (int(1000 * float(scale)) * base) // 1000)
    return int(Decimal(scale)) * base


def validate_tables(directory, scale, scratch):
    expected_files = {f"{table}.tbl" for table in TABLES}
    if {path.name for path in directory.glob("*.tbl")} != expected_files:
        raise ValueError(f"Expected exactly the eight standard .tbl files in {directory}")
    manifest = {}
    with TemporaryDirectory(prefix="validation-", dir=scratch) as work:
        with closing(sqlite3.connect(Path(work) / "keys.sqlite")) as index:
            index.execute("PRAGMA foreign_keys = ON")
            index.execute("PRAGMA cache_size = -32768")
            index.execute("PRAGMA temp_store = FILE")
            for table, (fields, primary, _) in TABLES.items():
                references = REFERENCES.get(table, {})
                # Identifiers come exclusively from the static TPC-H schema maps.
                columns = sorted(set(primary).union(*references.values()))
                definitions = [f"c{i} INTEGER NOT NULL" for i in columns]
                definitions.append("PRIMARY KEY (" + ", ".join(f"c{i}" for i in primary) + ")")
                for parent, foreign in references.items():
                    definitions.append(
                        "FOREIGN KEY (" + ", ".join(f"c{i}" for i in foreign) + f") REFERENCES {parent}"
                    )
                index.execute(f"CREATE TABLE {table} ({', '.join(definitions)}) WITHOUT ROWID")
                placeholders = ", ".join("?" for _ in columns)
                insert = f"INSERT INTO {table} VALUES ({placeholders})"
                path = directory / f"{table}.tbl"
                rows = 0
                with index, path.open(encoding="ascii") as stream:
                    for rows, line in enumerate(stream, 1):
                        try:
                            values = parse_record(line, fields)
                            index.execute(insert, tuple(int(values[i]) for i in columns))
                        except (ValueError, OverflowError, sqlite3.IntegrityError) as error:
                            raise ValueError(f"{path.name}:{rows}: {error}") from error
                expected = expected_rows(table, scale)
                if not rows or (expected is not None and rows != expected):
                    raise ValueError(f"{path.name}: unexpected row count {rows}, expected {expected}")
                manifest[table] = {
                    **describe_file(path),
                    "rows": rows,
                    "expected_rows": expected,
                    "cardinality_rule": "1–7 lines per order" if table == "lineitem"
                    else "fixed lookup size" if table in {"region", "nation"}
                    else "four suppliers per part" if table == "partsupp" else "DBGEN scaled base",
                }
            groups, invalid = index.execute(
                "SELECT count(*), sum(n < 1 OR n > 7 OR first <> 1 OR last <> n) FROM "
                "(SELECT count(*) AS n, min(c3) AS first, max(c3) AS last FROM lineitem GROUP BY c0)"
            ).fetchone()
            if groups != manifest["orders"]["rows"] or invalid:
                raise ValueError("Expected 1–7 contiguous LINEITEM rows per order")
            groups, invalid = index.execute(
                "SELECT count(*), sum(n <> 4) FROM (SELECT count(*) AS n FROM partsupp GROUP BY c0)"
            ).fetchone()
            if groups != manifest["part"]["rows"] or invalid:
                raise ValueError("Expected four PARTSUPP rows per part")
    return manifest


def validate_queries(directory, scale, qualification=False):
    expected = {f"q{query:02}.sql" for query in QUERY_IDS}
    if {path.name for path in directory.glob("*.sql")} != expected:
        raise ValueError(f"Expected precisely Q1–Q22 in {directory}")
    manifest = {}
    for query, count in zip(QUERY_IDS, PARAMETER_COUNTS, strict=True):
        sql = directory / f"q{query:02}.sql"
        params = directory / f"q{query:02}.parameters.tsv"
        template = SOURCE / "queries" / f"{query}.sql"
        text = sql.read_text(encoding="ascii")
        banner = "-- using default substitutions" if qualification else f"-- using {SEED} as a seed to the RNG"
        if (not re.search(r"\bselect\b", text, re.IGNORECASE) or PLACEHOLDER.search(text)
                or banner not in text):
            raise ValueError(f"{sql.name}: missing SQL or parameter-mode marker, or unresolved template directive")
        parameter_lines = params.read_text(encoding="ascii").splitlines()
        if len(parameter_lines) != 1:
            raise ValueError(f"{params.name}: expected exactly one parameter record")
        identifier, *values = parameter_lines[0].split("\t")
        if identifier != str(query) or len(values) != count or not all(values):
            raise ValueError(f"{params.name}: incorrect query ID or substitution count")
        if query == 11:
            threshold = f"{0.0001 / float(scale):.10f}"
            if (not re.fullmatch(r"[0-9]+\.[0-9]+", values[1].strip())
                    or Decimal(values[1]) != Decimal(threshold) or threshold not in text):
                raise ValueError(f"{sql.name}: Q11 threshold does not match scale {scale}")
        manifest[str(query)] = {
            **describe_file(sql),
            "template": describe_file(template),
            "parameter_log": describe_file(params),
            "substitution_parameters": values,
        }
    return manifest


def validate_run(scale, repeat, qualification=False):
    data, queries = output_paths(scale, repeat)
    generation = json.loads((queries / "generation.json").read_text(encoding="utf-8"))
    if (generation.get("scale_factor") != scale
            or generation.get("qgen_seed") != (None if qualification else SEED)
            or generation.get("parameter_mode", "seeded") != ("qualification" if qualification else "seeded")):
        raise ValueError(f"Generation metadata does not match the selected scale and parameter mode in {queries}")
    return {"tables": validate_tables(data, scale, BUILD),
            "queries": validate_queries(queries, scale, qualification)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale-factor", required=True, type=scale_factor)
    parser.add_argument("--compare-repeat", action="store_true")
    parser.add_argument("--qualification", action="store_true", help="Validate SF 1 default-parameter artifacts.")
    args = parser.parse_args()
    try:
        scale = args.scale_factor
        if args.qualification and (scale != "1" or args.compare_repeat):
            raise ValueError("Qualification mode requires a primary SF 1 run.")
        artifacts = validate_run(scale, False, args.qualification)
        if args.compare_repeat and artifacts != validate_run(scale, True):
            raise ValueError("Repeat generation differs from the primary artifact manifest")
        manifest = {
            "scale_factor": scale,
            "qgen_seed": None if args.qualification else SEED,
            "repeat_matches": True if args.compare_repeat else None,
            **artifacts,
        }
        if args.qualification:
            manifest["parameter_mode"] = "qualification"
        _, queries = output_paths(scale, False)
        output = queries / "artifact-manifest.json"
        output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"[FAIL] {error}", file=sys.stderr)
        return 1
    print(f"[PASS] Eight SF {scale} tables and Q1–Q22 validated. Manifest at {output}.")
    if args.compare_repeat:
        print("[PASS] All eight datasets, 22 SQL files and 22 parameter logs match the repeat.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
