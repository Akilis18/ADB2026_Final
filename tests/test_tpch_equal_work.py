from collections import Counter
from contextlib import closing, contextmanager, nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BrokenBarrierError, Event
import unittest
from unittest.mock import MagicMock, patch

from scripts import tpch_equal_work as equal


def small_run(clients=1):
    workers=[{"worker":w,"operations":[dict(attempt_id=f"x/w{w}/{i}",worker=w,query=i)
                                      for i in (6,17)]} for w in range(clients)]
    return dict(run="x",scale="1",stage="s0",schema="tpch_s0_sf1",clients=clients,repetition=1,workers=workers)


class EqualWorkTests(unittest.TestCase):
    def test_exact_schedule_and_matched_offered_distributions(self):
        for clients,total in ((1,4158),(4,16632)):
            runs=equal.schedule(clients)
            self.assertEqual(len(runs),18)
            self.assertEqual(sum(len(w["operations"]) for r in runs for w in r["workers"]),total)
            self.assertEqual(len({x["attempt_id"] for r in runs for w in r["workers"] for x in w["operations"]}),total)
            for r in runs:
                for w in r["workers"]:
                    self.assertEqual(Counter(o["query"] for o in w["operations"]),
                                     dict.fromkeys(range(1,23),equal.CYCLES[r["scale"]]))
            sets={}
            for r in runs:
                condition=(r["scale"],r["repetition"])
                order=[[o["query"] for o in w["operations"]] for w in r["workers"]]
                self.assertEqual(sets.setdefault(condition,order),order)

    def test_separate_gates(self):
        with patch.multiple(equal,ONE_CLIENT_GATE_OPEN=True,FOUR_CLIENT_GATE_OPEN=False):
            equal.require_gate(1,True,False,"ok","ok")
            with self.assertRaises(ValueError):
                equal.require_gate(4,True,True,"ok","ok")
        with patch.multiple(equal,ONE_CLIENT_GATE_OPEN=False,FOUR_CLIENT_GATE_OPEN=True):
            equal.require_gate(4,True,True,"ok","ok")
            for n,approval in ((1,True),(4,False),(8,True)):
                with self.assertRaises(ValueError):
                    equal.require_gate(n,True,approval,"ok","ok")
            with self.assertRaises(ValueError):
                equal.require_gate(4,True,True,"ok","wrong")

    def test_timeout_is_offered_work_inside_makespan(self):
        ns=equal.runner.NS
        run=small_run()
        records=[dict(attempt_id="x/w0/6",worker=0,query=6,status="PASS",correctness_status="PASS",
                      cleanup_status="PASS",fetch_latency_ns=ns),
                 dict(attempt_id="x/w0/17",worker=0,query=17,status="TIMEOUT",cleanup_status="PASS")]
        m=equal.run_metrics(run,records,10*ns,[912*ns],ns,913*ns)
        self.assertEqual((m["offered"],m["correct"],m["timeouts"]),(2,1,1))
        self.assertEqual(m["makespan_seconds"],902)
        self.assertEqual(m["successful_qps"],1/902)
        self.assertEqual(m["offered_qps"],2/902)
        self.assertNotIn("17",m["success_latency_median_ns"])
        with self.assertRaisesRegex(ValueError,"offered operation"):
            equal.run_metrics(run,records[:1],10*ns,[912*ns],ns,913*ns)

    def test_unsafe_and_duplicate_attempts_cannot_resume(self):
        r=small_run()
        facts=[("segment_start","s","s",{}),("run_start","s","x",{}),("dispatch","s","x/w0/6",{})]
        with self.assertRaisesRegex(ValueError,"Incomplete"):
            equal.prefix([r],facts)
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            equal.prefix([r],facts+[facts[-1]])
        with self.assertRaisesRegex(ValueError,"Incident"):
            equal.prefix([r],facts+[("incident","s","s",{})])
        with TemporaryDirectory() as tmp, closing(equal.safety.Journal(Path(tmp)/"journal.sqlite3",create=True)) as j:
            j.append("segment_start","s","s")
            j.append("run_start","s","x")
            for op in r["workers"][0]["operations"]:
                aid=op["attempt_id"]
                j.append("dispatch","s",aid)
                j.append("observation","s",aid)
                j.append("terminal","s",aid,cleanup_status="PASS")
            j.append("run_terminal","s","x",cleanup_status="PASS")
            equal.request_pause(j)
            j.append("segment_end","s","s",remaining=[],journal_prefix_sha256=equal.safety.digest(j.events()))
            self.assertEqual(equal.prefix([r],j.events()),1)
            with self.assertRaisesRegex(ValueError,"No active"):
                equal.request_pause(j)

    def test_manifest_keeps_exact_client_identity_and_server_start(self):
        b,c,e={"1":"b"},{"optimizer":"default"},{"boot_epoch":100}
        m=equal.proposed_manifest(1,b,c,e,"head")
        equal.verify_manifest(m,1,b,c,e,"head")
        for clients,environment,head in ((4,e,"head"),(1,{"boot_epoch":110},"head"),(1,e,"other")):
            with self.assertRaises(ValueError):
                equal.verify_manifest(m,clients,b,c,environment,head)

    def test_q15_observer_verifies_exact_owner_and_absence(self):
        observer,report=MagicMock(),{}
        observer.fetchone.side_effect=[(91,),(0,)]
        equal.q15_absence_under_lock(observer,91,"tpch_s0_sf1",report)
        self.assertTrue(all(report.values()))
        observer.fetchone.side_effect=[(92,),(0,)]
        with self.assertRaises(equal.runner.LifecycleError):
            equal.q15_absence_under_lock(observer,91,"tpch_s0_sf1",{})

    def test_q15_hook_runs_before_same_session_release(self):
        cursor = MagicMock(warnings=[])
        cursor.fetchone.side_effect=[(1,),(0,),(0,),(1,)]
        invocation = []
        def hook(detail):
            invocation.append(detail["view_removed"])
            self.assertFalse(any("RELEASE_LOCK" in c.args[0] for c in cursor.execute.call_args_list))
        query=equal.formal.eq.m2.Query("SELECT 1","CREATE SQL SECURITY INVOKER VIEW m2_q15_revenue AS SELECT 1")
        with equal.runner.view_lifecycle(cursor,query,"tpch_s0_sf1",{"warnings":[]},verify_absence=hook):
            pass
        self.assertEqual(invocation,[True])
        self.assertIn("RELEASE_LOCK",cursor.execute.call_args.args[0])

    def test_four_worker_barrier_and_persistent_connections(self):
        t=equal
        run=small_run(4)
        clock=[]
        @contextmanager
        def new_worker(*args,**kwargs):
            c=MagicMock()
            yield c,id(c)

        def operation(facts,segment,run,op,bound,conn,ident,*observer_and_active):
            self.assertTrue(any(k=="measurement_release" for k,_,_,_ in facts.events()))
            clock.append((op["worker"],ident))
            return dict(op,status="PASS",cleanup_status="PASS",correctness_status="PASS",fetch_latency_ns=1)

        for stop in (False,True):
            event=Event()
            if stop:event.set()
            with TemporaryDirectory() as tmp, closing(t.safety.Journal(Path(tmp)/"journal.sqlite3",create=True)) as j, \
                    patch.object(t.formal,"resources"),patch.object(t.formal,"audited",return_value=nullcontext({"session":[],"server":{}})), \
                    patch.object(t.runner,"watch_resources",return_value=nullcontext(event)),patch.object(t.o.mysql.connector,"connect"), \
                    patch.object(t.runner,"worker",side_effect=new_worker),patch.object(t,"perform",side_effect=operation), \
                    patch.object(t.safety.d0,"worker_is_idle",return_value=True),patch.object(t.safety,"independently_absent",return_value=True), \
                    patch.object(t.runner,"check_resources",return_value={}):
                args=(j,"seg",run,{"counts":{"s0":{}}},{"session":[],"server":{}})
                if stop:
                    # A ready peer can see the barrier abort before the stopping
                    # worker's own ResourceStop reaches the coordinator.
                    with self.assertRaises((t.runner.ResourceStop, BrokenBarrierError)):
                        t.measure(*args)
                    self.assertEqual(len(clock), 8)
                    self.assertFalse(any(fact[0] == "run_terminal" for fact in j.events()))
                else:
                    t.measure(*args)
                    self.assertEqual(len(clock),8)
                    self.assertEqual(len(set(clock)),4)
                    self.assertEqual(len([x for x in j.events() if x[0]=="worker_closed"]),4)


if __name__=="__main__":
    unittest.main()
