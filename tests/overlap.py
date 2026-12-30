"""How deep do one model's arms go into another actor (arms, body, held drawing)? No Blender needed.
   python tests/overlap.py episode/shots_1to5.json"""
import os, sys, math
import _cli
reel=_cli.reel
from engine import rot
#        shoulder(x,y)  hand(x,y)   arm half(w,d)  body boxes (centre_y, half sizes)
GEO={"krish": ((1.02,3.75),(1.43,2.03),(.43,.45),[(3.02,(1.02,.99,.54))]),
     "putali":((.72,2.85),(1.01,1.43),(.31,.33),[(2.55,(.70,.38,.42)),(1.30,(.81,.58,.49))]),
     "priya": ((.78,3.95),(1.08,2.18),(.35,.38),[(3.50,(.75,.62,.42))])}
def parts(m,prop):
    sh,hand,hw,body=GEO[m["who"]]; out=[]
    def world(p): q=rot((p[0]*m["scale"],p[1]*m["scale"],p[2]*m["scale"]),ry=m["yaw"]); return tuple(q[i]+m["pos"][i] for i in range(3))
    for side,sg in (("L",1),("R",-1)):
        rx,rz=m["joints"]["arm_"+side]; dy=hand[1]-sh[1]-.24
        def f(u,v,w,sg=sg,rx=rx,rz=rz,dy=dy):          # u,v,w in 0..1 inside the arm box
            q=rot((sg*(hand[0]-sh[0])*v+(u-.5)*2*hw[0], .15+(dy-.15)*v, (w-.5)*2*hw[1]),rx,0,rz)
            return world((sg*sh[0]+q[0],sh[1]+q[1],q[2]))
        out.append(("arm_"+side,f))
    for i,(cy,h) in enumerate(body):
        out.append((f"body{i}",lambda u,v,w,cy=cy,h=h: world(((u-.5)*2*h[0],cy+(v-.5)*2*h[1],(w-.5)*2*h[2]))))
    if prop=="drawing":                                  # drawn by world.py in box units (scale .58)
        out.append(("drawing",lambda u,v,w: tuple(a+b for a,b in zip(rot(((u-.5)*1.1,(2.9+(v-.5)*1.5)*.58,1.75*.58),ry=m["yaw"]),(m["pos"][0],m["pos"][1],m["pos"][2])))))
    return out
def inside(p,f):
    o=f(0,0,0); ax=[tuple(a-b for a,b in zip(f(*e),o)) for e in((1,0,0),(0,1,0),(0,0,1))]
    d=tuple(a-b for a,b in zip(p,o)); depth=9
    for a in ax:
        n=math.sqrt(sum(x*x for x in a))
        if n<1e-6: return 0
        t=sum(x*y for x,y in zip(d,a))/n
        if t<0 or t>n: return 0
        depth=min(depth,t,n-t)
    return depth
def screen_gap(sc,cam):
    """Smallest horizontal gap in output pixels between the drawn arms of two different actors (negative = overlapping)."""
    boxes=[]
    for m in sc.models:
        for n,f in parts(m,None):
            if not n.startswith("arm"): continue
            q=[cam.proj(cam.view(f(i,j,k))) for i in(0,1) for j in(0,1) for k in(0,1)]
            boxes.append((m["who"],[min(x for x,y in q)/1.5,min(y for x,y in q)/1.5,max(x for x,y in q)/1.5,max(y for x,y in q)/1.5]))
    gaps=[max(a[0],b[0])-min(a[2],b[2]) for i,(wa,a) in enumerate(boxes) for wb,b in boxes[i+1:] if wa!=wb and min(a[3],b[3])>max(a[1],b[1])]
    return min(gaps) if gaps else 999
cfg,_=_cli.load(sys.argv,__doc__); worst_all=0
for n,sh in enumerate(cfg["shots"],1):
    sh=dict(sh,_models=list(reel.Wd.MODELS)); worst={}
    props={a["who"]:a.get("prop") for a in sh.get("actors",[])}; gap=999
    for f in range(0,int(round(sh["_dur"]*reel.FPS)),2):
        sc,cam=reel.build(sh,f/reel.FPS)[:2]; gap=min(gap,screen_gap(sc,cam))
        for a in sc.models:
            for b in sc.models:
                if a is b: continue
                bp=parts(b,props.get(b["who"]))
                for an,af in parts(a,None):
                    if not an.startswith("arm"): continue
                    pts=[af(i/6,j/10,k/4) for i in range(7) for j in range(11) for k in range(5)]
                    for bn,bf in bp:
                        d=max(inside(p,bf) for p in pts)
                        key=f"{a['who']}.{an} in {b['who']}.{bn}"
                        if d>worst.get(key,0): worst[key]=d
    bad={k:v for k,v in worst.items() if v>0.04}; worst_all=max([worst_all]+list(bad.values()))
    print(f"shot {n}: "+("clear" if not bad else "; ".join(f"{k} {v:.2f}" for k,v in sorted(bad.items(),key=lambda x:-x[1])[:4]))+f" | smallest on-screen arm gap {gap:.0f}px")
