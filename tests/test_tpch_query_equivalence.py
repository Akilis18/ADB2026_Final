from datetime import date
from decimal import Decimal
from contextlib import redirect_stderr
from io import StringIO
import unittest
from unittest.mock import MagicMock, patch

from scripts import tpch_query_equivalence as m4


class QueryEquivalenceTests(unittest.TestCase):
    def test_common_sql_preserved(self):
        query = m4.m2.Query("SELECT p_partkey FROM part")
        for stage in m4.TARGETS:
            self.assertEqual(m4.adapt(query, 2, stage), query)

    def test_line_projection_keeps_positions_and_exact_types(self):
        sql = m4.typed_lines("l_extendedprice, l_shipdate, l_shipmode")
        self.assertIn("ord.`lines`", sql)
        self.assertIn("l_extendedprice DECIMAL(15,2) PATH '$[4]'", sql)
        self.assertIn("l_shipdate DATE PATH '$[9]'", sql)
        self.assertIn("l_shipmode VARCHAR(10)", sql)
        self.assertNotIn("l_suppkey", sql)

    def test_header_only_rewrites_include_real_empty_orders(self):
        original = "SELECT COUNT(o_orderkey) FROM customer LEFT OUTER JOIN orders ON o_custkey=c_custkey"
        s0 = m4.s0_query(original, 13)
        s1 = m4.s1_query(original, 13)
        self.assertIn("LEFT OUTER JOIN nested_orders", s0)
        self.assertNotIn("JSON_TABLE", s0)
        self.assertIn("SELECT DISTINCT l_orderkey AS o_orderkey, o_custkey", s1)
        self.assertIn("UNION ALL SELECT o_orderkey, o_custkey FROM residual_orders", s1)
        self.assertIn("LEFT OUTER JOIN m4_headers", s1)

    def test_q4_correlates_only_the_current_array(self):
        sql = ("SELECT o_orderpriority FROM orders WHERE EXISTS (SELECT * FROM lineitem "
               "WHERE l_orderkey=o_orderkey AND l_commitdate<l_receiptdate)")
        rewritten = m4.s0_query(sql, 4)
        self.assertIn("(SELECT COUNT(*)", rewritten)
        self.assertIn(") > 0", rewritten)
        self.assertIn("JSON_TABLE(ord.`lines`", rewritten)
        self.assertNotIn("l_orderkey=", rewritten)

    def test_q15_preserves_view_and_consumer(self):
        query = m4.m2.Query("SELECT supplier_no FROM m2_q15_revenue",
                            "CREATE SQL SECURITY INVOKER VIEW m2_q15_revenue AS "
                            "SELECT l_suppkey FROM lineitem")
        for stage in ("s0", "s1"):
            result = m4.adapt(query, 15, stage)
            self.assertEqual(result.select, query.select)
            self.assertIn("SQL SECURITY INVOKER VIEW m2_q15_revenue", result.create_view)
        self.assertIn("JSON_TABLE", m4.adapt(query, 15, "s0").create_view)

    def test_exact_decimal_null_and_duplicate_contract(self):
        a = (Decimal("123456789012.01"), None, "X", date(1995, 2, 1))
        b = (Decimal("123456789012.0100"), None, "X", date(1995, 2, 1))
        self.assertTrue(m4.equivalent(6, [a, b], [b, a]))
        for different in ((Decimal("123456789012.02"), *b[1:]), (*b[:2], "x", b[3]),
                          (b[0], "", *b[2:]), (*b[:3], date(1995, 2, 2))):
            self.assertFalse(m4.equivalent(6, [a], [different]))
        self.assertFalse(m4.equivalent(6, [a, a, b], [a, a]))
        self.assertTrue(m4.equivalent(6, [], []))
        self.assertFalse(m4.equivalent(6, [a], []))

    def test_order_groups_allow_only_within_tie_permutation(self):
        ref = [("N1", Decimal(10)), ("N2", Decimal(10)), ("N3", Decimal(3))]
        self.assertTrue(m4.equivalent(5, ref, [ref[1], ref[0], ref[2]]))
        self.assertFalse(m4.equivalent(5, ref, [ref[2], ref[0], ref[1]]))
        self.assertFalse(m4.equivalent(5, ref, [ref[0], ref[0], ref[2]]))

    def test_limit_requires_exact_complete_candidates_and_boundary_membership(self):
        day = date(1995, 1, 1)
        rows = [(1, Decimal(10), day, 0), (2, Decimal(5), day, 0), (3, Decimal(5), day, 0)]
        with patch.dict(m4.m2.ROW_LIMITS, {3: 2}):
            self.assertTrue(m4.valid_limit(3, rows, [rows[0], rows[2]]))
            self.assertFalse(m4.valid_limit(3, rows, [rows[1], rows[2]]))
            self.assertFalse(m4.valid_limit(3, rows, [rows[0], (4, *rows[2][1:])]))
            status, _ = m4.compare(3, (["a"], rows[:2], rows), (["a"], [rows[0], rows[2]], rows))
            self.assertEqual(status, "PASS")

    def test_wrong_scale_is_rejected_before_artifacts(self):
        with patch("sys.argv", ["m4", "--scale-factor", "1"]), redirect_stderr(StringIO()), \
             self.assertRaises(SystemExit) as caught:
            m4.main()
        self.assertEqual(caught.exception.code, 2)

    def test_q15_removes_own_view_after_query_failure(self):
        cur = MagicMock()
        cur.fetchone.side_effect = [(0,), (0,)]
        query = m4.m2.Query("SELECT * FROM m2_q15_revenue", "CREATE VIEW m2_q15_revenue AS SELECT 1")
        detail = {"warnings": []}
        with patch.object(m4.original, "warning_codes", return_value=[]):
            with self.assertRaisesRegex(ValueError, "select failed"):
                with m4.revenue_view(cur, query, detail):
                    raise ValueError("select failed")
        self.assertTrue(detail["view_created"])
        self.assertTrue(detail["view_removed"])
        self.assertIn(("DROP VIEW m2_q15_revenue",), [call.args for call in cur.execute.call_args_list])

    def test_q15_collision_prevents_creation_or_drop(self):
        cur = MagicMock()
        cur.fetchone.return_value = (1,)
        query = m4.m2.Query("SELECT 1", "CREATE VIEW m2_q15_revenue AS SELECT 1")
        with self.assertRaisesRegex(ValueError, "already exists"):
            with m4.revenue_view(cur, query, {"warnings": []}):
                self.fail("Q15 used a preexisting view.")
        cur.execute.assert_called_once()

    def test_approved_queries_and_qgen_threshold_if_local_artifacts_available(self):
        manifest = m4.original.ROOT / "build" / "tpch" / "queries" / "sf0.01" / "artifact-manifest.json"
        if not manifest.is_file():
            self.skipTest("Local accepted pilot input unavailable")
        _, digest, queries = m4.workload()
        self.assertEqual(digest, m4.variants.MANIFEST_SHA256)
        self.assertEqual(list(queries), list(range(1, 23)))
        for query, (stages, provenance) in queries.items():
            self.assertEqual(set(stages), set(m4.TARGETS))
            self.assertEqual(provenance["qgen_seed"], 1729)
            self.assertTrue(provenance["parameter_log_sha256"])
            for statement in stages.values():
                if query in m4.m2.ROW_LIMITS:
                    self.assertTrue(statement.select.endswith(f"LIMIT {m4.m2.ROW_LIMITS[query]}"))
        for statement in queries[11][0].values():
            self.assertIn("0.0100000000", statement.select)

    def test_sf1_authorization_and_exact_targets(self):
        self.assertEqual(m4.targets_for("1"), {
            "s0": "tpch_s0_sf1", "s1": "tpch_s1_sf1", "s2": "tpch_original_sf1",
        })
        m4.require_workload("1", False, False)
        m4.require_workload("1", True, True)
        with self.assertRaisesRegex(ValueError, "explicit authorization"):
            m4.require_workload("1", True, False)
        with self.assertRaises(ValueError):
            m4.require_workload("10", False, True)

    def test_sf1_default_parameters_and_accepted_answers(self):
        artifact = m4.original.ROOT / "build" / "tpch" / "queries" / "sf1" / "artifact-manifest.json"
        if not artifact.is_file():
            self.skipTest("Accepted local SF 1 source unavailable")
        _, fingerprint, queries = m4.workload("1")
        references = m4.accepted_qualification(queries)
        self.assertEqual(fingerprint, m4.capacity.MANIFEST)
        self.assertEqual(len(references), 22)
        self.assertIsNone(queries[1][1]["qgen_seed"])
        self.assertEqual(queries[1][1]["parameters"], ["90"])
        for q in queries[11][0].values():
            self.assertIn("0.0001000000", q.select)

    def test_supplied_answer_tolerance_and_exact_contract_remain_distinct(self):
        a = [(Decimal("100.005"),)]
        b = [(Decimal("100.00"),)]
        deviations = {}
        m4.qualification.compare(6, a, b, observations=deviations)
        self.assertEqual(deviations, {0: Decimal("0.005")})
        self.assertFalse(m4.equivalent(6, a, b))

    def test_json_cross_join_counted_separately(self):
        query = m4.m2.Query(
            "SELECT a FROM nested_orders CROSS JOIN JSON_TABLE(`lines`, '$[*]' "
            "COLUMNS (a INT PATH '$[0]')) jt JOIN customer ON a=c_custkey WHERE a>0"
        )
        counts = m4.complexity(query, 6)
        self.assertEqual(counts["base_references"], ["nested_orders", "customer"])
        self.assertEqual(counts["relational_joins"], 1)
        self.assertEqual(counts["json_expansions"], 1)
        self.assertEqual(counts["json_typed_paths"], 1)
        self.assertEqual(counts["selections"], 1)

    def test_physical_plan_keeps_estimates_and_expansion_evidence(self):
        plan = {"query_block": {"grouping_operation": {"using_filesort": True,
                "nested_loop": [{"table": {"table_name": "ord", "access_type": "ALL",
                                           "rows_examined_per_scan": 12}},
                                {"table": {"table_name": "jt", "table_function": "json_table"}}]}}}
        summary = m4.describe_plan(plan)
        self.assertEqual(summary["features"]["nested_loop_edges"], 1)
        self.assertEqual(summary["features"]["table_function"], 1)
        self.assertEqual(summary["features"]["using_filesort"], 1)
        self.assertEqual(summary["accesses"][0]["rows_examined_per_scan"], 12)
