"""Offline regression checks for M2 schema, loading, and query adaptation."""

from datetime import date
from decimal import Decimal
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import mysql.connector

from scripts import run_tpch_pilot_queries as queries
from scripts import tpch_pilot as pilot


class PilotDataTests(unittest.TestCase):
    def test_schema_uses_original_columns_and_composite_keys(self):
        tables = pilot.schema_tables()
        self.assertEqual(tuple(t.name for t in tables), pilot.TABLE_ORDER)
        self.assertEqual(sum(len(t.columns) for t in tables), 61)
        lineitem = tables[-1]
        self.assertEqual(lineitem.primary, ("l_orderkey", "l_linenumber"))
        self.assertIn(("fk_lineitem_partsupp", ("l_partkey", "l_suppkey"), "partsupp",
                       ("ps_partkey", "ps_suppkey")), lineitem.foreign)
        self.assertIn(("l_quantity", "DECIMAL(15,2)", "NOT NULL"), lineitem.columns)

    def test_exact_record_and_fixed_width_canonicalization(self):
        supplier = pilot.schema_tables()[3]
        row = pilot.record("1|Supplier |Address |0|00-000-000-0000|-12.50|Comment |\n", supplier)
        self.assertEqual(row[5], Decimal("-12.50"))
        self.assertEqual(json.loads(pilot.row_bytes(row, supplier.columns)),
                         [1, "Supplier", "Address ", 0, "00-000-000-0000", "-12.50", "Comment "])
        lineitem = pilot.schema_tables()[-1]
        row = pilot.record("1|2|3|4|5|6.12|0.04|0.05|N|O|1996-02-29|1996-03-01|"
                           "1996-03-02|SHIP|TRUCK|text|\n", lineitem)
        self.assertEqual(row[4], Decimal("5"))
        self.assertEqual(row[10], date(1996, 2, 29))
        self.assertEqual(json.loads(pilot.row_bytes(row, lineitem.columns))[4], "5.00")
        with self.assertRaises(ValueError):
            pilot.record("1|Supplier|Address|0|phone|-12.50|Comment\n", supplier)

    def test_manifest_rejects_modified_input(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = {"scale_factor": pilot.SCALE, "qgen_seed": pilot.SEED,
                        "repeat_matches": True, "tables": {}}
            for table, count in pilot.COUNTS.items():
                file = root / f"{table}.tbl"
                file.write_bytes(b"original")
                manifest["tables"][table] = {**pilot.describe_file(file), "rows": count}
            (root / "artifact-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with patch.object(pilot, "output_paths", return_value=(root, root)):
                pilot.artifacts()
                (root / "region.tbl").write_bytes(b"modified")
                with self.assertRaisesRegex(ValueError, "hash mismatch"):
                    pilot.artifacts()

    def test_pilot_target_is_restricted(self):
        pilot.require_target("0.01", "tpch_original_sf001")
        for scale, schema in [("1", pilot.SCHEMA), (pilot.SCALE, "tpch_m0")]:
            with self.subTest(scale=scale, schema=schema), self.assertRaises(ValueError):
                pilot.require_target(scale, schema)

    def test_insert_failure_rolls_back_and_reports_created_ddl(self):
        connection = Mock()
        cursor = connection.cursor.return_value
        cursor.fetchall.return_value = []
        cursor.warnings = None
        cursor.executemany.side_effect = mysql.connector.Error(errno=1452)
        table = pilot.schema_tables()[0]
        report = {"created_tables": [], "load": {}}
        with patch.object(pilot, "verify_structure", return_value={}), patch.object(
            pilot, "source_rows", return_value=iter([(0, "AFRICA", "comment")])
        ), self.assertRaises(mysql.connector.Error):
            pilot.load(connection, Path("."), [table], report, 1)
        connection.rollback.assert_called_once()
        self.assertEqual(report["data_transaction"], "rolled_back")
        self.assertEqual(report["created_tables"], ["region"])


class PilotQueryTests(unittest.TestCase):
    def test_limits_and_q1_parameter_are_preserved(self):
        query = queries.adapt("select a from t order by a;\nset rowcount 10\r\ngo\r\n", 3)
        self.assertTrue(query.select.endswith("order by a\nLIMIT 10"))
        with self.assertRaises(ValueError):
            queries.adapt("select a from t;\nset rowcount 10\ngo\n", 3)
        query = queries.adapt("select date '1998-12-01' - interval '86' day (3);\n"
                              "set rowcount -1\ngo\n", 1)
        self.assertEqual(query.select, "select date '1998-12-01' - interval '86' day")

    def test_q13_preserves_join_and_filters(self):
        raw = ("select c_count from (select c_custkey, count(o_orderkey) from customer left outer join "
               "orders on c_custkey=o_custkey and o_comment not like '%express%requests%' "
               "group by c_custkey) as c_orders (c_custkey, c_count);\nset rowcount -1\ngo\n")
        sql = queries.adapt(raw, 13).select
        self.assertIn("count(o_orderkey) as c_count", sql)
        self.assertIn("left outer join", sql)
        self.assertIn("'%express%requests%'", sql)

    def test_q15_cleans_up_owned_view_after_select_failure(self):
        raw = ("create view revenue0 (supplier_no, total_revenue) as select 1, 2;"
               "select * from revenue0; drop view revenue0;\nset rowcount -1\ngo\n")
        query = queries.adapt(raw, 15)
        self.assertIn("SQL SECURITY INVOKER", query.create_view)
        cursor = Mock()
        cursor.fetchone.return_value = (0,)
        cursor.warnings = None
        cursor.execute.side_effect = [None, None, mysql.connector.Error(errno=1064), None]
        with self.assertRaises(mysql.connector.Error):
            queries.lifecycle(cursor, query, [])
        self.assertEqual(cursor.execute.call_args.args, ("DROP VIEW m2_q15_revenue",))
        cursor.reset_mock(side_effect=True)
        cursor.fetchone.return_value = (1,)
        with self.assertRaisesRegex(ValueError, "already exists"):
            queries.lifecycle(cursor, query, [])
        cursor.execute.assert_called_once()

    def test_result_comparison_preserves_exact_decimal_and_null(self):
        digest = queries.inspect_result(6, ["revenue"], [(Decimal("0.1000"),)], [(Decimal("0.1"),)])
        self.assertEqual(len(digest), 64)
        with self.assertRaisesRegex(ValueError, "independent source"):
            queries.inspect_result(6, ["revenue"], [(Decimal("0.1001"),)], [(Decimal("0.1"),)])
        self.assertNotEqual(digest, queries.inspect_result(6, ["revenue"], [(None,)], [(None,)]))
