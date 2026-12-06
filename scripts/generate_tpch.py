"""Generate TPC-H tables and a seeded raw QGEN workload at a selected scale."""

import argparse
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from time import perf_counter


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "tpch"
SOURCE = BUILD / "source"
SEED = 1729
QUERY_IDS = range(1, 23)
SF10_GENERATION_GATE_OPEN = False


def scale_factor(value):
    if not re.fullmatch(r"[0-9]{1,2}(?:\.[0-9]{1,3})?", value):
        raise argparse.ArgumentTypeError("Use a decimal scale with up to three fractional digits.")
    number = Decimal(value)
    if not Decimal("0.001") <= number <= 10 or (number >= 1 and number % 1):
        raise argparse.ArgumentTypeError("Use a scale below 1 or an integer scale from 1 to 10.")
    return format(number.normalize(), "f")


def output_paths(scale, repeat):
    if repeat:
        return BUILD / "repeat" / f"sf{scale}", BUILD / "repeat" / "queries"
    return ROOT / "data" / f"sf{scale}", BUILD / "queries" / f"sf{scale}"


def new_directory(path):
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise ValueError(f"Refusing to overwrite output at {path}")
    path.mkdir(parents=True, exist_ok=True)


def generate(scale, repeat, qualification=False, *, approved_sf10=False):
    if Decimal(scale) == 10 and (not approved_sf10 or not SF10_GENERATION_GATE_OPEN):
        raise ValueError("SF 10 generation requires separate execution approval.")
    if qualification and (scale != "1" or repeat):
        raise ValueError("Qualification mode requires a primary SF 1 run.")
    data, queries = output_paths(scale, repeat)
    distribution = SOURCE / "dists.dss"
    dbgen = SOURCE / "dbgen.exe"
    qgen = SOURCE / "qgen.exe"
    for path in [dbgen, qgen, distribution, *(SOURCE / "queries" / f"{q}.sql" for q in QUERY_IDS)]:
        if not path.is_file():
            raise ValueError(f"Required build or runtime file missing: {path}")
    minimum_bytes = max(32 * 1024**2, int(3 * 1024**3 * Decimal(scale)))
    if shutil.disk_usage(ROOT).free < minimum_bytes:
        raise ValueError(f"Generation disk guard requires at least {minimum_bytes:,} free bytes.")
    new_directory(data)
    new_directory(queries)

    # Ignore inherited toolkit overrides and explicitly select the local runtime files.
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("DSS_")}
    env.update(DSS_PATH=str(data), DSS_QUERY=str(SOURCE / "queries"))
    env["LC_ALL"] = "C"
    invocations = []

    def run(args, cwd, output, expected_exit=0):
        start = perf_counter()
        result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, check=False)
        output.write_bytes(result.stdout)
        stderr = output.with_suffix(".stderr.log")
        stderr.write_bytes(result.stderr)
        invocations.append({
            "argv": [str(arg) for arg in args],
            "cwd": str(cwd),
            "stdout": str(output),
            "stderr": str(stderr),
            "exit_code": result.returncode,
            "wall_seconds": perf_counter() - start,
        })
        if result.returncode != expected_exit:
            raise ValueError(f"{args[0].name} exited {result.returncode}. See {stderr}.")

    try:
        run([dbgen, "-h"], data, data / "dbgen-help.log", expected_exit=1)
        run([qgen, "-h"], queries, queries / "qgen-help.log")
        run([dbgen, "-b", str(distribution), "-s", scale], data, data / "dbgen.log")
        parameters = ["-d"] if qualification else ["-r", str(SEED)]
        for query in QUERY_IDS:
            run([qgen, "-b", str(distribution), "-s", scale, *parameters,
                 "-l", f"q{query:02}.parameters.tsv", str(query)],
                queries, queries / f"q{query:02}.sql")
    finally:
        (queries / "generation.json").write_text(json.dumps({
            "scale_factor": scale,
            "qgen_seed": None if qualification else SEED,
            "parameter_mode": "qualification" if qualification else "seeded",
            "environment_overrides": {"DSS_PATH": str(data), "DSS_QUERY": env["DSS_QUERY"], "LC_ALL": "C"},
            "invocations": invocations,
        }, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale-factor", required=True, type=scale_factor)
    parser.add_argument("--repeat", action="store_true", help="Generate into separate reproducibility directories.")
    parser.add_argument("--qualification", action="store_true", help="Use default QGEN parameters for SF 1.")
    parser.add_argument("--approved-sf10-generation", action="store_true",
                        help="Confirm separate approval for SF 10 generation.")
    args = parser.parse_args()
    try:
        generate(args.scale_factor, args.repeat, args.qualification,
                 approved_sf10=args.approved_sf10_generation)
    except (OSError, ValueError) as error:
        print(f"[FAIL] {error}", file=sys.stderr)
        return 1
    data, queries = output_paths(args.scale_factor, args.repeat)
    print(f"[PASS] Generated SF {args.scale_factor} tables in {data} and Q1–Q22 in {queries}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
