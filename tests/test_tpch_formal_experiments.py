import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import tpch_formal_experiments as formal


class TwoScaleTests(unittest.TestCase):
    def test_exact_mappings_and_rejection(self):
        for scale, suffix in (("0.01", "sf001"), ("1", "sf1")):
            for stage, prefix in (("s0", "s0"), ("s1", "s1"), ("s2", "original")):
                formal.target(scale, stage, f"tpch_{prefix}_{suffix}")
        for bad in ("tpch_s0_sf1", "tpch_s1_late_rollback_rehearsal", "tpch_original_sf10", "tpch_m5_live_safety"):
            with self.assertRaises(ValueError):
                formal.target("0.01", "s0", bad)
        with self.assertRaises(ValueError):
            formal.require_live("latency", "10", "s0", "tpch_s0_sf10", 1, {"latency"})

    def test_six_group_latency_and_separate_sensitivity(self):
        schedule = formal.design("latency")
        groups = {(scale, stage) for scale, value in schedule.items() for stage in value["targets"]}
        self.assertEqual(len(groups), 6)
        self.assertEqual(sum(len(block["schema_order"])*len(block["worker_orders"][0])
                             for item in schedule.values() for block in item["schedule"]), 396)
        self.assertEqual(22*len(groups), 132)
        for item in schedule.values():
            self.assertEqual(len({tuple(b["schema_order"]) for b in item["schedule"]}), 3)
        diagnostic = formal.design("sensitivity")
        self.assertEqual(set(diagnostic), {"1"})
        self.assertEqual(set(diagnostic["1"]["schedule"][0]["worker_orders"][0]), {17,20})
        self.assertEqual(diagnostic["1"]["optimizer"], "derived_merge=off")
        self.assertNotEqual(schedule["1"]["optimizer"], diagnostic["1"]["optimizer"])

    def test_gate_and_concurrency_escalation(self):
        schema = formal.TARGETS["1"]["s2"]
        with self.assertRaisesRegex(ValueError, "disabled"):
            formal.require_live("throughput", "1", "s2", schema, 1, {"throughput"})
        with patch.object(formal, "FORMAL_GATE_OPEN", True):
            with self.assertRaisesRegex(ValueError, "escalation"):
                formal.require_live("throughput", "1", "s2", schema, 8, {"throughput","workers-8"})
            formal.require_live("throughput", "1", "s2", schema, 4, {"throughput","workers-4"})
        with self.assertRaisesRegex(ValueError, "disabled"):
            formal.prepare("storage", None)

    def test_artifact_and_sql_fingerprints(self):
        first = formal.eq.m2.Query("SELECT 1")
        second = formal.eq.m2.Query("SELECT 1","CREATE SQL SECURITY INVOKER VIEW m2_q15_revenue AS SELECT 1")
        self.assertNotEqual(formal.qualified_sql_identity(first), formal.qualified_sql_identity(second))
        with TemporaryDirectory() as temporary, patch.object(formal,"ROOT",Path(temporary)):
            relative = Path("report.json")
            (Path(temporary)/relative).write_text("{}", encoding="utf8")
            fingerprint = formal.sha256(b"{}").hexdigest()
            self.assertEqual(formal.accepted_artifact(relative, {relative.as_posix():fingerprint}), {})
            with self.assertRaises(ValueError):
                formal.accepted_artifact(relative, {relative.as_posix():"f"*64})

    def test_scale_manifest_and_evidence_binders_are_mandatory(self):
        with patch.object(formal.eq, "workload", side_effect=ValueError("manifest mismatch")) as source:
            for scale in ("0.01","1"):
                with self.assertRaisesRegex(ValueError, "manifest mismatch"):
                    formal.bind(scale)
            self.assertEqual([call.args for call in source.call_args_list], [("0.01",),("1",)])
        with patch.object(formal.eq,"workload",return_value=(None,"digest",{})), patch.object(
                formal,"pinned",return_value={}):
            with self.assertRaisesRegex(ValueError,"Missing accepted fingerprint"):
                formal.bind("0.01")

    def test_results_keep_scale_identity_and_exclude_timeouts(self):
        bound = {"scale":"1","manifest":"manifest","provenance":{"17":{"s0":{"sql_sha256":"sql","parameter_sha256":"log"}}}}
        fields = formal.observation(bound,"commit","sensitivity","id","s0",17)
        self.assertEqual((fields["scale"], fields["schema"], fields["optimizer_condition"]),
                         ("1","tpch_s0_sf1","derived_merge=off"))
        with TemporaryDirectory() as temporary:
            path = Path(temporary)/"raw.jsonl"
            rows = [dict(stage="s0",query=17,phase="measured",status="TIMEOUT"),
                    dict(stage="s0",query=17,phase="measured",status="PASS",fetch_latency_ns=8)]
            path.write_text("\n".join(map(json.dumps, rows))+"\n", encoding="utf8")
            result = formal.latency_summary(path)["s0-q17"]
        self.assertEqual((result["median_ns"],result["completion_rate"]), (8,0.5))

    def test_throughput_efficiency_uses_matched_scale_and_complete_windows(self):
        windows = [dict(status="COMPLETE",scale="1",stage="s1",workers=1,success_per_second=5),
                   dict(status="COMPLETE",scale="1",stage="s1",workers=4,success_per_second=10),
                   dict(status="ABORTED",scale="1",stage="s1",workers=4,success_per_second=100)]
        summary = formal.throughput_comparison(windows)["1/s1/4"]
        self.assertEqual((summary["speedup"],summary["efficiency"]), (2,0.5))


if __name__ == "__main__":
    unittest.main()
