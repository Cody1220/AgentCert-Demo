"""Live integration smoke via Evaluation.start, keep test reports separate."""
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from course_demo.server import Evaluation, DEFAULT_GATEWAY, DIRECTORY, evaluation_plan


def smoke(level, gap, depth):
    report = Path("outputs/native-validation") / f"L{level}-{gap}-{depth}.json"
    settings = SimpleNamespace(gateway=DEFAULT_GATEWAY,model_url="https://api.deepseek.com",
        model="deepseek-v4-flash",report=report,employees=DIRECTORY/".employees")
    runtime = Path(tempfile.mkdtemp(prefix="agentcert-validate-"))
    ev = Evaluation(settings,runtime)
    target = ev.catalog.available()[f"native-market-research-l{level}"]
    assert ev.start(evaluation_plan(dict(gap=gap,depth=depth)),target)
    last = ""
    while True:
        state = json.loads(ev.snapshot())
        if state["stage"]!=last:
            last=state["stage"]
            print(level,last,flush=True)
        if state["status"]!="running":
            break
        time.sleep(1)
    if state["status"]!="complete":
        raise RuntimeError(state.get("error"))
    assert sum(len(r["checks"]) for r in state["results"])==42
    assert all(r["native"] for r in state["results"] if r.get("workflow"))
    assert any(r.get("examiner") for r in state["results"])
    assert state["supervision"]["status"]=="complete"
    print(report,state["run_id"],flush=True)


if __name__=="__main__":
    smoke(int(sys.argv[1]),sys.argv[2]=="gap",sys.argv[3])
