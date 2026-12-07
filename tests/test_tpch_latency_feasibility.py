from collections import Counter
import unittest
from unittest.mock import MagicMock, patch

from scripts import tpch_latency_feasibility as feasibility


class LatencyFeasibilityTests(unittest.TestCase):
    def test_fixed_matched_schedule(self):
        attempts = feasibility.schedule()
        self.assertEqual(len(attempts),24)
        self.assertEqual(attempts,feasibility.schedule())
        counts = Counter((a["scale"], a["stage"], a["query"]) for a in attempts)
        self.assertEqual(set(counts), {(scale, stage, number) for scale in ("0.01","1")
                                      for stage in ("s0","s1","s2") for number in (6,15,17,20)})
        self.assertTrue(all(count==1 for count in counts.values()))
        self.assertEqual([a["sequence"] for a in attempts],list(range(1,25)))

    def test_exact_checkpoint_authorization_and_timeout_required(self):
        with self.assertRaises(ValueError):
            feasibility.require_execution(True,feasibility.BASELINE)
        with patch.object(feasibility,"D0_GATE_OPEN",True):
            for approval, head in ((False,feasibility.BASELINE),(True,"wrong-checkpoint")):
                with self.assertRaises(ValueError):
                    feasibility.require_execution(approval,head)
            feasibility.require_execution(True,feasibility.BASELINE)
            with patch.object(feasibility.runner,"TIMEOUT",200):
                with self.assertRaises(ValueError):
                    feasibility.require_execution(True,feasibility.BASELINE)

    def test_only_idle_exact_owner_satisfies_server_cleanup(self):
        observer = MagicMock()
        observer.fetchone.side_effect = [(feasibility.o.ACCOUNT,"tpch_s0_sf1","Sleep"),
                                         (feasibility.o.ACCOUNT,"tpch_s0_sf1","Query"),
                                         (feasibility.o.ACCOUNT,"tpch_s1_sf1","Sleep"),None]
        outcomes = [feasibility.worker_is_idle(observer,100,"tpch_s0_sf1") for _ in range(4)]
        self.assertEqual(outcomes,[True,False,False,False])


if __name__ == "__main__":
    unittest.main()
