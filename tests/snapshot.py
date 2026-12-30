"""Pose/box snapshot test. No Blender, ffmpeg run or audio needed.
   python tests/snapshot.py            compare with tests/snapshots/
   python tests/snapshot.py --update   save a new baseline (only when a change is intended)"""
import os, sys, json, glob, hashlib
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL=os.path.join(ROOT,".agents","skills","blocky-reel"); sys.path.insert(0,os.path.join(SKILL,"scripts")); sys.dont_write_bytecode=True
import reel
# fixed stand-ins so results do not depend on audio files or the ffmpeg version
reel.duration=lambda path: 2.0
reel.envelope=lambda path: [((i*7)%10)/10 for i in range(48)]
real_exists=os.path.exists
reel.os.path.exists=lambda p: True if p.endswith(".mp3") else real_exists(p)

def clean(v):
    if isinstance(v,float): return round(v,3)+0.0
    if isinstance(v,dict): return {k:clean(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [clean(x) for x in v]
    return v
def digest(v): return hashlib.sha1(json.dumps(clean(v),sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:12]

def snapshot(path):
    cfg,_=reel.load(path); out={}
    mdir=os.path.join(SKILL,"assets","models")
    for n,sh in enumerate(cfg["shots"],1):
        models=[w for w in reel.Wd.MODELS if real_exists(os.path.join(mdir,w+".blend"))]
        for mode,use in (("boxes",[]),("models",models)):
            s=dict(sh,_models=use); last=s["_dur"]-1/reel.FPS
            times=sorted({0.0,0.2,round(last,3)}|{round(last*k,3) for k in(.25,.5,.75)}|{round(l[0]+0.5,3) for l in s["_lines"]})
            for t in times:
                sc,_,anchors,cur,tm,cam=reel.build(s,t)
                out[f"shot{n}/{mode}/t={t}"]={"models":clean(sc.models),"boxes":f"{len(sc.boxes)}:{digest(sc.boxes)}","quads":f"{len(sc.quads)}:{digest(sc.quads)}",
                    "camera":clean(cam),"time":tm,"badge_anchors":clean(anchors),"line":cur and [cur[3]["audio"],round(cur[0],3),cur[3].get("text",""),cur[3].get("speaker")]}
        out[f"shot{n}/timing"]={"seconds":sh["_dur"],"lines":[[l[3]["audio"],round(l[0],3)] for l in sh["_lines"]],"badges":sh.get("badges",[])}
    return out

update="--update" in sys.argv; failed=0
for path in sorted(glob.glob(os.path.join(ROOT,"episode","*.json"))+glob.glob(os.path.join(ROOT,"tests","fixtures","*.json"))):
    name=os.path.basename(path); base=os.path.join(ROOT,"tests","snapshots",name)
    now=json.loads(json.dumps(snapshot(path),ensure_ascii=False))
    if update or not real_exists(base):
        if not update: print(f"{name}: NO BASELINE (run with --update)"); failed+=1; continue
        os.makedirs(os.path.dirname(base),exist_ok=True)
        json.dump(now,open(base,"w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"),sort_keys=True); print(f"{name}: saved {len(now)} entries"); continue
    old=json.load(open(base,encoding="utf-8"))
    diff=[f"{k}: "+(", ".join(f for f in set(old.get(k,{}))|set(now.get(k,{})) if old.get(k,{}).get(f)!=now.get(k,{}).get(f))) for k in sorted(set(old)|set(now)) if old.get(k)!=now.get(k)]
    print(f"{name}: {'PASS' if not diff else 'FAIL'} ({len(now)} entries, {len(diff)} differ)"); print("\n".join("  "+d for d in diff[:10])); failed+=bool(diff)
sys.exit(1 if failed else 0)
