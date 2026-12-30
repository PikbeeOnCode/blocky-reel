"""Normalized actor state and Phase 0.1 compatibility checks."""
import math, os, sys

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS=os.path.join(ROOT,".agents","skills","blocky-reel","scripts")
sys.path.insert(0,SCRIPTS)
import anim, engine, world

fails=[]
def check(ok,label):
    print(("PASS " if ok else "FAIL ")+label)
    if not ok: fails.append(label)

walk=anim.resolve_actor_state({"who":"krish","at":[-2,1],"to":[2,3],"pose":"walk","yaw":30},0.5,1.0)
check(walk.who=="krish" and walk.root.pos== (0.0,0,2.0) and walk.root.yaw==math.radians(30),"root movement and yaw resolve from legacy shot fields")
check(walk.locomotion.type=="walk" and walk.locomotion.phase==3.5,"walk pose resolves to locomotion and phase")
check(walk.legs["L"].hip[0]==-walk.legs["R"].hip[0] and walk.legs["L"].knee is None,"current leg angles resolve and future knees stay unset")
check(walk.arms["L"].elbow is None and walk.face.eyes in ("open","closed"),"future elbows stay unset and face state is normalized")

sit=anim.resolve_actor_state({"who":"priya","at":[1,0],"pose":"sit","mood":"sad","prop":"phone"},0.3,1.0,talk=0.5,speaking=True)
check(sit.locomotion.type=="sit" and sit.face.expression=="sad" and sit.face.mouth==0.5,"sit, expression and mouth values resolve")
check(sit.head.pitch==0.265 and len(sit.props)==1 and sit.props[0].id=="phone","head pitch and prop id resolve")

def scene_for_legacy():
    sc=engine.Scene()
    world.character(sc,"krish",(0,0,0),math.radians(15),"wave","happy",0.27,0.6,math.radians(-8),None,True,0.2)
    return sc

def scene_for_state():
    sc=engine.Scene()
    st=anim.resolve_actor_state({"who":"krish","at":[0,0],"yaw":15,"head":-8,"pose":"wave","mood":"happy"},
        0.27,1.0,talk=0.6,speaking=True,look=0.2,pos=(0,0,0))
    world.character(sc,"krish",(0,0,0),state=st)
    return sc

legacy=scene_for_legacy(); resolved=scene_for_state()
check(legacy.boxes==resolved.boxes and legacy.quads==resolved.quads and legacy.models==resolved.models,
      "legacy character arguments and explicit ActorState draw identical geometry")
sys.exit(bool(fails))
