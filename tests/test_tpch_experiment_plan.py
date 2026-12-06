import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import generate_tpch, tpch_experiment_plan as m5


class ExperimentPlanTests(unittest.TestCase):
    def test_scope_and_generation_are_explicit(self):
        m5.require_target("10", "s0", "tpch_s0_sf10")
        for args in (("1", "s0", "tpch_s0_sf1"), ("10", "s0", "tpch_s1_sf10"), ("10", "s2", "tpch_m0")):
            with self.subTest(args=args), self.assertRaises(ValueError):
                m5.require_target(*args)
        with self.assertRaisesRegex(ValueError, "disabled"):
            m5.require_target("10", "s2", "tpch_original_sf10", live=True)
        for scale in ("10", "10.0"):
            with self.assertRaisesRegex(ValueError, "approval"):
                generate_tpch.generate(scale, False)

    def test_manifest_bytes_scale_and_cardinalities(self):
        hash_value = "a" * 64
        fields = {"scale_factor": "10", "qgen_seed": 1729,
                  "tables": {n: {"sha256": hash_value, "rows": m5.expected_rows(n, "10") or 60000000}
                             for n in m5.TABLES},
                  "queries": {str(i): {"sha256": hash_value, "parameter_log": {"sha256": hash_value}}
                              for i in range(1, 23)}}
        raw = json.dumps(fields).encode()
        digest = sha256(raw).hexdigest()
        self.assertEqual(m5.source_manifest(raw, digest), digest)
        with self.assertRaises(ValueError):
            m5.source_manifest(raw + b"\n", digest)
        fields["tables"]["region"]["rows"] = 50
        raw = json.dumps(fields).encode()
        with self.assertRaises(ValueError):
            m5.source_manifest(raw, sha256(raw).hexdigest())

    def test_schedule_balances_order_and_keeps_sensitivity_separate(self):
        p = m5.plan("latency", 3, 1)
        self.assertEqual(p, m5.plan("latency", 3, 1))
        self.assertEqual({b["schema_order"][0] for b in p["schedule"]}, set(m5.TARGETS))
        self.assertEqual(sum(len(b["worker_orders"][0]) * len(b["schema_order"]) for b in p["schedule"]), 198)
        for b in m5.plan("throughput", 3, 8)["schedule"]:
            self.assertEqual(len({tuple(order) for order in b["worker_orders"]}), 8)
            self.assertTrue(all(sorted(order) == list(range(1, 23)) for order in b["worker_orders"]))
        sensitivity = m5.plan("sensitivity", 3, 1)
        self.assertEqual(sensitivity["optimizer"], "derived_merge=off")
        self.assertEqual(sorted(sensitivity["schedule"][0]["worker_orders"][0]), [17, 20])
        for kind, repetitions, workers in (("latency", 0, 1), ("sensitivity", 3, 4), ("throughput", 3, 2)):
            with self.assertRaises(ValueError):
                m5.plan(kind, repetitions, workers)

    def test_partial_result_is_not_completed_latency(self):
        def operation(_):
            yield "row"
            raise TimeoutError

        result = m5.observe(operation, 1, clock=iter((10, 20)).__next__)
        self.assertEqual(result, {"query": 1, "status": "TIMEOUT", "partial_rows": 1, "attempt_elapsed_ns": 10})

    def test_workers_serialize_view_ownership_and_cleanup_failed_query(self):
        active = set()

        def operation(worker, query, lock):
            def create():
                if active:
                    raise AssertionError("View collision")
                active.add(worker)

            with m5.q15_lifecycle(lock, create, lambda: active.remove(worker)):
                yield query
                if worker == 0:
                    raise TimeoutError

        results = m5.simulate_workers([[15]] * 4, operation, attempts=2)
        self.assertFalse(active)
        self.assertEqual([[case["status"] for case in worker] for worker in results],
                         [["TIMEOUT"] * 2] + [["PASS"] * 2] * 3)

    def test_optimizer_restoration_and_report_exclusivity(self):
        state = ["default"]
        with self.assertRaises(RuntimeError):
            with m5.temporary_optimizer(lambda: state[0], lambda s: state.__setitem__(0, s), "off"):
                self.assertEqual(state[0], "off")
                raise RuntimeError
        self.assertEqual(state[0], "default")
        with TemporaryDirectory() as d:
            path = Path(d) / "result.json"
            m5.write_report(path, {"status": "FAIL"})
            with self.assertRaises(FileExistsError):
                m5.write_report(path, {"status": "PASS"})
            self.assertEqual(json.loads(path.read_text()), {"status": "FAIL"})

    def test_planning_resource_floors(self):
        m5.check_preparation_floors({"shared": 150*m5.GIB}, 8*m5.GIB)
        with self.assertRaises(ValueError):
            m5.check_preparation_floors({"shared": 149*m5.GIB}, 8*m5.GIB)
        with self.assertRaises(ValueError):
            m5.check_preparation_floors({"shared": 150*m5.GIB}, 7*m5.GIB)

    def test_bound_source_files_are_rehashed(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            names = ("region.tbl", "q01.sql", "q01.parameters.tsv")
            for name in names:
                (root / name).write_text("fixture", encoding="ascii")
            table, query, params = [m5.describe_file(root / name) for name in names]
            raw = json.dumps({"tables": {"region": table}, "queries": {"1": {**query, "parameter_log": params}}})
            m5.verify_source_files(raw, root, root)
            (root / "q01.parameters.tsv").write_text("changed", encoding="ascii")
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                m5.verify_source_files(raw, root, root)
