"""Offline checks for the pilot validator."""

import argparse
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import generate_tpch, validate_tpch


class TpchValidationTests(unittest.TestCase):
    def test_record_structure_and_types(self):
        self.assertEqual(
            validate_tpch.parse_record("4|-12.50|2000-02-29|text |\n", "imdt"),
            ["4", "-12.50", "2000-02-29", "text "],
        )
        for row in [
            "4|-12.50|2000-02-29|text\n",
            "4|-12.50|2000-02-29||text|\n",
            "4|-12|2000-02-29|text|\n",
            "4|-12.50|2001-02-29|text|\n",
        ]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                validate_tpch.parse_record(row, "imdt")

    def test_rejects_duplicate_and_orphaned_composite_keys(self):
        tables = {
            "part": ("i", (0,), 2),
            "partsupp": ("ii", (0, 1), None),
            "lineitem": ("iii", (0, 1), 1),
        }
        relationships = {"lineitem": {"partsupp": (1, 2)}}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "part.tbl").write_text("1|\n2|\n", encoding="ascii")
            child = path / "lineitem.tbl"
            parent = path / "partsupp.tbl"
            with patch.object(validate_tpch, "TABLES", tables), patch.object(
                validate_tpch, "REFERENCES", relationships
            ):
                parent.write_text("1|2|\n1|2|\n", encoding="ascii")
                child.write_text("4|1|2|\n", encoding="ascii")
                with self.assertRaisesRegex(ValueError, "UNIQUE constraint failed"):
                    validate_tpch.validate_tables(path, "1", path)

                parent.write_text("1|2|\n1|3|\n1|4|\n1|5|\n2|6|\n2|7|\n2|8|\n2|9|\n", encoding="ascii")
                child.write_text("4|1|6|\n", encoding="ascii")
                with self.assertRaisesRegex(ValueError, "FOREIGN KEY constraint failed"):
                    validate_tpch.validate_tables(path, "1", path)

    def test_rejects_unresolved_query_substitution(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            templates = path / "queries"
            templates.mkdir()
            (templates / "1.sql").write_text("select :1;\n", encoding="ascii")
            (path / "q01.parameters.tsv").write_text("1\t86\n", encoding="ascii")
            sql = path / "q01.sql"
            with patch.multiple(validate_tpch, SOURCE=path, QUERY_IDS=(1,), PARAMETER_COUNTS=(1,)):
                sql.write_text("-- using 1729 as a seed to the RNG\nselect :1;\n", encoding="ascii")
                with self.assertRaisesRegex(ValueError, "unresolved template directive"):
                    validate_tpch.validate_queries(path, "0.01")
                sql.write_text("-- using 1729 as a seed to the RNG\nselect 86;\n", encoding="ascii")
                self.assertEqual(validate_tpch.validate_queries(path, "0.01")["1"]["substitution_parameters"], ["86"])

    def test_scale_factors_and_expected_cardinalities(self):
        for scale, orders in [("0.010", 15_000), ("1", 1_500_000), ("10.0", 15_000_000)]:
            with self.subTest(scale=scale):
                normalized = generate_tpch.scale_factor(scale)
                self.assertEqual(validate_tpch.expected_rows("orders", normalized), orders)
                self.assertEqual(validate_tpch.expected_rows("partsupp", normalized),
                                 4 * validate_tpch.expected_rows("part", normalized))
                self.assertEqual(validate_tpch.expected_rows("nation", normalized), 25)
        for invalid in ["0", "0.0001", "1.5", "100", "../10"]:
            with self.subTest(scale=invalid), self.assertRaises(argparse.ArgumentTypeError):
                generate_tpch.scale_factor(invalid)

    def test_selected_scale_is_forwarded_to_both_generators(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build = root / "build"
            source = build / "source"
            (source / "queries").mkdir(parents=True)
            for name in ["dbgen.exe", "qgen.exe", "dists.dss", "queries/11.sql"]:
                (source / name).touch()
            with patch.multiple(generate_tpch, ROOT=root, BUILD=build, SOURCE=source,
                                QUERY_IDS=(11,), SF10_GENERATION_GATE_OPEN=True), patch.object(
                generate_tpch.shutil, "disk_usage", return_value=SimpleNamespace(free=100 * 1024**3)
            ), patch.object(generate_tpch.subprocess, "run") as run:
                run.side_effect = [
                    generate_tpch.subprocess.CompletedProcess([], code, b"", b"")
                    for code in [1, 0, 0, 0]
                ]
                generate_tpch.generate("10", False, approved_sf10=True)
                for call in run.call_args_list[2:]:
                    argv = call.args[0]
                    self.assertEqual(argv[argv.index("-s") + 1], "10")

    def test_checks_scale_dependent_q11_threshold(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "queries").mkdir()
            (path / "queries" / "11.sql").write_text("select :2;\n", encoding="ascii")
            with patch.multiple(validate_tpch, SOURCE=path, QUERY_IDS=(11,), PARAMETER_COUNTS=(2,)):
                for scale, threshold in [("0.01", "0.0100000000"), ("1", "0.0001000000"),
                                         ("10", "0.0000100000")]:
                    with self.subTest(scale=scale):
                        (path / "q11.sql").write_text(
                            f"-- using 1729 as a seed to the RNG\nselect {threshold};\n", encoding="ascii"
                        )
                        (path / "q11.parameters.tsv").write_text(
                            f"11\tARGENTINA\t{threshold}\n", encoding="ascii"
                        )
                        validate_tpch.validate_queries(path, scale)
                with self.assertRaisesRegex(ValueError, "threshold does not match"):
                    validate_tpch.validate_queries(path, "0.01")
