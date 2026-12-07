import unittest

from scripts import tpch_latency_results as results


class LatencyExportTests(unittest.TestCase):
    def test_measured_only_with_unavailable_censored_and_matched_ratios(self):
        entries, terminal = [], {}
        for scale in ("0.01","1"):
            for stage in ("s0","s1","s2"):
                for query in range(1,23):
                    for phase in ("warmup","measured"):
                        ident = f"{scale}/{stage}/{query}/{phase}"
                        entries.append(dict(scale=scale,stage=stage,query=query,phase=phase,attempt_id=ident))
                        if scale=="1" and stage=="s0" and query==20:
                            terminal[ident] = dict(status="TIMEOUT",correctness_status="NOT RUN")
                        else:
                            duration = 10 if phase=="measured" else 1000
                            if scale=="1":
                                duration *= 3
                            if stage=="s1":
                                duration *= 2
                            terminal[ident] = dict(status="PASS",correctness_status="PASS",fetch_latency_ns=duration,
                                                   operation_ns=duration+1)
        export = {(x["scale"],x["stage"],x["query"]):x for x in results.summarize(entries,terminal)}
        self.assertEqual(len(export),132)
        timed = export["1","s0",20]
        self.assertEqual(timed["outcomes"],{"TIMEOUT":1})
        for key in ("median_fetch_ns","min_fetch_ns","max_fetch_ns","median_operation_ns",
                    "relative_latency_design_over_s2","speedup_of_s2_over_design","cross_scale_sf1_over_sf001"):
            self.assertIsNone(timed[key])
        measured = export["1","s1",20]
        self.assertEqual((measured["median_fetch_ns"],measured["median_operation_ns"]),(60,61))
        self.assertEqual(measured["relative_latency_design_over_s2"],2)
        self.assertEqual(measured["speedup_of_s2_over_design"],2)
        self.assertEqual(measured["cross_scale_sf1_over_sf001"],3)
        self.assertEqual(export["0.01","s0",20]["rank_among_successful"],1)
        self.assertEqual(export["0.01","s2",20]["rank_among_successful"],1)


if __name__ == "__main__":
    unittest.main()
