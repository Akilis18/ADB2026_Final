from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from scripts import tpch_variants as variants


class VariantTests(unittest.TestCase):
    def setUp(self):
        self.tables = variants.original.schema_tables()
        self.orders, self.lines = self.tables[-2:]
        self.columns = self.lines.columns[1:]
        day = date(2000, 2, 29)
        self.header = (1, 8, "O", Decimal("1.23"), day, "1-URGENT", "Clerk#000000001", 0, '雪 " \\  ')
        self.line = (1, 2, 3, 1, Decimal("9999999999999.99"), Decimal("-0.01"),
                     Decimal("0.00"), Decimal("0.05"), "N", "O", day, day, day,
                     "DELIVER IN PERSON", "AIR", '雪 " \\  ')

    def test_approved_schema_and_target(self):
        for stage, expected in (("s0", 7), ("s1", 8)):
            ddl = variants.original.ROOT / "sql" / "variants" / stage / "schema.sql"
            self.assertEqual(len(variants.definitions(stage, ddl)), expected)
            variants.require_target("0.01", stage, variants.TARGETS[stage])
        for scale, schema in (("1", "tpch_s0_sf001"), ("10", "tpch_s0_sf001"),
                              ("0.01", "tpch_original_sf001"), ("0.01", "tpch_s1_sf001")):
            with self.assertRaises(ValueError):
                variants.require_target(scale, "s0", schema)

    def test_json_preserves_exact_typed_values_and_distinct_keys(self):
        second = (*self.line[:3], 3, *self.line[4:])
        third = (1, 2, 12, 8, *self.line[4:])
        lines = [self.line, second, third]
        encoded = variants.encode_lines(1, lines, self.columns)
        self.assertEqual(variants.encode_lines(1, lines, self.columns), encoded)
        self.assertEqual(variants.decode_lines(1, encoded, self.columns), lines)
        self.assertEqual(variants.encode_lines(9, [], self.columns), "[]")
        self.assertEqual(variants.decode_lines(9, "[]", self.columns), [])
        for invalid in (None, "null", "[null]", encoded.replace('"9999999999999.99"', "null")):
            with self.assertRaises(ValueError):
                variants.decode_lines(1, invalid, self.columns)
        with self.assertRaises(ValueError):
            variants.encode_lines(1, [self.line, self.line], self.columns)

    def test_order_groups_preserve_empty_orders_and_shared_customers(self):
        second, empty = (2, *self.header[1:]), (3, *self.header[1:])
        second_line = (2, *self.line[1:])
        groups = variants.order_groups([self.header, second, empty], [self.line, second_line])
        self.assertEqual(list(groups), [(self.header, (self.line,)), (second, (second_line,)), (empty, ())])
        with self.assertRaises(ValueError):
            list(variants.order_groups([self.header], [self.line, second_line]))
        customer_rows = [(8,), (9,)]
        data = {**{t.name: [] for t in self.tables}, "customer": customer_rows,
                "orders": [self.header, second, empty], "lineitem": [self.line, second_line]}
        metrics = dict(packet_budget=8192, encoding_seconds=0, max_collection=0,
                       serialized_json_bytes=0, max_serialized_document_bytes=0, empty_collections=0)
        with patch.object(variants, "source_rows", side_effect=lambda _, table: iter(data[table.name])):
            transform = lambda name: list(variants.transform(name, Path("."), self.tables, metrics))
            self.assertEqual(transform("customer"), customer_rows)
            self.assertEqual(transform("nested_orders")[-1], (*empty, "[]"))
            self.assertEqual(transform("residual_orders"), [empty])
            self.assertEqual(transform("wide_lineitem"), [(*row, *self.header[1:])
                                                          for row in [self.line, second_line]])

    def test_s1_reverse_and_rejected_invariants(self):
        wide = (*self.line, *self.header[1:])
        second = (*wide[:3], 3, *wide[4:])
        empty = (2, *self.header[1:])
        reverse = lambda w, r: list(variants.reconstructed_headers(w, r, self.orders))
        self.assertEqual(reverse([wide, second], [empty]), [self.header, empty])
        for rows, residual in (([wide, wide], []), ([wide], [self.header]),
                               ([wide, (*second[:-1], "different")], [])):
            with self.assertRaises(ValueError):
                reverse(rows, residual)

    def test_source_evidence_is_pinned(self):
        with patch.object(variants.original, "artifacts", return_value=(None, None, None, "bad")):
            with self.assertRaises(ValueError):
                variants.accepted_source()

    def test_populated_target_is_rejected_before_ddl(self):
        connection = MagicMock()
        with patch.object(variants.original, "schema_objects", return_value=[("existing",)]):
            with self.assertRaises(ValueError):
                variants.load(connection, "s0", variants.TARGETS["s0"], None, [], [], {}, {})
        connection.cursor.return_value.execute.assert_not_called()

    def test_failed_verification_rolls_back(self):
        connection = MagicMock()
        connection.cursor.return_value.fetchone.side_effect = [(0,), (0,), (0,), (1024,)]
        report = {}
        with patch.object(variants.original, "schema_objects", return_value=[]), \
             patch.object(variants, "inspect_variant"), \
             patch.object(variants, "verify_variant", side_effect=ValueError("mismatch")):
            with self.assertRaises(ValueError):
                variants.load(connection, "s0", variants.TARGETS["s0"], None, [], [], {}, report)
        connection.rollback.assert_called_once()
        connection.commit.assert_called_once()
        self.assertEqual(report["transaction"], "rolled_back")

    def test_advisory_lock_failure_stops_session(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value
        schema = variants.TARGETS["s0"]
        cursor.fetchone.side_effect = [
            (schema, f"{variants.original.ACCOUNT}@127.0.0.1", 1, "STRICT_TRANS_TABLES", 1), (0,),
        ]
        cursor.fetchall.return_value = [
            (f"GRANT SELECT, INSERT, CREATE, REFERENCES ON `{schema}`.* TO `{variants.original.ACCOUNT}`@`127.0.0.1`",),
        ]
        with patch.object(variants.mysql.connector, "connect", return_value=connection):
            with self.assertRaisesRegex(ValueError, "advisory lock"):
                with variants.variant_session("s0", schema):
                    self.fail("Lock failure opened a target session")
        connection.close.assert_called_once()

    def test_recovery_target_is_exact(self):
        target = ("0.01", "s0", variants.TARGETS["s0"], "load")
        variants.require_partial_s0(*target)
        for position, invalid in enumerate(("1", "s1", "tpch_s1_sf001", "verify")):
            args = list(target)
            args[position] = invalid
            with self.subTest(args=args), self.assertRaises(ValueError):
                variants.require_partial_s0(*args)

    def test_recovery_disk_and_memory_floors(self):
        resources = dict(mysql_volume_free=1600, workspace_free=1600, physical_memory_available=512 * 1024**2)
        variants.require_resources(resources, 100)
        for key in resources:
            with self.subTest(key=key), self.assertRaises(ValueError):
                variants.require_resources({**resources, key: resources[key] - 1}, 100)

    def test_reserved_identifier_quoted_in_ddl_and_queries(self):
        ddl = variants.original.ROOT / "sql" / "variants" / "s0" / "schema.sql"
        nested = variants.definitions("s0", ddl)[-1]
        self.assertIn("`lines` JSON NOT NULL", nested.ddl)
        self.assertIn("JSON_TYPE(`lines`)", nested.ddl)
        conn = MagicMock()
        conn.cursor.return_value.warnings = None
        list(variants.original_rows(conn, "s0", self.lines))
        self.assertIn("JSON_TABLE(o.`lines`", conn.cursor.return_value.execute.call_args.args[0])

    def test_recovery_rejects_nonempty_tables_and_unexpected_objects(self):
        cur = MagicMock()
        cur.fetchone.return_value = (1,)
        with self.assertRaisesRegex(ValueError, "contains rows"):
            variants.inspect_empty_tables(cur, self.tables[:1])
        with self.assertRaisesRegex(ValueError, "trigger"):
            variants.inspect_empty_object_categories(cur)

    def test_recovery_rejects_wrong_index_definition(self):
        with self.assertRaisesRegex(ValueError, "index definition"):
            variants.inspect_keys(MagicMock(), self.tables[:1], {"region": [("PRIMARY", 0, 1, "wrong")]})

    def test_recovery_ddl_failure_stops_before_transaction(self):
        ddl = variants.original.ROOT / "sql" / "variants" / "s0" / "schema.sql"
        tables = variants.definitions("s0", ddl)
        connection = MagicMock()
        cur = connection.cursor.return_value
        cur.warnings = None
        cur.fetchone.side_effect = [(0,)] * 9 + [(1024,)]
        cur.fetchall.return_value = []
        def execute(sql):
            if sql.startswith("CREATE"):
                self.assertEqual(sql, tables[-1].ddl)
                raise variants.mysql.connector.ProgrammingError("DDL failure")

        cur.execute.side_effect = execute
        with patch.object(variants.original, "schema_objects", return_value=[]), \
             patch.object(variants.original, "verify_structure"), patch.object(variants, "inspect_keys"):
            with self.assertRaisesRegex(variants.mysql.connector.ProgrammingError, "DDL failure"):
                variants.load(connection, "s0", variants.TARGETS["s0"], None, tables, self.tables,
                              {}, {"created_tables": []}, recover=True)
        connection.start_transaction.assert_not_called()

    def test_recovery_inventory_or_metadata_failure_stops_before_ddl(self):
        for mismatch in ("missing common table", "extra table including nested_orders",
                         "unexpected column", "unexpected constraint"):
            connection = MagicMock()
            with self.subTest(mismatch=mismatch), \
                 patch.object(variants.original, "schema_objects", return_value=[]), \
                 patch.object(variants.original, "verify_structure", side_effect=ValueError(mismatch)):
                with self.assertRaisesRegex(ValueError, mismatch):
                    variants.load(connection, "s0", variants.TARGETS["s0"], None, [], self.tables,
                                  {}, {}, recover=True)
            connection.cursor.return_value.execute.assert_not_called()

    def test_advisory_lock_released_when_operation_fails(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value
        schema = variants.TARGETS["s0"]
        cursor.fetchone.side_effect = [
            (schema, f"{variants.original.ACCOUNT}@127.0.0.1", 1, "STRICT_TRANS_TABLES", 1), (1,), (1,),
        ]
        cursor.fetchall.return_value = [
            (f"GRANT SELECT, INSERT, CREATE, REFERENCES ON `{schema}`.* TO `{variants.original.ACCOUNT}`@`127.0.0.1`",),
        ]
        lock = {}
        with patch.object(variants.mysql.connector, "connect", return_value=connection):
            with self.assertRaisesRegex(ValueError, "failure"):
                with variants.variant_session("s0", schema, lock):
                    raise ValueError("failure")
        cursor.execute.assert_called_with("SELECT RELEASE_LOCK(%s)", (f"{schema}:m3",))
        self.assertEqual(lock, {"acquired": True, "released": True})

    def test_insert_failure_rolls_back_data(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value
        cursor.warnings = None
        cursor.fetchone.side_effect = [(0,), (0,), (0,), (1024,)]
        cursor.executemany.side_effect = variants.mysql.connector.DataError("bad data")
        report = {"created_tables": [], "load": {}}
        with patch.object(variants.original, "schema_objects", return_value=[]), \
             patch.object(variants, "inspect_variant"), \
             patch.object(variants, "transform", return_value=iter([(1,)])):
            with self.assertRaises(variants.mysql.connector.DataError):
                variants.load(connection, "s0", variants.TARGETS["s0"], None, self.tables[:1],
                              self.tables, {}, report)
        self.assertEqual(report["transaction"], "rolled_back")
        connection.rollback.assert_called_once()

    def test_report_collision_preserves_failure_evidence(self):
        with TemporaryDirectory() as directory:
            report = Path(directory) / "s0-load-original.json"
            report.write_bytes(b"original evidence")
            args = ["variants", "load", "--stage", "s0", "--scale-factor", "0.01",
                    "--schema", variants.TARGETS["s1"]]
            with patch.object(variants, "REPORTS", Path(directory)), patch("sys.argv", args), \
                 patch.object(variants, "datetime") as clock:
                clock.now.return_value.strftime.return_value = "original"
                with self.assertRaises(FileExistsError):
                    variants.main()
            self.assertEqual(report.read_bytes(), b"original evidence")

    def test_wrong_account_rejected_before_lock(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value
        schema = variants.TARGETS["s0"]
        cursor.fetchone.return_value = (schema, "other@127.0.0.1", 1, "STRICT_TRANS_TABLES", 0)
        with patch.object(variants.mysql.connector, "connect", return_value=connection):
            with self.assertRaisesRegex(ValueError, "authenticated account"):
                with variants.variant_session("s0", schema):
                    self.fail("Unexpected account opened a session")
        self.assertEqual(cursor.execute.call_count, 1)
