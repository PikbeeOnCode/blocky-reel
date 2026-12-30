"""Print every caption with its time next to the speech found in the audio, and check the rules.
   python tests/captions.py episode/shots_1to5.json"""
import os, sys
import _cli
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
reel=_cli.reel
cfg,_=_cli.load(sys.argv,__doc__); bad=[]
for n,sh in enumerate(cfg["shots"],1):
    for start,dur,path,ln in sh["_lines"]:
        seg=reel.speech(path); plan=reel.caption_plan(ln.get("text",""),seg)
        print(f"shot {n} {ln['audio']}: speech "+" ".join(f"{a:.2f}-{b:.2f}" for a,b in seg))
        for x,y,p in plan: print(f"    {x:.2f}-{y:.2f}  {p}")
        if " ".join(p for _,_,p in plan).split()!=ln.get("text","").split(): bad.append(f"{ln['audio']}: words changed")
        if plan and plan[-1][1]>seg[-1][1]+0.2: bad.append(f"{ln['audio']}: stays after speech")
        if any(plan[i][1]>plan[i+1][0]+1e-6 for i in range(len(plan)-1)): bad.append(f"{ln['audio']}: captions overlap")
print("CAPTION CHECK:", "FAIL "+"; ".join(bad) if bad else "PASS"); sys.exit(bool(bad))
