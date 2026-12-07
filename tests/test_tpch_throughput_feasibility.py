from contextlib import closing, contextmanager, nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import MagicMock, patch

from scripts import tpch_throughput_feasibility as throughput


class ThroughputFeasibilityTests(unittest.TestCase):
    def test_scope_seed_and_gate(self):
        windows = throughput.schedule()
        self.assertEqual([(x["scale"],x["stage"]) for x in windows],
                         [(s,t) for s in ("0.01","1") for t in ("s0","s1","s2")])
        self.assertEqual(len({tuple(x["queries"]) for x in windows}),1)
        self.assertEqual(set(windows[0]["queries"]),set(range(1,23)))
        self.assertTrue(all((x["seed"],x["workers"],x["worker_offset"],x["warm_seconds"],x["measurement_seconds"]) ==
                            (1729,1,0,300,1800) for x in windows))
        with patch.object(throughput,"D2A_GATE_OPEN",False), self.assertRaises(ValueError):
            throughput.require_gate(True,"id","id")
        with patch.object(throughput,"D2A_GATE_OPEN",True):
            throughput.require_gate(True,"id","id")
            for approved,expected in ((False,"id"),(True,"other")):
                with self.assertRaises(ValueError):
                    throughput.require_gate(approved,expected,"id")
            with patch.object(throughput.safety,"D1_GATE_OPEN",True), self.assertRaises(ValueError):
                throughput.require_gate(True,"id","id")

    def test_boundaries_and_coverage_preserve_excluded_outcomes(self):
        def record(identity,query,admitted,completed,status="PASS",clean="PASS"):
            return dict(attempt_id=identity,query=query,admitted_ns=admitted,completed_ns=completed,status=status,
                        correctness_status=status,cleanup_status=clean,phase="measured")
        ns=throughput.runner.NS
        records=[record("warm",1,1,20),record("included",2,10,30),
                 record("deadline",3,11,50),record("error",4,12,32,"TIMEOUT"),
                 record("dirty",5,13,35,clean="UNRESOLVED")]
        result=throughput.metrics(records,0,10,50,51)
        self.assertEqual((result["warmup_admissions"],result["measurement_admissions"],result["correct_completed_within"]),(1,4,1))
        self.assertEqual(result["warmup_crossing_measurement"],["warm"])
        self.assertEqual(result["outstanding_at_deadline"],["deadline"])
        self.assertEqual(result["successful_qps"],ns/40)
        self.assertEqual(result["correct_completion_rate"],0.25)
        self.assertFalse(result["workload_coverage"])
        self.assertEqual(result["measured_outcomes"]["TIMEOUT"],1)

    def test_durable_incomplete_and_duplicate_window(self):
        with TemporaryDirectory() as root, closing(throughput.safety.Journal(Path(root)/"journal.sqlite3",create=True)) as j:
            j.append("window_start","s","w01")
            j.append("dispatch","s","w01/1",window_id="w01")
            with self.assertRaisesRegex(ValueError,"incomplete window"):
                throughput.completed_prefix(throughput.schedule(),j.events())
            j.append("observation","s","w01/1",window_id="w01",status="TIMEOUT")
            j.append("terminal","s","w01/1",window_id="w01",cleanup_status="PASS")
            j.append("window_terminal","s","w01",cleanup_status="PASS")
            self.assertEqual(throughput.completed_prefix(throughput.schedule(),j.events()),1)
            facts=j.events()
            facts.append(facts[0])
            with self.assertRaisesRegex(ValueError,"Duplicate"):
                throughput.completed_prefix(throughput.schedule(),facts)

    def test_worker_is_persistent_and_closure_is_checked_at_window_end(self):
        t=throughput
        ns=t.runner.NS
        end=2100*ns
        worker=MagicMock()
        state=[]

        @contextmanager
        def worker_context(*args,**kwargs):
            state.append("connected")
            yield worker,42
            state.append("closed")

        def disappearance(*args):
            self.assertEqual(state,["connected","closed"])
            return True

        def operation(*args):
            self.assertIs(args[0],worker)
            self.assertEqual(state,["connected"])
            return dict(query=args[7],attempt_id=str(args[8]),admitted_ns=args[9],completed_ns=args[9]+1,
                        status="PASS",phase="warmup")

        with TemporaryDirectory() as tmp, closing(t.safety.Journal(Path(tmp)/"journal.sqlite3",create=True)) as journal, \
                patch.object(t.formal,"resources"), patch.object(t.formal,"audited",return_value=nullcontext({"session":[],"server":{}})), \
                patch.object(t.runner,"watch_resources",return_value=nullcontext(Event())), \
                patch.object(t.o.mysql.connector,"connect"), patch.object(t.runner,"worker",side_effect=worker_context), \
                patch.object(t,"operation",side_effect=operation) as run, patch.object(t.safety.d0,"worker_is_idle",return_value=True), \
                patch.object(t.safety,"independently_absent",side_effect=disappearance), \
                patch.object(t.runner,"check_resources",return_value={}), \
                patch.object(t,"perf_counter_ns",side_effect=[0,10,20,end,end,end+1,end+2]):
            result=t.measure_window(journal,t.schedule()[0],{"counts":{"s0":{}}},{"session":[],"server":{}},"s")
        self.assertEqual(run.call_count,2)
        self.assertEqual(result["warmup_admissions"],2)


if __name__=="__main__":
    unittest.main()
