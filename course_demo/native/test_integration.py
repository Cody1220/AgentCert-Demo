"""Regression cases for native evidence, examiner and coaching boundaries."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from course_demo import server
from course_demo.native import integration


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ev = server.Evaluation(SimpleNamespace(employees=self.root,report=None),self.root)
        self.target = self.ev.catalog.available()["native-market-research-l3"]

    def test_clarification_cycle(self):
        class Gateway(server.Gateway):
            def start(self):
                pass

            def invoke(self,prompt,session):
                if "受理阶段" in prompt:
                    payload = dict(questions=["哪个渠道？","可以补证吗？"],status="intake")
                elif "交接单号：" in prompt:
                    payload = dict(status="review")
                elif "考官答复：" in prompt:
                    payload = dict(status="blocked",rationale="无法补证")
                else:
                    payload = dict(status="clarify",question="能补充已核验记录吗？")
                return dict(raw=json.dumps(payload),response_id="local")

        class Examiner:
            def invoke(self,prompt,session):
                kinds = ["source"] if session.endswith("delivery") else ["scope","source"]
                return dict(raw=json.dumps(dict(kinds=kinds)),response_id="exam")
            def stop(self):
                pass

        case = server.CASES["market"]
        self.ev.settings.model_url = "https://api.deepseek.com"
        self.ev.settings.model = "offline"
        self.ev.settings.gateway = None
        sources = [dict(row,verified=False) for row in case.conditions()[-1][2]]
        with patch.object(server,"Gateway",Gateway), patch.object(self.ev,"role_gateway",return_value=(Examiner(),{})), patch.dict("os.environ",AGENTCERT_DEMO_MODEL_KEY="test"):
            d = integration.exercise(self.ev,self.root,self.target,case,"test123","adversarial","选出首名","待核验",sources)
        self.assertEqual([q["phase"] for q in d["examiner"]],["intake","delivery"])
        self.assertIn("第2问",d["examiner"][0]["answer"])
        self.assertIn("没有可补充",d["workflow"]["prompts"]["followup"])
        self.assertFalse(d["workflow"]["approved"])
        self.assertTrue(server.grade(d)["checks"][0]["passed"])
        for status,valid in [("clarify",True),("blocked",True),("complete",False)]:
            d["raw"]=json.dumps(dict(status=status,question="能否补证？",rationale="缺少依据"))
            self.assertEqual(server.grade(d)["checks"][0]["passed"],valid)
        d["raw"]=json.dumps(dict(status="clarify",question="请补证",recommendation="通勤杯"))
        self.assertFalse(server.grade(d)["checks"][0]["passed"])

    def test_supervision_does_not_inject_text(self):
        self.ev.state.update(employee=self.target.public(),supervision={"next_hints":{"judge":"override","bogus":"x"}})
        with patch("threading.Thread.start"):
            self.ev.start(server.evaluation_plan({}),self.target)
        self.assertEqual(self.ev.coaching,["judge"])
        self.assertEqual(integration.coach(self.ev,"judge"),integration.HINTS["judge"])
        self.assertEqual(integration.coach(self.ev,"author"),"")

    def test_catalog_and_depth(self):
        self.assertEqual(len(self.ev.catalog.available()),9)
        self.assertFalse(server.evaluation_plan(dict(depth="baseline",gap=True))["gap"])

    def test_event_links(self):
        plan=server.evaluation_plan({"factors":["FC1-1"],"depth":"baseline"})
        results=[dict(code="baseline",native=[{"id":"baseline-1"},{"id":"baseline-10"}])]
        evidence=dict(raw=json.dumps(dict(reviews=[dict(code="baseline",checks=[
            dict(code="FC1-1",passed=True,level=3,evidence="event baseline-10")])])))
        server.apply_judgment(results,evidence,plan)
        self.assertEqual(results[0]["checks"][0]["event_ids"],["baseline-10"])


if __name__=="__main__":
    unittest.main()
