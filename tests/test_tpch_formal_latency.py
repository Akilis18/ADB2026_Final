from collections import Counter
from contextlib import closing, nullcontext
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import MagicMock, patch

from scripts import tpch_formal_latency as latency


def entry(position, block="matched"):
    return dict(position=position,attempt_id=f"id-{position}",block=block,
                scale="1",stage="s0",query=17,schema="tpch_s0_sf1",phase="measured",repetition=2)


PROOF = dict(server_operation_ended=True,q15_worker_lifecycle_clean=True,
             worker_closed_and_q15_independently_clean=True,active_registry_empty=True)


class FormalLatencyTests(unittest.TestCase):
    def test_dedicated_gate_and_old_route_rejection(self):
        with patch.object(latency,"D1_GATE_OPEN",False), self.assertRaises(ValueError):
            latency.require_gate(True,"commit","commit")
        with patch.object(latency,"D1_GATE_OPEN",True):
            latency.require_gate(True,"commit","commit")
            for workload in ("throughput","sensitivity"):
                with self.assertRaises(ValueError):
                    latency.require_gate(True,"commit","commit",workload=workload)
            with self.assertRaises(ValueError):
                latency.require_gate(True,"commit","other")
            with self.assertRaises(ValueError):
                latency.require_gate(True,"commit","commit",active_workers=2)
        with patch.object(latency.formal,"FORMAL_GATE_OPEN",True), self.assertRaisesRegex(ValueError,"dedicated"):
            latency.formal.require_live("latency","1","s0","tpch_s0_sf1",1,{"latency"})

    def test_immutable_complete_two_scale_schedule(self):
        # Build a synthetic preflight serialization from the existing planner.
        design = latency.formal.design("latency")
        originals = []
        for s,v in design.items():
            for b in v["schedule"]:
                r = b["repetition"]
                for q in b["worker_orders"][0]:
                    for stage in b["schema_order"]:
                        for phase in (("warmup","measured") if r==1 else ("measured",)):
                            originals.append(dict(position=len(originals)+1,scale=s,stage=stage,
                                                  schema=v["targets"][stage],query=q,repetition=r,phase=phase))
        source = dict(baseline=latency.D0_COMMIT,design=design,attempts=originals)
        with patch.object(latency.formal,"pinned",return_value=source) as pinned:
            entries = latency.accepted_schedule()
            self.assertEqual(pinned.call_args.args[1],latency.SOURCE_SHA256)
            self.assertEqual(len({x["attempt_id"] for x in entries}),528)
            self.assertEqual(Counter(x["phase"] for x in entries),{"warmup":132,"measured":396})
            self.assertEqual(Counter(x["scale"] for x in entries),{"1":264,"0.01":264})
            self.assertEqual(Counter(Counter(x["block"] for x in entries).values()),{3:88,6:44})
            originals[4] = dict(originals[4],query=23)
            with self.assertRaisesRegex(ValueError,"ordered attempts changed"):
                latency.accepted_schedule()

    def test_reopen_unfinished_journal_requires_manual_review(self):
        with TemporaryDirectory() as name:
            path = Path(name)/"journal.sqlite3"
            with closing(latency.Journal(path,create=True)) as j:
                j.initialize({"run_id":"original"})
                j.append("segment_start","seg","seg")
                first = entry(1)
                j.append("dispatch","seg","id-1",**first)
                with self.assertRaises(sqlite3.IntegrityError):
                    j.append("dispatch","seg","id-1",**first)
            with closing(latency.Journal(path)) as j:
                self.assertEqual(j.manifest(),{"run_id":"original"})
                with self.assertRaisesRegex(ValueError,"Unresolved started"):
                    latency.reconcile([first],j.events())
                with self.assertRaises(sqlite3.IntegrityError):
                    j.db.execute("DELETE FROM events")

    def test_terminal_checkpoint_prefix_and_duplicate_rejection(self):
        first, second = entry(1), entry(2,"next")
        with TemporaryDirectory() as name, closing(latency.Journal(Path(name)/"journal.sqlite3",create=True)) as j:
            j.append("segment_start","seg","seg")
            self.fake_attempt(j,"seg",first,None,None,None,None,None)
            j.append("checkpoint","seg","seg",completed=1,remaining=[second],
                     journal_prefix_sha256=latency.digest(j.events()))
            self.assertEqual(latency.reconcile([first,second],j.events())[0],1)
            with self.assertRaises(sqlite3.IntegrityError):
                j.append("terminal","seg","id-1")
            facts=j.events()
            facts[0][3]["utc"]="changed"
            with self.assertRaisesRegex(ValueError,"Checkpoint"):
                latency.reconcile([first,second],facts)

    def test_resume_manifest_binds_both_scales_and_identity(self):
        entries=[entry(1)]
        env={"boot_epoch":120}
        b={"1":{"source":"a"},"0.01":{"source":"b"}}
        c={"optimizer_sha256":"default"}
        path=Path("journal.sqlite3")
        saved=dict(run_id="r",journal_id="j",implementation="commit",entries=entries,
                   schedule_sha256=latency.digest(entries),source_artifact_sha256=latency.SOURCE_SHA256,
                   bindings=b,conditions=c,targets=latency.formal.TARGETS,policy=latency.POLICY,
                   journal_path=str(path.resolve()),initial_environment=env)
        fingerprint=latency.digest(saved)
        latency.verify_resume(saved,"r",fingerprint,"j",path,entries,b,c,env,"commit")
        for wrong in ((entries,b,c,env,"other"),(entries,{"1":b["1"]},c,env,"commit"),
                      (entries,b,c,{"boot_epoch":125},"commit"),([entry(2)],b,c,env,"commit")):
            with self.assertRaises(ValueError):
                latency.verify_resume(saved,"r",fingerprint,"j",path,*wrong)
        with self.assertRaises(ValueError):
            latency.verify_resume(saved,"r",fingerprint,"j",Path("copy.sqlite3"),entries,b,c,env,"commit")

    @staticmethod
    def fake_attempt(journal, segment, item, *_):
        aid=item["attempt_id"]
        journal.append("dispatch",segment,aid,**item,connection_id=12)
        journal.append("observation",segment,aid,**item,connection_id=12,status="PASS")
        journal.append("terminal",segment,aid,**item,connection_id=12,status="PASS",cleanup_status="PASS",proof=PROOF)

    def test_graceful_pause_stops_at_block_then_resume_skips_prefix(self):
        entries=[entry(1),entry(2),entry(3,"next")]
        saved={"run_id":"test","entries":entries}
        conditions={"session":[],"server":{}}
        with TemporaryDirectory() as name, closing(latency.Journal(Path(name)/"journal.sqlite3",create=True)) as j, \
                patch.object(latency,"attempt",side_effect=self.fake_attempt) as attempt, \
                patch.object(latency.runner,"watch_resources",return_value=nullcontext(Event())), \
                patch.object(latency.runner,"check_resources",return_value={}), \
                patch.object(latency.o.mysql.connector,"connect",return_value=MagicMock()):
            self.assertEqual(latency.execute_segment(j,saved,{},conditions,{},0,None,blocks=1),2)
            offset, check=latency.reconcile(entries,j.events())
            self.assertEqual(check["remaining"],[entries[2]])
            self.assertEqual(latency.execute_segment(j,saved,{},conditions,{},offset,check),3)
            self.assertEqual([x.args[2]["position"] for x in attempt.call_args_list],[1,2,3])
            starts=[x[3] for x in j.events() if x[0]=="segment_start"]
            self.assertEqual(starts[1]["previous_operation"]["attempt_id"],"id-2")
            self.assertTrue(starts[1]["connections_recreated"])

    def test_resource_stop_leaves_an_incident_without_dispatch(self):
        event=Event()
        event.set()
        with TemporaryDirectory() as name, closing(latency.Journal(Path(name)/"journal.sqlite3",create=True)) as j, \
                patch.object(latency.runner,"watch_resources",return_value=nullcontext(event)), \
                patch.object(latency.o.mysql.connector,"connect",return_value=MagicMock()):
            with self.assertRaises(latency.runner.ResourceStop):
                latency.execute_segment(j,{"entries":[entry(1)],"run_id":"r"},{},{"session":[]},{},0,None)
            self.assertEqual([e[0] for e in j.events()],["segment_start","incident"])
            with self.assertRaisesRegex(ValueError,"incident"):
                latency.reconcile([entry(1)],j.events())

    def exercise_operation(self, status, code, *, idle=True, absent=True, query=17, lifecycle=True, observer_fails=False,
                           delayed=False):
        item = dict(entry(1),query=query)
        b = {"1":{"manifest":"m","provenance":{str(query):{"s0":{}}},
                  "queries":{query:{"s0":None}},"results":{str(query):{"s0":None}}}}
        conn = MagicMock(unread_result=False)
        conn.is_connected.return_value=True
        active=MagicMock(active={})
        observer=MagicMock()
        observer.fetchone.side_effect=[(12,latency.o.ACCOUNT,"tpch_s0_sf1","Sleep"),None]
        disappearance=latency.independently_absent

        def operation(*args):
            args[-1].update(status=status,error=f"MySQL error {code}",fetch_latency_ns=900_000_000_000,
                            view_lock_acquired=lifecycle,view_created=True,view_removed=True,view_lock_released=lifecycle)

        with TemporaryDirectory() as name, closing(latency.Journal(Path(name)/"journal.sqlite3",create=True)) as j, \
                patch.object(latency.runner,"worker",return_value=nullcontext((conn,12))), \
                patch.object(latency.runner,"benchmark_attempt",side_effect=operation), \
                patch.object(latency.d0,"worker_is_idle",return_value=idle,
                             side_effect=RuntimeError("observer unavailable") if observer_fails else None), \
                patch.object(latency,"independently_absent",return_value=absent,wraps=disappearance if delayed else None,
                             side_effect=disappearance if delayed else None), patch.object(latency,"sleep"):
            j.append("segment_start","s","s")
            expect_raise = not idle or not absent or not lifecycle or observer_fails or status=="INTERRUPTED"
            args = (j,"s",item,b,{"session":[],"optimizer_sha256":"x"},observer,active,"r")
            if expect_raise:
                with self.assertRaises((ValueError,RuntimeError)):
                    latency.attempt(*args)
            else:
                latency.attempt(*args)
            return j.events()

    def test_timeout_confirmed_persists_code_and_no_completed_latency(self):
        events=self.exercise_operation("TIMEOUT",3024)
        self.assertEqual([e[0] for e in events],["segment_start","dispatch","observation","terminal"])
        self.assertEqual(events[-1][3]["sql_error_code"],3024)
        self.assertNotIn("fetch_latency_ns",events[-1][3])

    def test_timeout_without_termination_and_observer_failure_retained(self):
        for facts in (self.exercise_operation("TIMEOUT",3024,idle=False),
                      self.exercise_operation("TIMEOUT",3024,observer_fails=True)):
            self.assertIn("observation",[e[0] for e in facts])
            self.assertNotIn("terminal",[e[0] for e in facts])
            with self.assertRaisesRegex(ValueError,"[Uu]nresolved"):
                latency.reconcile([entry(1)],facts)

    def test_interrupted_and_q15_cleanup(self):
        facts=self.exercise_operation("INTERRUPTED",1317)
        self.assertEqual(facts[-1][3]["status"],"INTERRUPTED")
        self.assertNotIn("fetch_latency_ns",facts[-1][3])
        self.assertEqual(self.exercise_operation("PASS",None,query=15)[-1][0],"terminal")
        for kwargs in ({"lifecycle":False},{"absent":False}):
            self.assertEqual(self.exercise_operation("PASS",None,query=15,**kwargs)[-1][0],"incident")

    def test_bounded_worker_disappearance_cases(self):
        idle = (12,latency.o.ACCOUNT,"tpch_s0_sf1","Sleep")
        cases = (
            (lambda:None, True,1,"ABSENT"),
            ([idle,idle,None],True,3,"ABSENT"),
            (lambda:idle,False,40,"DEADLINE_EXPIRED"),
            ([(12,latency.o.ACCOUNT,"tpch_s1_sf1","Sleep")],False,1,"IDENTITY_MISMATCH"),
            (latency.o.mysql.connector.Error("inspection error"),False,1,"OBSERVER_ERROR"),
        )
        for response, confirmed, polls, outcome in cases:
            with self.subTest(outcome=outcome,polls=polls):
                cursor, time_state, evidence = MagicMock(),[0.0],{}
                cursor.fetchone.side_effect = response
                def advance(seconds):
                    time_state[0] += seconds
                with patch.object(latency,"monotonic",side_effect=lambda:time_state[0]), \
                        patch.object(latency,"sleep",side_effect=advance):
                    self.assertEqual(latency.independently_absent(cursor,12,"tpch_s0_sf1",17,evidence),confirmed)
                self.assertEqual(evidence["polls"],polls)
                self.assertEqual(evidence["outcome"],outcome)
                self.assertLessEqual(evidence["elapsed_seconds"],10)
                self.assertTrue(all(call.args[1]==(12,) for call in cursor.execute.call_args_list))

    def test_q15_cleanup_checked_after_independent_disappearance(self):
        cursor,evidence = MagicMock(),{}
        cursor.fetchone.side_effect = [None,(0,),(1,)]
        self.assertTrue(latency.independently_absent(cursor,12,"tpch_s0_sf1",15,evidence))
        self.assertTrue(evidence["q15_view_absent"])
        self.assertTrue(evidence["q15_lock_free"])
        cursor.fetchone.side_effect = [None,(1,),(1,)]
        self.assertFalse(latency.independently_absent(cursor,12,"tpch_s0_sf1",15,{}))

    def test_verification_scope_is_exactly_two_queries_in_six_groups(self):
        entries = latency.cleanup_verification_entries()
        self.assertEqual(len(entries),12)
        self.assertEqual({(e["scale"],e["stage"],e["query"]) for e in entries},
                         {(scale,stage,q) for scale in ("0.01","1") for stage in ("s0","s1","s2") for q in (6,15)})
        self.assertTrue(all(e["phase"]=="cleanup-verification" for e in entries))

    def test_delayed_teardown_is_recorded_after_operation_for_all_statuses(self):
        for status,code in (("PASS",None),("TIMEOUT",3024),("INTERRUPTED",1317)):
            facts = self.exercise_operation(status,code,delayed=True)
            self.assertEqual([e[0] for e in facts],["segment_start","dispatch","observation","terminal"])
            observation, terminal = facts[-2][3],facts[-1][3]
            self.assertEqual(terminal["proof"]["disappearance"]["polls"],2)
            self.assertEqual(terminal["proof"]["disappearance"]["outcome"],"ABSENT")
            self.assertEqual(observation.get("fetch_latency_ns"),terminal.get("fetch_latency_ns"))


if __name__ == "__main__":
    unittest.main()
