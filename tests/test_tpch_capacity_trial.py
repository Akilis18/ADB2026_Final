from contextlib import closing
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from scripts import tpch_capacity_trial as trial


class TrialTests(unittest.TestCase):
    def test_scope_and_authorization(self):
        trial.require_trial("1", "s0", "tpch_s0_sf1", "plan", False, False)
        trial.require_trial("1", "s1", "tpch_s1_sf1", "load", True, True)
        for args in (
            ("10", "s0", "tpch_s0_sf1", "load", True, True),
            ("1", "s1", "tpch_s0_sf1", "verify", True, True),
            ("1", "s0", "tpch_original_sf1", "load", True, True),
            ("1", "s0", "tpch_s0_sf001", "load", True, True),
            ("1", "s0", "tpch_s0_sf1", "load", False, True),
            ("1", "s0", "tpch_s0_sf1", "load", True, False),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                trial.require_trial(*args)

    def test_batches_limited_by_bytes_and_count(self):
        rows = [(i, '漢"\\' * 100) for i in range(5)]
        metrics = {"max_batch_rows": 0, "max_estimated_statement_bytes": 0}
        batches = list(trial.packet_batches(rows, 5000, 2, metrics=metrics))
        self.assertEqual([r for b in batches for r in b], rows)
        self.assertTrue(all(1024 + sum(map(trial.row_budget, b)) <= 2500 for b in batches))
        self.assertEqual(metrics["max_batch_rows"], max(map(len, batches)))
        self.assertEqual(metrics["max_estimated_statement_bytes"],
                         max(1024 + sum(map(trial.row_budget, b)) for b in batches))
        self.assertEqual([len(b) for b in trial.packet_batches([(i,) for i in range(5)], 9000, 2)], [2, 2, 1])
        with self.assertRaises(ValueError):
            list(trial.packet_batches([("x" * 2000,)], 2400))

    def test_group_boundary_and_empty_order(self):
        v = trial.variants
        tables = trial.original.schema_tables()
        orders, lines = tables[-2:]
        date_value = date(2000, 2, 29)
        header = (1, 1, "O", Decimal("42.00"), date_value, "1-URGENT", "Clerk", 0, "text ")
        second = (2, *header[1:])
        line = (1, 1, 1, 1, Decimal("1.00"), Decimal("9999999999999.99"), Decimal("0.05"),
                Decimal("0.00"), "N", "O", date_value, date_value, date_value, "NONE", "AIR", '雪"')
        another = (1, 1, 1, 2, *line[4:])
        fixtures = {"orders": [header, second], "lineitem": [line, another]}
        metrics = {"packet_budget": 8192, "member_cap": 7, "encoding_seconds": 0,
                   "serialized_json_bytes": 0, "max_serialized_document_bytes": 0,
                   "max_collection": 0, "empty_collections": 0}
        with patch.object(v, "source_rows", side_effect=lambda _, table: iter(fixtures[table.name])):
            def rows(name):
                return v.transform(name, Path("."), tables, metrics)

            nested = list(rows("nested_orders"))
            self.assertEqual(v.decode_lines(1, nested[0][-1], lines.columns[1:]), [line, another])
            self.assertEqual(nested[1][-1], "[]")
            wide = [row for batch in trial.packet_batches(rows("wide_lineitem"), 8192, 1) for row in batch]
            self.assertEqual(wide, [(*line, *header[1:]), (*another, *header[1:])])
            self.assertEqual(list(rows("residual_orders")), [second])
        with self.assertRaises(ValueError):
            list(v.order_groups([header], [line, another], member_cap=1))
        with self.assertRaises(ValueError):
            list(v.order_groups([header], [another, line], member_cap=7))
        with self.assertRaises(ValueError):
            list(v.reconstructed_headers([wide[0], (*wide[1][:-1], "different")], (), orders))

    def test_disk_index_hash_order_and_disjointness(self):
        table = trial.original.schema_tables()[0]
        records = [(1, "a", "x"), (2, "b", "z")]
        payload = [trial.original.row_bytes(row, table.columns) for row in records]
        key = trial.common_key(table)
        with TemporaryDirectory() as d, closing(sqlite3.connect(Path(d) / "index.sqlite")) as index:
            index.execute("CREATE TABLE expected(k1,k2,row,seen DEFAULT 0,PRIMARY KEY(k1,k2)) WITHOUT ROWID")
            index.executemany("INSERT INTO expected(k1,k2,row) VALUES(?,?,?)",
                              ((*key(row), trial.original.row_bytes(row, table.columns)) for row in reversed(records)))
            index.commit()
            digest = sha256(b"".join(payload)).hexdigest()
            expected = {"rows": 2, "ordered_canonical_sha256": digest}
            self.assertEqual(trial.compare_ordered(index, iter(records), table, lambda: None), expected)
            with self.assertRaises(ValueError):
                trial.compare_ordered(index, iter(records[::-1]), table, lambda: None)
            with self.assertRaises(ValueError):
                trial.compare_headers(index, iter([records[0], records[0], records[1]]), table, lambda: None)
            self.assertEqual(trial.compare_headers(index, iter(records[::-1]), table, lambda: None), expected)

    def test_resource_floors(self):
        trial.floors({"mysql": 30 * trial.GIB}, 4 * trial.GIB, 0, initial=True)
        for disk, memory, scratch in [(14, 4, 0), (30, 1, 0), (30, 4, 9)]:
            with self.assertRaises(ValueError):
                trial.floors({"mysql": disk * trial.GIB}, memory * trial.GIB, scratch * trial.GIB, initial=False)

    def test_transaction_interrupt_rolls_back_and_commit_uncertainty_is_retained(self):
        for interrupt in (True, False):
            conn = MagicMock()
            conn.unread_result = False
            cur = conn.cursor.return_value
            cur.fetchone.return_value = (67108864,)
            report = {"created_tables": [], "load": {}, "content": {}}
            if not interrupt:
                conn.commit.side_effect = [None, trial.original.mysql.connector.OperationalError("lost connection")]
            with TemporaryDirectory() as d, patch.object(trial.original, "schema_objects", return_value=[]), \
                 patch.object(trial.variants, "inspect_empty_object_categories"), \
                 patch.object(trial.variants, "inspect_variant"), \
                 patch.object(trial, "verify", side_effect=KeyboardInterrupt if interrupt else None):
                with self.assertRaises((KeyboardInterrupt, trial.original.mysql.connector.OperationalError)):
                    trial.load(conn, "s0", trial.TARGETS["s0"], None, [], [], {}, {}, Path(d),
                               lambda **_: None, report)
                self.assertEqual((Path(d) / "commit-intent.json").exists(), not interrupt)
            self.assertEqual(report["transaction"], "rolled_back" if interrupt else "commit_requested")
            self.assertEqual(conn.rollback.call_count, int(interrupt))
