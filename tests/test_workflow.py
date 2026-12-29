from copy import deepcopy
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from agentic_workflows.workflow import WorkflowError, execute, packaged, parse_json, validate


def plan(*steps):
    return {"version":1,"goal":"Offline test","steps":list(steps)}


def step(ident, tool, **args):
    return {"id":ident,"tool":tool,"args":args}


class FixtureWorkflowTests(unittest.TestCase):
    def test_demo_routes_tools_and_never_applies_writes(self):
        result = execute(packaged("demo-plan.json"))
        self.assertEqual(result["provider"], "fixture")
        self.assertEqual(result["live_actions"], 0)
        self.assertEqual({x["agent"] for x in result["results"]},
                         {"calendar","calendar/mail","database","finance"})
        by_id = {x["id"]: x["result"] for x in result["results"]}
        self.assertFalse(by_id["review-slot"]["created"])
        self.assertFalse(by_id["draft"]["sent"])
        self.assertFalse(by_id["project-change"]["written"])
        self.assertEqual(by_id["project"]["value"],"draft")
        self.assertTrue(by_id["market-context"]["not_live_market_data"])
        self.assertEqual(execute(packaged("demo-plan.json")), result)

    def test_local_execution_opens_no_network_socket(self):
        with patch("socket.socket", side_effect=AssertionError("local route attempted a socket")):
            result=execute(packaged("demo-plan.json"))
        self.assertEqual(result["live_actions"],0)

    def test_ist_to_utc_and_half_open_conflicts(self):
        result = execute(plan(
            step("conflict","calendar.plan_event",title="Fixture only",start="2026-01-12T10:15",end="2026-01-12T10:25"),
            step("adjacent","calendar.plan_event",title="Fixture only",start="2026-01-12T10:30",end="2026-01-12T11:00"),
            step("offset","calendar.search",start="2026-01-12T04:30Z",end="2026-01-12T05:00Z")
        ))
        conflict, adjacent, offset = [x["result"] for x in result["results"]]
        self.assertEqual(conflict["start_utc"],"2026-01-12T04:45:00Z")
        self.assertEqual(conflict["status"],"conflict")
        self.assertEqual(conflict["conflicts"][0]["title"],"Mock design review")
        self.assertEqual(adjacent["status"],"preview_only")
        self.assertEqual(adjacent["conflicts"],[])
        self.assertFalse(adjacent["created"])
        self.assertEqual(offset["events"][0]["start_utc"],"2026-01-12T04:30:00Z")

    def test_validation_precedes_any_tool_or_fixture_load(self):
        invalid=plan(step("ok","time.get"),step("bad","mail.send",to="a@example.invalid"))
        with patch("agentic_workflows.workflow.packaged", side_effect=AssertionError("must not load fixtures")):
            with self.assertRaisesRegex(WorkflowError,"Unsupported tool"):
                execute(invalid)
            with self.assertRaisesRegex(WorkflowError,"Live providers"):
                execute(plan(step("clock","time.get")),provider="live")

    def test_invalid_input_stops_before_execution(self):
        bad=[
            plan(step("x","calendar.search",start="2026-01-12",end="2026-01-12T12:00")),
            plan(step("x","calendar.search",start="2026-01-12T12:00",end="2026-01-12T10:00")),
            plan(step("x","calendar.search",start="2026-01-12T10:00",end="2026-01-12T11:00",extra="x")),
            plan(step("x","mail.plan_draft",to="real@example.com",subject="abc",body="xyz")),
            plan(step("x","time.get"),step("x","time.get")),
            plan(step("x","kv.get",key=3)),
            {"version":True,"goal":"Invalid","steps":[step("x","time.get")]},
            {"version":1,"goal":"Invalid","steps":[]}
        ]
        for value in bad:
            with self.subTest(plan=value),self.assertRaises(WorkflowError):
                validate(value)
        for raw in ('{"version":1,"version":2}', '{"x":NaN}', '[null,', "x"*140000):
            with self.subTest(raw=raw[:40]),self.assertRaises(WorkflowError):
                parse_json(raw)

    def test_preview_does_not_mutate_fixture(self):
        result = execute(plan(step("set","kv.plan_set",key="project:state",value="changed"),
                              step("get","kv.get",key="project:state"),
                              step("delete","kv.plan_delete",key="project:state"),
                              step("get2","kv.get",key="project:state")))
        self.assertEqual(result["results"][1]["result"]["value"],"draft")
        self.assertEqual(result["results"][3]["result"]["value"],"draft")

    def test_cli_entrypoints_without_credentials(self):
        def call(*args):
            return subprocess.run([sys.executable,"-m","agentic_workflows",*args],
                                  capture_output=True,text=True,check=False,timeout=20)
        self.assertEqual(call("demo").returncode,0)
        result=call("calendar","--start","2026-01-12T10:00","--end","2026-01-12T11:00")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["results"][0]["result"]["start_utc"],"2026-01-12T04:30:00Z")
        blocked=call("--provider","live","demo")
        self.assertEqual(blocked.returncode,2)
        self.assertIn("not enabled",blocked.stderr)
        self.assertEqual(blocked.stdout,"")
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"plan.json"
            raw=json.dumps(plan(step("clock","time.get")))
            path.write_text(raw,encoding="utf-8")
            self.assertEqual(call("validate",str(path)).returncode,0)
            self.assertEqual(call("run",str(path)).returncode,0)
            self.assertEqual(path.read_text(encoding="utf-8"),raw)
            path.write_text('{"version":1,"goal":"oops","steps":[]}',encoding="utf-8")
            self.assertEqual(call("run",str(path)).returncode,2)

    def test_legacy_provider_scripts_fail_closed_without_opt_in(self):
        root=Path(__file__).resolve().parents[1]
        env=dict(os.environ)
        env.pop("AI_AGENTIC_ENABLE_LIVE",None)
        entries=[
            "multi_tool_agent/agent.py","multi_tool_agent/ADK_Multi_Agent/agent.py",
            "multi_tool_agent/ADK_Multi_Agent/Redis/agent.py",
            "multi_tool_agent/ADK_Multi_Agent/calendar/agent.py",
            "multi_tool_agent/ADK_Multi_Agent/calendar/Untitled-1.py",
            "multi_tool_agent/ADK_Multi_Agent/Gcalendar_langchchain server/main.py",
            "multi_tool_agent/ADK_Multi_Agent/gi.py","multi_tool_agent/ADK_Multi_Agent/yfinance/agent.py",
            "GoogleFinance/test.py","ClaudeClient/main.py",
            "YahooFinance_LLM_Agents/yfTools.py","YahooFinance_LLM_Agents/test_yfinance.py"
        ]
        for entry in entries:
            with self.subTest(entry=entry):
                r=subprocess.run([sys.executable,str(root/entry)],capture_output=True,text=True,
                                 check=False,timeout=20,env=env)
                self.assertNotEqual(r.returncode,0)
                self.assertIn("Legacy live prototype disabled",r.stderr)

    def test_legacy_yahoo_direct_path_requires_explicit_opt_in(self):
        root=Path(__file__).resolve().parents[1]
        env=dict(os.environ)
        env.pop("AI_AGENTIC_ENABLE_LIVE",None)
        result=subprocess.run([sys.executable,str(root/"YahooFinance_LLM_Agents"/"main.py")],
                              capture_output=True,text=True,check=False,timeout=20,env=env)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("Live Yahoo Finance prototype disabled",result.stderr)


if __name__=="__main__":
    unittest.main()
