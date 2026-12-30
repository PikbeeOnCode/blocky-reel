"""Actor identity, look-at position and talking-mouth visibility.   python tests/phase0.py   (needs Blender)"""
import os, sys, json, math, subprocess, tempfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S=os.path.join(ROOT,".agents","skills","blocky-reel","scripts"); sys.path.insert(0,S); sys.dont_write_bytecode=True
import reel
reel.envelope=lambda p:[1.0]*48
fails=[]
def check(ok,name): print(("PASS " if ok else "FAIL ")+name); ok or fails.append(name)

two=[{"who":"boy","at":[-2,0]},{"who":"boy","at":[2,0]}]
check(reel.actor_ids(two)==["boy#1","boy#2"],"duplicate models get stable ids")
check(reel.find_actor(two,"boy") is None,"ambiguous model name matches nobody")
check(reel.find_actor(two,"boy#2")==1,"numbered id resolves")
check(reel.find_actor([{"who":"krish","id":"k1","at":[0,0]}],"krish")==0,"single model still resolves by name")
def scene(t,speaker):
    sh={"set":"home","_dur":4.0,"_models":["krish"],"_lines":[(0,4,"x",{"speaker":speaker})],
        "actors":[{"who":"krish","id":"a","at":[-2,0]},{"who":"krish","id":"b","at":[2,0],"to":[-6,0]}]}
    return reel.build(sh,t)
m=scene(1.0,"b")[0].models
check(m[0]["talk"]==0 and m[1]["talk"]>0,"only the speaking instance talks")
check(set(scene(1.0,"b")[2])=={"a","b"},"badge anchors stay separate")
early,late=scene(0.5,"b")[0].models[0]["head"][1],scene(3.5,"b")[0].models[0]["head"][1]
check(early>0.1 and late<-0.1,f"listener follows the moving speaker (yaw {early:.2f} -> {late:.2f})")

# Blender: visibility of every face object for every character, mood and mouth state
moods=["neutral","happy","sad","shock","angry","cry"]; frames=[]
for who,mouth in (("krish",(-.715,4.3)),("putali",(-.71,3.31)),("priya",(-.68,4.52))):
    for mood in moods:
        for talk in (1.0,0.0,1.0):
            frames.append({"models":[{"who":who,"pos":[x,0,0],"yaw":0,"scale":1,"joints":{},"head":[0,0],"mood":mood,"talk":talk if x<0 else 0.0,"mouth":mouth} for x in(-3,3)],
                           "boxes":[],"quads":[],"cam":{"pos":[0,5,20],"look":[0,4,0],"fov":38},"time":"day","sky":[[0,0,0],[0,0,0]],"out":"-"})
src=open(os.path.join(S,"blender_scene.py"),encoding="utf-8").read()
probe='''
    want_face={"shock":"surprised"}
    seen={}
    for a in fr["models"]:
        k=(a["who"],seen.get(a["who"],0)); seen[a["who"]]=k[1]+1
        p=cast[k][0]; mood=want_face.get(a["mood"],a["mood"])
        if "face_"+mood not in p: mood="sad" if mood=="cry" else "neutral"
        on=a["talk"]>=TALK_MIN
        assert mouths[k].hide_render==(not on), ("talk mouth",k,a["mood"],on)
        for name,g in p.items():
            if not name.startswith("face_"): continue
            for c in g.children_recursive:
                want=name!="face_"+mood or (on and still_mouth(c))
                assert c.hide_render==want, (k,a["mood"],name,c.name,on)
        shown=[c for c in p["face_"+mood].children_recursive if not c.hide_render]
        assert len(shown)>=4, ("eyes or brows missing",k,mood)
        assert any(still_mouth(c) for c in p["face_"+mood].children_recursive), ("no still mouth found",k,mood)
    assert all(o.hide_render for key,o in mouths.items() if key[0] not in seen), "mouth left over from another character"
    print("CHECKED",flush=True)'''
call="    sc.render.filepath=fr[\"out\"]; bpy.ops.render.render(write_still=True)"
assert call in src
with tempfile.TemporaryDirectory() as tmp:
    script=os.path.join(tmp,"v.py"); open(script,"w",encoding="utf-8").write(src.replace(call,probe))
    job=os.path.join(tmp,"job.json")
    json.dump({"model_dir":os.path.join(S,"..","assets","models"),"w":8,"h":8,"engine":"CYCLES","frames":frames},open(job,"w"))
    r=subprocess.run([reel.find_blender(),"-b","--factory-startup","--python-exit-code","1","-P",script,"--",job],capture_output=True,text=True,errors="ignore")
    n=r.stdout.count("CHECKED")
    check(r.returncode==0 and n==len(frames),f"face visibility: {n}/{len(frames)} states, two instances each")
    if r.returncode: print("\n".join((r.stdout+r.stderr).splitlines()[-6:]))
sys.exit(bool(fails))
