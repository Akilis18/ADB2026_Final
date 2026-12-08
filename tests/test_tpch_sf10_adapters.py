from contextlib import contextmanager
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from scripts import tpch_rehearsal_monitor as monitor, tpch_sf10_construction as build, tpch_sf10_workload as work


class ConstructionTests(unittest.TestCase):
    def test_gate_refuses_live_work_even_with_switch(self):
        for command in ("load", "verify", "reconcile"):
            with self.assertRaisesRegex(ValueError, "disabled"):
                build.require_operation(command, "s2", "tpch_original_sf10", "10", True)
        with self.assertRaisesRegex(ValueError, "isolated"):
            build.require_operation("rehearse", "s1", "tpch_s1_sf1", "1", True)
        with patch.object(build, "REHEARSAL_GATE_OPEN", False):
            with self.assertRaisesRegex(ValueError, "authorization"):
                build.require_operation("rehearse", "s1", build.REHEARSAL, "1", True)
        with patch.object(build, "REHEARSAL_GATE_OPEN", True):
            build.require_operation("rehearse", "s1", build.REHEARSAL, "1", True)

    def test_evidence_binding_and_reconciliation_classification(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/"record.json"
            path.write_bytes(b"{}")
            self.assertEqual(build.read_bound(path,sha256(b"{}").hexdigest()),b"{}")
            with self.assertRaises(ValueError):
                build.read_bound(path,sha256(b"[]").hexdigest())
        expect = {"region":5,"customer":3}
        self.assertEqual(build.classify([],expect,{},False),"empty_schema")
        self.assertEqual(build.classify(["region"],expect,{},False),"partial_or_unexpected_ddl")
        self.assertEqual(build.classify(expect,expect,dict.fromkeys(expect,0),False),
                         "empty_tables_rollback_compatible")
        self.assertEqual(build.classify(expect,expect,expect,False),"inconsistent_or_unverified_population")
        self.assertEqual(build.classify(expect,expect,expect,True),"complete_verified_population")

    def test_profile_uses_exact_canonical_order_and_participation(self):
        o = build.original
        originals = o.schema_tables()
        synthetic = {
            "region":[(2,"b","x"),(1,"a","x")],
            "customer":[(1,"a","b",1,"c",Decimal("1.00"),"d","e"),
                        (2,"f","g",1,"h",Decimal("2.00"),"i","j")],
        }
        with TemporaryDirectory() as directory, patch.object(
            build.variants,"source_rows",side_effect=lambda _, table:iter(synthetic.get(table.name,()))
        ):
            profile = build.source_profile(Path(directory),originals,Path(directory),lambda:None)
        region = next(t for t in originals if t.name=="region")
        expected = b"".join(o.row_bytes(row,region.columns) for row in sorted(synthetic["region"]))
        self.assertEqual(profile["content"]["region"]["ordered_canonical_sha256"],sha256(expected).hexdigest())
        self.assertEqual(profile["customers_without_orders"],2)
        self.assertEqual(build.stored_counts("s1",profile)["residual_orders"],0)

    def test_reconciliation_reads_partial_inventory_without_attempting_repair(self):
        conn = MagicMock()
        verify = MagicMock()
        report = {}
        with patch.object(build.original,"schema_objects",return_value=[("region",)]):
            result = build.reconcile(conn,"s2",build.plan.TARGETS["s2"],[],
                                     {"region":5,"customer":3},verify,report)
        self.assertEqual(result,"partial_or_unexpected_ddl")
        self.assertEqual(report["objects"],["region"])
        conn.start_transaction.assert_called_once_with(consistent_snapshot=True,readonly=True)
        verify.assert_not_called()
        conn.cursor.return_value.execute.assert_not_called()

    def test_rehearsal_rolls_back_without_commit_intent(self):
        conn = MagicMock()
        conn.unread_result = False
        cur = conn.cursor.return_value
        cur.fetchone.return_value = (67108864,)
        report = {"created_tables":[],"load":{}}
        with TemporaryDirectory() as directory, patch.object(build.original,"schema_objects",return_value=[]), \
             patch.object(build.variants,"inspect_empty_object_categories"), \
             patch.object(build.variants,"inspect_variant"):
            build.capacity.load(conn,"s1",build.REHEARSAL,None,[],[],{},{},Path(directory),
                                lambda **kw:None,report,rollback_only=True)
            self.assertFalse((Path(directory)/"commit-intent.json").exists())
        self.assertEqual(report["transaction"],"intentionally_rolled_back")
        conn.rollback.assert_called_once()
        conn.commit.assert_called_once()  # DDL/session boundary only.

    def test_unread_stream_disconnects_on_resource_stop(self):
        conn = MagicMock()
        conn.unread_result = True
        conn.cursor.return_value.fetchone.return_value = (67108864,)
        report = {"created_tables":[],"load":{}}
        with TemporaryDirectory() as directory, patch.object(build.original,"schema_objects",return_value=[]), \
             patch.object(build.variants,"inspect_empty_object_categories"), \
             patch.object(build.variants,"inspect_variant"), \
             patch.object(build.capacity,"verify",side_effect=ValueError("resource floor")):
            with self.assertRaisesRegex(ValueError,"resource floor"):
                build.capacity.load(conn,"s2",build.plan.TARGETS["s2"],None,[],[],{},{},Path(directory),
                                    lambda **kw:None,report)
        self.assertEqual(report["transaction"],"rollback_by_disconnect_unconfirmed")
        conn.close.assert_called_once()

    def test_late_gate_and_monitor_refuse_every_other_target(self):
        with self.assertRaisesRegex(ValueError, "authorization"):
            monitor.command(["--late", "--admin-confirmed-empty"])
        with patch.object(build, "LATE_GATE_OPEN", True):
            for schema in (*build.plan.TARGETS.values(), build.REHEARSAL, "tpch_s1_sf1"):
                with self.assertRaisesRegex(ValueError, "target"):
                    build.require_operation("rehearse-late", "s1", schema, "1", True)
            target, command = monitor.command(["--late", "--admin-confirmed-empty"])
            self.assertEqual(target, build.LATE_REHEARSAL)
            self.assertEqual(command[-3:], [target, "--approved-live-phase", "--admin-confirmed-empty"])

    def test_late_rollback_verifies_all_reference_relations_before_rollback(self):
        self.check_late_rollback(acknowledged=True)

    def test_late_rollback_lost_acknowledgment_is_uncertain(self):
        self.check_late_rollback(acknowledged=False)

    def check_late_rollback(self, *, acknowledged):
        conn = MagicMock()
        conn.cursor.return_value.fetchone.return_value = (67108864,)
        originals = build.original.schema_tables()
        expected = {table.name: {"rows": 1} for table in originals}
        report = {"created_tables": [], "load": {}}
        phases = []

        def fail_or_acknowledge():
            phases.append("rollback")
            if not acknowledged:
                raise TimeoutError("acknowledgment lost")

        conn.rollback.side_effect = fail_or_acknowledge
        with TemporaryDirectory() as directory, patch.object(build.original, "schema_objects", return_value=[]), \
             patch.object(build.variants, "inspect_empty_object_categories"), \
             patch.object(build.variants, "inspect_variant"), \
             patch.object(build.capacity, "verify", side_effect=lambda *a, **k: phases.append("verify")) as verify:
            def load():
                build.capacity.load(conn, "s1", build.LATE_REHEARSAL, None, [], originals, expected, {},
                                    Path(directory), lambda **kw: None, report, rollback_only=True,
                                    late_rollback=True)

            if acknowledged:
                load()
                self.assertEqual(report["transaction"], "intentionally_rolled_back")
            else:
                with self.assertRaisesRegex(TimeoutError, "acknowledgment lost"):
                    load()
                self.assertEqual(report["transaction"], "rollback_acknowledgment_uncertain")
                conn.close.assert_called_once()
            self.assertIs(verify.call_args.args[4], expected)
            self.assertFalse((Path(directory) / "commit-intent.json").exists())
        self.assertEqual(phases, ["verify", "rollback"])
        self.assertEqual(conn.method_calls.count(unittest.mock.call.commit()), 1)
        conn.rollback.assert_called_once()

    def test_late_rollback_cannot_skip_the_canonical_reference(self):
        conn = MagicMock()
        with self.assertRaisesRegex(ValueError, "complete canonical"):
            build.capacity.load(conn, "s1", build.LATE_REHEARSAL, None, [], build.original.schema_tables(),
                                {}, {}, Path("."), lambda **kw: None, {}, rollback_only=True,
                                late_rollback=True)
        conn.cursor.assert_not_called()


class WorkloadTests(unittest.TestCase):
    def test_q15_contention_does_not_release_or_touch_another_sessions_view(self):
        cur = MagicMock()
        cur.fetchone.return_value = (0,)
        query = work.equivalence.m2.Query("SELECT 1", "CREATE SQL SECURITY INVOKER VIEW m2_q15_revenue AS SELECT 1")
        detail = {"warnings": []}
        with self.assertRaises(TimeoutError):
            with work.view_lifecycle(cur, query, work.plan.TARGETS["s1"], detail):
                self.fail("Contender entered the Q15 lifecycle")
        cur.execute.assert_called_once()
        self.assertIn("view_lock_wait_ns", detail)

    def test_cancellation_requires_live_owned_select_and_clears_registration(self):
        active = work.ActiveSelects()
        schema = work.plan.TARGETS["s1"]
        conn = MagicMock()
        cur = conn.cursor.return_value
        cur.fetchone.side_effect = [(12,), None]
        with patch.object(work.o.mysql.connector, "connect", return_value=conn):
            with self.assertRaises(TimeoutError):
                with active.statement(12, schema), active.statement(13, schema):
                    active.cancel()
                    raise TimeoutError
        statements = [entry.args[0] for entry in cur.execute.call_args_list]
        self.assertEqual([sql for sql in statements if sql.startswith("KILL")], ["KILL QUERY 12"])
        self.assertEqual(active.active, {})
    def test_scope_and_progressive_concurrency(self):
        schema = work.plan.TARGETS["s0"]
        with self.assertRaisesRegex(ValueError,"disabled"):
            work.require_run("latency","10","s0",schema,1,{"latency"})
        with self.assertRaises(ValueError):
            work.require_run("latency","1","s0","tpch_s0_sf1",1,{"latency"})
        with patch.object(work,"LIVE_GATE_OPEN",True):
            with self.assertRaisesRegex(ValueError,"escalation"):
                work.require_run("throughput","10","s0",schema,8,{"throughput","workers-8"})
            work.require_run("throughput","10","s0",schema,8,{"throughput","workers-4","workers-8"})

    def test_window_membership_and_boundary_accounting(self):
        records = [{"query":i,"admitted_ns":start,"completed_ns":end,"status":status}
                   for i,(start,end,status) in enumerate([(1,12,"PASS"),(10,11,"PASS"),
                                                          (12,20,"PASS"),(16,17,"TIMEOUT")],1)]
        observed = work.summarize_window(records,10,20)
        self.assertEqual(observed["admitted"],3)
        self.assertEqual(observed["successful_within"],1)
        self.assertEqual(observed["in_flight_at_start"],1)
        self.assertEqual(observed["in_flight_at_end"],1)
        self.assertEqual(observed["measured_outcomes"],{"PASS":2,"TIMEOUT":1})
        self.assertEqual(work.admit_phase(20,10,20),"closed")

    def test_q15_refuses_collision_and_never_drops_foreign_view(self):
        cur = MagicMock()
        cur.fetchone.side_effect = [(1,),(1,),(1,)]
        q = work.equivalence.m2.Query("SELECT 1","CREATE SQL SECURITY INVOKER VIEW m2_q15_revenue AS SELECT 1")
        with self.assertRaisesRegex(work.LifecycleError,"Unexpected Q15"):
            with work.view_lifecycle(cur,q,work.plan.TARGETS["s0"],{"warnings":[]}):
                self.fail("Unexpected existing view was used.")
        statements = [v.args[0] for v in cur.execute.call_args_list]
        self.assertFalse(any(s.startswith(("CREATE","DROP")) for s in statements))
        self.assertIn("RELEASE_LOCK",statements[-1])

    def test_q15_is_cleaned_after_failed_select(self):
        cur = MagicMock()
        cur.warnings = []
        cur.fetchone.side_effect = [(1,),(0,),(0,),(1,)]
        q = work.equivalence.m2.Query("SELECT 1","CREATE SQL SECURITY INVOKER VIEW m2_q15_revenue AS SELECT 1")
        d = {"warnings":[]}
        with self.assertRaises(TimeoutError):
            with work.view_lifecycle(cur,q,work.plan.TARGETS["s0"],d):
                raise TimeoutError
        self.assertTrue(d["view_created"] and d["view_removed"] and d["view_lock_released"])

    def test_exact_typed_format_and_timeout_latency_classification(self):
        q = {"columns":["revenue"],"types":["DECIMAL"],"rows":[["1.00"]],"candidates":None}
        self.assertTrue(work.validate_timed(6,q,(["revenue"],["DECIMAL"],[(Decimal("1.0"),)])))
        self.assertFalse(work.validate_timed(6,q,(["revenue"],["DECIMAL"],[(Decimal("1.01"),)])))
        detail = {"fetch_latency_ns":1}
        with patch.object(work,"check_resources",return_value={}), \
             patch.object(work,"execute_query",side_effect=TimeoutError):
            work.benchmark_attempt(None,1,"schema",None,None,6,q,detail)
        self.assertEqual(detail["status"],"TIMEOUT")
        self.assertNotIn("fetch_latency_ns",detail)

    def test_latency_reports_warmups_separately(self):
        @contextmanager
        def fake_worker(*_, **__):
            connection = MagicMock()
            connection.unread_result = False
            yield connection,1

        def record(*args):
            args[-1]["status"]="PASS"

        schedule = work.plan.plan("latency",3,1)
        dummy_queries = {n:dict.fromkeys(work.plan.TARGETS,None) for n in range(1,23)}
        qualified = {str(n):dict.fromkeys(work.plan.TARGETS,None) for n in range(1,23)}
        observations = []
        with patch.object(work,"worker",fake_worker), patch.object(work,"benchmark_attempt",side_effect=record), \
             patch.object(work,"append_event",side_effect=lambda p,l,d:observations.append(d)):
            work.latency(schedule,dummy_queries,qualified,[],None)
        self.assertEqual(sum(v["phase"]=="warmup" for v in observations),66)
        self.assertEqual(sum(v["phase"]=="measured" for v in observations),198)
