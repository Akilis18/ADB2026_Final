import unittest
from unittest.mock import MagicMock

from scripts import tpch_storage_complexity as measurements


class StorageComplexityTests(unittest.TestCase):
    def test_storage_baselines_exclude_internal_free(self):
        def fixture(per_stage):
            return {
                "content": {"sample": {"rows": 10}},
                "storage": {stage: {"allocation": [
                    dict(data_bytes=value-10, secondary_bytes=10, combined_bytes=value, internal_free_bytes=200)]}
                    for stage,value in zip(("s0","s1","s2"),per_stage,strict=True)}
            }

        scales = {"0.01": fixture((100,150,125)), "1": fixture((200,300,150))}
        measurements.storage_metrics(scales)
        pilot = scales["0.01"]
        self.assertEqual(pilot["ranking"], ["s0","s2","s1"])
        self.assertAlmostEqual(pilot["relative_storage"]["s1_to_s2_pct"],-100/6)
        self.assertEqual(pilot["relative_storage"]["s0_to_s1_pct"],50)
        self.assertEqual(pilot["storage"]["s0"]["allocation_per_reconstructed_record_bytes"],10)
        self.assertEqual(scales["1"]["storage"]["s2"]["growth_vs_sf001"],1.2)

    def test_native_json_validates_population_and_quotes_identifier(self):
        cur = MagicMock(warnings=[])
        cur.fetchone.return_value = (2, 4, 120, 50, 70, 1, 3)
        outcome = measurements.json_representation(cur,2,4,100)
        self.assertEqual((outcome["difference_bytes"],outcome["overhead_pct"],outcome["native_mean_document_bytes"]),
                         (20,20,60))
        self.assertIn("JSON_LENGTH(`lines`)",cur.execute.call_args.args[0])
        with self.assertRaisesRegex(ValueError,"population"):
            measurements.json_representation(cur,2,5,100)

    def test_standalone_defaults_do_not_bind_retry_paths(self):
        for query in ("17","20"):
            plan = measurements.retained_plan_path("1","s0",query)
            self.assertIn("20261206T102115219257Z",plan.as_posix())
            self.assertEqual(plan.name,"explain.json")
        with self.assertRaisesRegex(ValueError,"new nonexecuting"):
            measurements.retained_plan_path("0.01","s0","15")

    def test_physical_estimates_are_optional_and_costs_are_separate(self):
        plan = {"query_block":{"cost_info":{"query_cost":"20.00"},"nested_loop":[
            {"table":{"table_name":"a","access_type":"ALL","rows_examined_per_scan":12}},
            {"table":{"table_name":"b","key":"PRIMARY","cost_info":{"read_cost":"1.00"}}}]}}
        summary = measurements.physical_summary(plan)
        self.assertEqual(summary["features"]["nested_loop_edges"],1)
        self.assertEqual(summary["accesses"][0]["rows_examined_per_scan"],12)
        self.assertNotIn("rows_examined_per_scan",summary["accesses"][1])
        self.assertEqual(len(summary["costs"]),2)
        self.assertEqual(summary["costs"][0]["query_cost"],"20.00")

    def test_plot_ready_groups_cover_all_requested_metrics(self):
        metric = dict(data_bytes=10, secondary_bytes=2)
        logical = dict(excess_headers=1, redundant_nonkey_values=8, redundant_payload_bytes=16)
        one = dict(storage={"s0":metric}, redundancy={"s0":logical},
                   relative_storage={"s0_to_s2_pct":2}, native_json={"documents":1},
                   complexity={"1":{"s0":{"relational_joins":0}}})
        plots = measurements.plot_ready({"scales":{"1":one},"cross_scale_plans":[{"query":1}]})
        self.assertEqual(len(plots),7)
        self.assertEqual(plots["redundant_payload"][0]["redundant_payload_bytes"],16)
        self.assertEqual(plots["structural_complexity"][0]["query"],1)


if __name__ == "__main__":
    unittest.main()
