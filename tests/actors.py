"""Actor ids and references: speakers, badges, camera.   python tests/actors.py   (no Blender or audio needed)"""
import json, os, sys, tempfile
import _cli
reel=_cli.reel
reel.duration=lambda p: 1.0; reel.envelope=lambda p: [1.0]*48

fails=[]
def check(ok,name): print(("PASS " if ok else "FAIL ")+name); ok or fails.append(name)

def shot(actors,speaker="narrator",over=None,camera="medium"):
    sh={"set":"home","camera":camera,"actors":actors,"lines":[{"audio":"a.mp3","speaker":speaker}]}
    if over: sh["badges"]=[{"over":over,"number":1}]
    return sh

def load(*shots):
    """(cfg, None) if reel.load accepts the shots, else (None, its error message)."""
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp,"a.mp3"),"w").close()
        p=os.path.join(tmp,"s.json")
        with open(p,"w") as f: json.dump({"shots":list(shots)},f)
        try: return reel.load(p)[0],None
        except SystemExit as e: return None,str(e)

def talking(sh): return [m["talk"]>0 for m in reel.build(dict(sh,_models=["krish"]),0.5)[0].models]

def rejected(sh,name,*words):
    _,err=load(shot([{"who":"krish","at":[0,0]}]),sh)          # the bad shot is shot 2
    check(err is not None and all(w in err for w in ("shot 2",)+words),f"{name}: {(err or 'accepted').splitlines()[-1]}")

one=[{"who":"krish","at":[0,0]}]
two=[{"who":"krish","at":[-2,0]},{"who":"krish","at":[2,0]}]
ids=[{"who":"krish","id":"left","at":[-2,0]},{"who":"krish","id":"right","at":[2,0]}]

cfg,err=load(shot(one,"krish","krish","close:krish"))
check(cfg is not None and talking(cfg["shots"][0])==[True],"unique name works for speaker, badge and camera")
cfg,err=load(shot(two))
check(cfg is not None and reel.actor_ids(two)==["krish#1","krish#2"],"duplicate names load with automatic ids")
cfg,err=load(shot(two,"krish#2","krish#1","close:krish#2"))
check(cfg is not None and talking(cfg["shots"][0])==[False,True],"automatic id picks one duplicate")
cfg,err=load(shot(ids,"right","left","close:right"))
check(cfg is not None and talking(cfg["shots"][0])==[False,True],"explicit ids pick one duplicate")
cfg,err=load(shot(one),{"set":"home","actors":one,"lines":[{"audio":"a.mp3"}]})
check(cfg is not None,"a line without a speaker key is still allowed")

rejected(shot(one,"priya"),"missing speaker","line 1 speaker","'priya'","no actor")
rejected(shot(one,""),"empty speaker","line 1 speaker","no actor")
rejected(shot(two,"krish"),"ambiguous speaker","'krish'","ambiguous","krish#1, krish#2")
rejected(shot(ids,"krish"),"ambiguous speaker with explicit ids","ambiguous","left, right")
rejected(shot(two,over="krish"),"ambiguous badge target","badge 1 over","ambiguous","krish#1, krish#2")
rejected(shot(one,over="priya"),"missing badge target","badge 1 over","'priya'")
bad=shot(one); bad["badges"]=[{"number":1}]
rejected(bad,"badge without over","badge 1 over is missing")
rejected(shot(two,camera="close:krish"),"ambiguous camera","camera","ambiguous")
rejected(shot([{"who":"krish","id":"x","at":[-2,0]},{"who":"priya","id":"x","at":[2,0]}]),"repeated id","same id 'x'")
rejected(shot([{"at":[0,0]}]),"actor without who","needs \"who\"")

direct={"set":"home","_dur":1.0,"_lines":[(0,1,"x",{"speaker":"krish"})],"actors":two,"lines":[{"speaker":"krish"}]}
try: reel.build(direct,0.5); check(False,"build() rejects an ambiguous speaker")
except ValueError as e: check("ambiguous" in str(e),f"build() rejects an ambiguous speaker: {e}")
sys.exit(bool(fails))
