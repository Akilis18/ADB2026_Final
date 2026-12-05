"""Offline tests for the SF 1 answer comparator and target restrictions."""

from decimal import Decimal
from contextlib import nullcontext, redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from scripts import tpch_pilot as pilot
from scripts import tpch_qualification as qualification


class QualificationTests(unittest.TestCase):
    def test_schema_mapping_and_wrong_scale(self):
        pilot.require_target("1", "tpch_original_sf1")
        for scale, schema in [("1", pilot.SCHEMA), ("0.01", "tpch_original_sf1"),
                              ("10", "tpch_original_sf10")]:
            with self.subTest(scale=scale, schema=schema), self.assertRaises(ValueError):
                pilot.require_target(scale, schema)

    def test_reference_layout_and_exact_values(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "q12.out"
            path.write_text("mode|high|low\nMAIL   | 2 | 3\n", encoding="ascii")
            expected = qualification.reference_rows(path, "tii")
            qualification.compare(12, [("MAIL", Decimal("2"), 3)], expected)
            with self.assertRaisesRegex(ValueError, "Exact values differ"):
                qualification.compare(12, [("mail", 2, 3)], expected)
            with self.assertRaises(ValueError):
                qualification.compare(12, [("MAIL", Decimal("2.01"), 3)], expected)

    def test_decimal_sum_and_mixed_rules(self):
        D = Decimal
        qualification.compare(6, [(D("1100.0000"),)], [(D("1000.00"),)])
        with self.assertRaisesRegex(ValueError, "Numeric comparison"):
            qualification.compare(6, [(D("1100.0001"),)], [(D("1000.00"),)])
        qualification.compare(17, [(D("1.0149"),)], [(D("1.00"),)])
        with self.assertRaisesRegex(ValueError, "Numeric comparison"):
            qualification.compare(17, [(D("1.015"),)], [(D("1.00"),)])
        with self.assertRaises(ValueError):
            qualification.compare(17, [(D("100101"),)], [(D("100000"),)])

    def test_ordered_ties_and_reverse_order(self):
        D = Decimal
        wanted = [("A", D("1000")), ("B", D("1000")), ("C", D("800"))]
        qualification.compare(5, [wanted[1], wanted[0], wanted[2]], wanted)
        with self.assertRaisesRegex(ValueError, "ORDER BY"):
            qualification.compare(5, list(reversed(wanted)), wanted)

    def test_duplicate_and_null_multisets(self):
        qualification.compare_group([(None,), ("X",), ("X",)], [("X",), (None,), ("X",)], "t")
        with self.assertRaisesRegex(ValueError, "multiplicity"):
            qualification.compare_group([(None,), (None,), ("X",)], [("X",), (None,), ("X",)], "t")
        with self.assertRaises(ValueError):
            qualification.compare(6, [(None,)], [(Decimal("0"),)])

    def test_matching_does_not_greedily_consume_a_numeric_candidate(self):
        D = Decimal
        qualification.compare_group([(D("1050"),), (D("900"),)], [(D("1000"),), (D("1100"),)], "s")


class RecoveryTests(unittest.TestCase):
    def test_requires_explicit_confirmation_and_approved_target(self):
        schema = pilot.TARGETS["1"]
        pilot.require_recovery("1", schema, "load", True)
        for args in [("1", schema, "load", False), ("1", schema, "verify", True),
                     ("0.01", pilot.SCHEMA, "load", True), ("10", "tpch_original_sf10", "load", True),
                     ("1", pilot.SCHEMA, "load", True)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                pilot.require_recovery(*args)

    def test_default_loader_rejects_existing_objects(self):
        connection = Mock()
        with patch.object(pilot, "schema_objects", return_value=[("region",)]):
            with self.assertRaisesRegex(ValueError, "schema is not empty"):
                pilot.load(connection, Path("."), pilot.schema_tables(), {"created_tables": []}, 500)
        connection.cursor.return_value.execute.assert_not_called()
        connection.start_transaction.assert_not_called()

    def test_missing_extra_and_view_objects_are_rejected(self):
        tables = pilot.schema_tables()
        full = sorted((t.name, "BASE TABLE", "InnoDB", pilot.COLLATION) for t in tables)
        for objects in [full[:-1], full + [("z", "BASE TABLE", "InnoDB", pilot.COLLATION)],
                        full + [("m2_q15_revenue", "VIEW", None, None)]]:
            cursor = Mock()
            with patch.object(pilot, "schema_objects", return_value=objects), self.assertRaisesRegex(
                ValueError, "exactly the approved eight base tables"
            ):
                pilot.verify_recovery(cursor, tables, pilot.TARGETS["1"], {})
            cursor.execute.assert_not_called()

    def test_trigger_and_nonempty_table_are_rejected(self):
        tables = pilot.schema_tables()
        objects = sorted((t.name, "BASE TABLE", "InnoDB", pilot.COLLATION) for t in tables)
        for rows, reason in [([(1,)], "Unexpected trigger"),
                             ([(0,), (0,), (0,), (1,)], "region contains rows")]:
            cursor = Mock()
            cursor.fetchone.side_effect = rows
            cursor.fetchall.return_value = []
            with patch.object(pilot, "schema_objects", return_value=objects), self.assertRaisesRegex(
                ValueError, reason
            ):
                pilot.verify_recovery(cursor, tables, pilot.TARGETS["1"], {})

    def test_schema_mismatch_and_lock_failure(self):
        tables = pilot.schema_tables()
        cursor = Mock()
        cursor.fetchone.return_value = (0,)
        cursor.fetchall.return_value = []
        objects = sorted((t.name, "BASE TABLE", "InnoDB", pilot.COLLATION) for t in tables)
        with patch.object(pilot, "schema_objects", return_value=objects), patch.object(
            pilot, "verify_structure", side_effect=ValueError("Column metadata differs")
        ), self.assertRaisesRegex(ValueError, "Column metadata differs"):
            pilot.verify_recovery(cursor, tables, pilot.TARGETS["1"], {})
        schema = pilot.TARGETS["1"]
        connection = Mock()
        connection.cursor.return_value.fetchone.side_effect = [
            (schema, f"{pilot.ACCOUNT}@127.0.0.1", 1, "STRICT_TRANS_TABLES"), (0,),
        ]
        with patch.object(pilot, "connection_config", return_value={}), patch.object(
            pilot.mysql.connector, "connect", return_value=connection
        ), self.assertRaisesRegex(ValueError, "schema lock"):
            with pilot.pilot_session("1", schema, {}):
                self.fail("Lock failure must prevent the load")

    def test_recovery_failure_rolls_back_before_inserts(self):
        connection = Mock()
        report = {"created_tables": [], "load": {}}
        with patch.object(pilot, "verify_recovery", side_effect=ValueError("region contains rows")):
            with self.assertRaisesRegex(ValueError, "contains rows"):
                pilot.load(connection, Path("."), pilot.schema_tables(), report, 500,
                           schema=pilot.TARGETS["1"], reuse_empty_tables=True)
        connection.rollback.assert_called_once()
        connection.cursor.return_value.executemany.assert_not_called()
        self.assertEqual(report["created_tables"], [])
        self.assertEqual(report["data_transaction"], "rolled_back")

    def test_resource_failure_prevents_live_load(self):
        schema = pilot.TARGETS["1"]
        argv = ["tpch_pilot", "load", "--scale-factor", "1", "--schema", schema,
                "--reuse-empty-tables", "--admin-metadata-checked"]
        connection = Mock()
        connection.cursor.return_value.fetchone.return_value = ("C:/mysql/data",)
        disk = 40 * 1024**3
        manifest = {"tables": {"region": {"rows": 5}}}
        with TemporaryDirectory() as directory:
            path = Path(directory)
            with patch.object(pilot, "REPORTS", path), patch.object(pilot.shutil, "disk_usage",
                return_value=SimpleNamespace(free=disk)
            ), patch.object(pilot, "artifacts", return_value=(path, path, manifest, pilot.QUALIFICATION_MANIFEST)
            ), patch.object(pilot, "pilot_session", return_value=nullcontext(connection)
            ), patch.object(pilot, "recovery_resources",
                return_value={"mysql_volume_free": disk, "workspace_free": disk, "physical_memory_available": 1}
            ), patch.object(pilot, "load") as load, patch("sys.argv", argv), redirect_stdout(io.StringIO()):
                self.assertEqual(pilot.main(), 1)
            load.assert_not_called()
            report = json.loads(next((path / "sf1").glob("recovery-load-*.json")).read_text())
            self.assertIn("8 GiB", report["error"])
            self.assertEqual(report["data_transaction"], "not_started")
