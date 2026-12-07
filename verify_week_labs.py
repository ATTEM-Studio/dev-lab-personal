"""Run all 144 offline weekly code checkpoints and validate course binding."""
import importlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
TRACKS=("web","auto","ops","cafe","professional","ai")

for track in TRACKS:
    filename="weeks.json" if track=="cafe" else track+".json"
    document=json.loads((ROOT/filename).read_text(encoding="utf-8"))
    weeks=document if isinstance(document,list) else document["weeks"]
    assert len(weeks)==24
    if track not in ("web","professional"):
        module=importlib.import_module("week_labs."+track)
    for n,week in enumerate(weeks,1):
        lab=week["lesson"]["lab"]
        assert lab["code"] and lab["source"] and lab["expected"]
        if track in ("web","professional"):
            command=["node", "week_labs/web.js",str(n)] if track=="web" else ["java","week_labs/Professional.java",str(n)]
            result=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=45)
            assert result.returncode==0,(track,n,result.stderr)
            assert lab["expected"] in result.stdout,(track,n,result.stdout)
        else:
            getattr(module,f"w{n:02d}")()
print("PASS · 144 runnable weekly checkpoints across six courses")
