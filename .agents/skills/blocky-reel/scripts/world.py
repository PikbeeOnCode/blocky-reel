"""Our own characters, faces, poses and sets. Add new ones here."""
import math, random
from engine import rot, add, sub

def circle(cx,cy,rx,ry,n=20): return [(cx+rx*math.cos(2*math.pi*i/n),cy+ry*math.sin(2*math.pi*i/n)) for i in range(n)]
INK=(35,25,25); WHITE=(255,255,255)

CAST={
 "krish": dict(scale=1.0, skin=(244,196,140), top=(130,220,45), pants=(32,32,38), shoes=(20,20,22), hat="alien", hair=(30,24,24)),
 "putali":dict(scale=0.58,skin=(246,200,150), top=(245,120,170), pants=(246,200,150), shoes=(215,40,50), hat="pigtails", hair=(30,22,22)),
 "priya": dict(scale=0.95,skin=(240,190,140), top=(130,28,50), pants=(50,90,160), shoes=(245,245,245), hat="long", hair=(28,20,20)),
 "boy":   dict(scale=0.95,skin=(215,160,110), top=(40,110,190), pants=(70,70,80), shoes=(25,25,25), hat="topi", hair=(25,20,20)),
}

def face(mood,blink,talk):
    d=[]
    for x in (0.3,0.7):
        if blink or mood=="happy":
            d.append(("line",[(x-.09,.54),(x,.58 if mood=="happy" else .54),(x+.09,.54)],INK))
        else:
            big=1.3 if mood=="shock" else 1.0
            d+=[("poly",circle(x,.54,.095*big,.11*big),WHITE),("poly",circle(x,.53,.06,.08),INK),("poly",circle(x+.02,.57,.022,.025),WHITE)]
    lift={"sad":(-.05,.05),"angry":(.06,-.05),"shock":(.07,.07)}.get(mood,(0,0))   # outer, inner
    d+=[("line",[(.2,.72+lift[0]),(.4,.72+lift[1])],INK),("line",[(.6,.72+lift[1]),(.8,.72+lift[0])],INK)]
    if mood in("shock",) or talk: d.append(("poly",circle(.5,.24,.08,.09 if mood=="shock" else .06),(120,35,35)))
    elif mood in("sad","angry","cry"): d.append(("line",[(.36,.2),(.5,.28),(.64,.2)],INK))
    elif mood=="happy": d.append(("poly",[(.32,.32),(.68,.32),(.6,.19),(.5,.15),(.4,.19)],(120,35,35)))
    else: d.append(("line",[(.38,.27),(.5,.23),(.62,.27)],INK))
    if mood=="cry":
        for x in (.27,.73): d.append(("poly",[(x-.04,.42),(x+.04,.42),(x+.05,.14),(x,.1),(x-.05,.14)],(90,180,255)))
    return d

# real Blender models: size in the scene, badge height, hip height (for sitting)
MODELS={"krish":dict(scale=1.0,top=7.7,hip=2.05,mouth=(-.715,4.3)),"putali":dict(scale=0.82,top=5.0,hip=1.3,mouth=(-.71,3.31)),"priya":dict(scale=1.0,top=6.8,hip=2.6,mouth=(-.68,4.52))}

HANDS={"krish":((1.02,3.75),(1.43,2.03)),"putali":((.72,2.85),(1.01,1.43)),"priya":((.78,3.95),(1.08,2.18))}

def character(scene,name,pos,yaw=0,pose="idle",mood="neutral",t=0.0,talk=0.0,head=0.0,prop=None,speaking=False,look=0.0):
    c=CAST[name]; s=c["scale"]
    swing=math.sin(t*7)*0.6 if pose=="walk" else 0
    bob=abs(math.sin(t*7))*0.08 if pose in("walk","dance") else math.sin(t*2)*0.015
    k=min(1,t/0.45); k=k*k*(3-2*k)                      # ease into the pose
    if mood=="shock" and t<0.4: bob+=math.sin(t/0.4*math.pi)*0.3
    if mood=="happy" and pose in("idle","wave","hug"): bob+=abs(math.sin(t*5))*0.07
    sit=pose=="sit"; drop=-1.35 if sit else 0
    real=name in scene.use_models
    if real:                                            # pose angles for the .blend model
        m=MODELS[name]; drop=-(m["hip"]-0.6)*m["scale"]/s if sit else 0
    def world(p): return add(rot((p[0]*s,p[1]*s,p[2]*s),ry=yaw),pos)
    def part(pivot,rx=0,rz=0,ry=0):
        return lambda p: world(add(rot(sub(p,pivot),rx,ry,rz),(pivot[0],pivot[1]+bob+drop,pivot[2])))
    body=part((0,2,0))
    scene.quad([(pos[0]+1.7*s*math.cos(i*math.pi/10),.03,pos[2]-1.1*s*math.sin(i*math.pi/10)) for i in range(20)],(78,70,70),0.5)
    joints={}; hands={}
    phone_side=("L" if pos[0]>=0 else "R") if prop=="phone" else None     # one hand, on the side away from the middle
    for side,sg in (("R",-1),("L",1)):
        leg=part((sg*.5,2,0), rx=-1.5 if sit else swing*sg)
        pass
        if not real: scene.box((sg*.5,1.15,0),(.95,1.7,.95),c["pants"],leg)
        if not real: scene.box((sg*.5,.18,.06),(.98,.36,1.1),c["shoes"],leg)
        rx,rz=0,sg*0.06
        if pose=="walk": rx=-swing*sg
        if pose=="point" and sg==1: rx=-1.55
        if pose=="hold": rx=-1.1
        if pose=="hug": rx,rz=-1.4,-sg*.45
        if pose=="wave" and sg==1: rz=2.5+math.sin(t*9)*.3
        if pose=="cry": rx,rz=-2.2,-sg*.35
        if pose=="dance": rz=sg*(1.7+math.sin(t*6+sg)*.8)
        if phone_side and pose in("idle","sit","hold"): rx,rz=(-1.1,sg*0.06) if side==phone_side else (0,sg*0.06)
        if pose!="walk": rx*=k; rz=sg*0.06+(rz-sg*0.06)*k
        if pose in("idle","sit"): rx+=math.sin(t*1.7+sg)*0.05; rz+=sg*math.sin(t*1.3)*0.03
        if speaking and pose in("idle","sit","walk") and sg==1 and not prop: rx+=(-0.6-0.3*math.sin(t*4.5))*k
        arm=part((sg*1.25,3.7,0),rx,rz)
        sh_,hand=HANDS[name] if real else ((1.25,3.7),(1.52,2.2))
        size=m["scale"] if real else s
        off=rot((sg*(hand[0]-sh_[0])*size,(hand[1]-sh_[1])*size,0),rx,0,rz)
        lift=(bob+drop)*s
        hands[side]=add(rot(add((sg*sh_[0]*size,sh_[1]*size+lift,0),off),ry=yaw),pos)
        joints["arm_"+side]=(rx,rz); joints["leg_"+side]=(-1.5 if sit else swing*sg,0)
        if real: continue
        scene.box((sg*1.52,3.15,0),(.82,1.4,.85),c["top"],arm)
        scene.box((sg*1.52,2.2,0),(.72,.5,.75),c["skin"],arm)
    if not real: scene.box((0,3,0),(2.1,2,1.1),c["top"],body)
    if prop=="drawing":
        art=[("poly",circle(.3,.65,.13,.16),(250,190,30)),("poly",[(.5,.15),(.66,.62),(.82,.15)],(220,60,90)),("poly",circle(.66,.72,.09,.11),(244,196,140)),("line",[(.08,.12),(.92,.12)],(50,150,70))]
        scene.box((0,2.9,1.75),(1.9,1.5,.08),WHITE,body,decals={"front":art})
    size=MODELS[name]["scale"] if real else s
    def held(anchor): return lambda p: add(rot(p,ry=yaw),anchor)           # stays upright wherever the hand is
    if prop=="bags":
        for side,col in(("R",(235,90,140)),("L",(250,190,40))):
            tf=held(hands[side])
            scene.box((0,-1.0*size,0),(.95*size,1.05*size,.62*size),col,tf)
            for dx in(-.18,.18): scene.box((dx*size,-.3*size,0),(.07*size,.55*size,.07*size),(60,40,40),tf)
    if prop=="phone": scene.box((0,.36*size,.12*size),(.36*size,.66*size,.09*size),(30,30,40),held(hands[phone_side]))
    hyaw=head+look*k+math.sin(t*0.8+len(name))*0.07
    hpitch=(.3 if mood in("sad","cry") else 0)-talk*0.07
    if real:
        scene.models.append(dict(who=name,pos=(pos[0],(bob+drop)*s,pos[2]),yaw=yaw,scale=m["scale"],joints=joints,head=(hpitch,hyaw),mood=mood,talk=talk,mouth=m["mouth"]))
        return
    hd=part((0,4,0),rx=hpitch,ry=hyaw)
    blink=(t+len(name)*.7)%3.1<0.12
    talking=talk>0.3
    scene.box((0,4.8,0),(1.6,1.6,1.5),c["skin"],hd,decals={"front":face(mood,blink,talking)})
    hat=c["hat"]; hc=c["hair"]
    if hat=="alien":
        g=c["top"]
        scene.box((0,5.82,0),(1.78,.55,1.68),g,hd,decals={"front":[p for x in(.22,.5,.78) for p in(("poly",circle(x,.55,.11,.34),WHITE),("poly",circle(x,.5,.045,.17),INK))]})
        for sg in(-1,1):
            scene.box((sg*.95,5.0,0),(.28,1.5,.7),g,hd)
        scene.box((0,6.3,0),(.1,.5,.1),g,hd); scene.box((0,6.62,0),(.26,.26,.26),(255,230,80),hd)
        scene.box((0,5.5,.79),(1.5,.16,.06),hc,hd)
    else:
        scene.box((0,5.66,-.02),(1.72,.3,1.62),hc,hd)
        scene.box((0,4.9,-.82),(1.72,1.7,.2),hc,hd)
        if hat=="long":
            scene.box((0,3.75,-.8),(1.7,1.0,.2),hc,hd)
            for sg in(-1,1): scene.box((sg*.87,4.7,-.1),(.18,2.1,1.3),hc,hd)
        if hat=="pigtails":
            for sg in(-1,1):
                scene.box((sg*1.1,4.75,-.2),(.45,1.0,.45),hc,hd); scene.box((sg*1.1,5.3,-.2),(.6,.25,.6),(225,30,45),hd)
        if hat=="topi":
            scene.box((0,6.08,0),(1.3,.6,1.3),(130,35,45),hd)
    if name=="putali": scene.box((0,1.9,0),(2.5,.9,1.45),c["top"],body)   # frock

# ---------------- sets ----------------
SKY={"day":((95,165,235),(215,235,250)),"evening":((110,90,160),(250,170,120)),"night":((12,16,45),(40,50,95))}
LIGHT={"day":(1,1,1),"evening":(1.06,.9,.82),"night":(.5,.58,.85),"warm":(1.08,.97,.82)}

def ground(sc,color,z0=-40,z1=30,x=40,layer=0):
    sc.quad([(-x,0,z1),(x,0,z1),(x,0,z0),(-x,0,z0)],color,layer)

def house(sc,x,z,w,h,wall,roof,yaw=0):
    def tf(p): return add(rot(p,ry=yaw),(x,0,z))
    dec=[]
    for row in (.62,.28):
        for col in (.14,.42,.70):
            dec+=[("poly",[(col,row),(col+.18,row),(col+.18,row+.2),(col,row+.2)],(92,52,32)),
                  ("poly",[(col+.025,row+.025),(col+.155,row+.025),(col+.155,row+.175),(col+.025,row+.175)],(255,214,130)),
                  ("line",[(col+.09,row+.02),(col+.09,row+.18)],(92,52,32))]
    sc.box((0,h/2,0),(w,h,5),wall,tf,decals={"front":dec},layer=1)
    sc.box((0,h+.3,.2),(w+.7,.6,5.7),roof,tf)

def flags(sc,y,z):
    cols=[(40,90,200),(245,245,245),(220,40,40),(40,160,80),(245,200,30)]
    for i in range(30):
        x=-9+i*.62; dy=y+((i-15)/15)**2*.9
        sc.box((x,dy,z),(.46,.55,.04),cols[i%5])

def street(sc):
    ground(sc,(150,140,132))
    sc.quad([(-4,.01,30),(4,.01,30),(4,.01,-40),(-4,.01,-40)],(105,102,104))
    for x,z,w,h,col in((-10,-9,7,10,(178,82,55)),(-3,-16,6.5,12,(232,190,120)),(4,-15,6.5,9,(165,70,52)),(10.5,-8,7,11,(110,165,170))):
        house(sc,x,z,w,h,col,(130,45,40))
    for i,(x,h) in enumerate(((-22,22),(-6,28),(11,24),(25,20))):
        sc.quad([(x-13,0,-45-i*.4),(x+13,0,-45-i*.4),(x,h,-45-i*.4)],(150,170,200))
        sc.quad([(x-4.2,h*.68,-44.85-i*.4),(x+4.2,h*.68,-44.85-i*.4),(x,h,-44.85-i*.4)],(250,252,255))
    flags(sc,9,-7)
    for sg in(-1,1): sc.box((sg*4.3,.15,-6),(.5,.3,30),(190,185,175))                     # kerbs
    # tea shop with striped awning and jars
    sc.box((-6.6,2,-5),(3.6,4,2.4),(40,135,140))
    sc.box((-6.6,2.5,-3.75),(2.8,1.8,.15),(70,45,30)); sc.box((-6.6,1.5,-3.6),(3.2,.3,.6),(150,100,60))
    for i,c in enumerate(((220,70,50),(245,190,40),(70,150,80),(60,110,200),(230,120,40))): sc.box((-7.7+i*.55,1.95,-3.55),(.38,.6,.38),c)
    for i in range(8): sc.box((-8.2+i*.46,4.25,-3.5),(.46,.18,1.8),(215,50,45) if i%2 else (245,240,230))
    # pole and wires
    sc.box((5.4,6.5,-5),(.35,13,.35),(95,80,70)); sc.box((5.4,12,-5),(2,.2,.2),(95,80,70))
    for y in(11.2,12.1): sc.box((0,y,-5.1),(30,.045,.045),(30,30,35))
    # water tanks, doors, potted plants and a tree
    for x,y in((-10,10.6),(4,9.6)): sc.box((x,y+1.1,-9),(1.7,2,1.7),(35,35,40)); sc.box((x,y+2.2,-9),(1.2,.25,1.2),(55,55,60))
    for x,z in((-3,-13.4),(4,-12.4)): sc.box((x,1.7,z),(1.8,3.4,.2),(85,50,30))
    for x in(-4.9,4.9):
        for z in(-2,-8): sc.box((x,.55,z),(.8,.8,.8),(170,90,50)); sc.box((x,1.35,z),(1.1,.9,1.1),(65,145,65))
    sc.box((8,2,-3),(.8,4,.8),(105,70,45))
    for dx,dy,s in((0,5.2,3),(-1.1,4.6,1.9),(1.1,4.7,1.8),(0,6.7,1.9)): sc.box((8+dx,dy,-3),(s,s*.8,s),(70,140,65))

def home(sc):
    ground(sc,(150,100,65))
    sc.quad([(-12,0,-6),(12,0,-6),(12,18,-6),(-12,18,-6)],(214,160,110))
    win=[("poly",[(0,0),(1,0),(1,1),(0,1)],(105,62,38)),("poly",[(.08,.08),(.92,.08),(.92,.92),(.08,.92)],(170,215,250)),
         ("line",[(.5,.05),(.5,.95)],(105,62,38)),("line",[(.05,.5),(.95,.5)],(105,62,38))]
    sc.box((-4.2,6,-5.9),(3.6,4,.2),(105,62,38),decals={"front":win})
    sc.box((4,6.8,-5.9),(2.2,2.6,.15),(90,55,35),decals={"front":[("poly",[(.12,.1),(.88,.1),(.88,.9),(.12,.9)],(240,225,190))]})
    sc.quad([(-5,.02,4),(5,.02,4),(5,.02,-3),(-5,.02,-3)],(175,50,55))
    sc.box((4.3,1,-4),(3,2,1.6),(110,68,42)); sc.box((4.3,2.6,-4),(.6,1.1,.6),(230,180,60))
    # bed with blanket and pillow
    sc.box((-3.4,.8,-4),(4.4,1.1,2.6),(120,75,45)); sc.box((-3.1,1.55,-4),(3.8,.45,2.5),(60,120,170)); sc.box((-5,1.95,-4),(.9,.45,1.8),WHITE)
    # shelf with steel pots and books
    sc.box((.4,6.2,-5.6),(3.4,.25,.8),(105,62,38))
    for x,h,c in((-.8,.9,(200,205,212)),(.1,.65,(200,205,212)),(.8,1.1,(180,60,60)),(1.2,1.0,(60,130,90)),(1.6,1.15,(230,170,50))): sc.box((x,6.32+h/2,-5.6),(.35 if h>.95 else .7,h,.5),c)
    # marigold garland
    for i in range(33): sc.box((-6+i*.38,10-abs((i%11)-5)*-.12-.6,-5.8),(.32,.32,.2),(245,150,20) if i%2 else (250,200,30))

    sc.box((0,11.6,-5.6),(26,.6,.9),(105,62,38))                                          # beam
    sc.box((0,9.2,-5.75),(1.3,1.3,.25),(245,240,225)); sc.box((0,9.45,-5.6),(.08,.55,.05),(30,30,35)); sc.box((.2,9.2,-5.6),(.45,.08,.05),(30,30,35))
    sc.box((-7.4,4,-5.4),(2.2,8,1.2),(130,85,50))                                          # cupboard
    for y in(2.2,4.4,6.4): sc.box((-7.4,y,-4.75),(1.8,.1,.1),(80,50,30))
    sc.box((2.3,1,-4.2),(.9,2,.9),(120,75,45)); sc.box((2.3,2.35,-4.2),(.25,.7,.25),(200,170,90)); sc.box((2.3,3,-4.2),(1,.7,1),(250,215,140))
    for i in range(11): sc.box((-5+i,.035,.5),(.12,.02,6.6),(225,170,90))                   # mat stripes
    for x,c in((-3.6,(235,140,40)),(3.8,(60,130,90))): sc.box((x,.35,-1.6),(1.5,.5,1.2),c)

def door(sc):
    ground(sc,(125,92,70))
    sc.quad([(-12,0,-5),(12,0,-5),(12,18,-5),(-12,18,-5)],(165,80,58))
    sc.box((0,4,-4.9),(4.4,8,.2),(75,44,28),decals={"front":[("poly",[(.1,.55),(.45,.55),(.45,.92),(.1,.92)],(100,60,38)),("poly",[(.55,.55),(.9,.55),(.9,.92),(.55,.92)],(100,60,38)),("poly",[(.1,.08),(.45,.08),(.45,.45),(.1,.45)],(100,60,38)),("poly",[(.55,.08),(.9,.08),(.9,.45),(.55,.45)],(100,60,38))]})
    sc.box((1.4,3.8,-4.7),(.3,.3,.2),(230,190,60))

    for i,y in enumerate((.15,.4)): sc.box((0,y,-4.2+i*-.4),(5.6-i*.6,.3,1.2),(150,140,130))
    for x in(-3.6,3.6):
        sc.box((x,.6,-4),(1,1.2,1),(170,90,50)); sc.box((x,1.65,-4),(1.3,1,1.3),(55,120,60))
    sc.box((-3.2,7,-4.6),(.55,.8,.55),(255,200,100)); sc.box((-3.2,7.55,-4.6),(.75,.2,.75),(90,60,35)); sc.box((-3.2,8.3,-4.8),(.07,1.4,.07),(60,45,35))
    for i in range(17): sc.box((-2.6+i*.33,8.45-abs(8-i)*-.07-.55,-4.7),(.28,.28,.18),(245,150,20) if i%2 else (250,200,30))
    sc.box((4.6,6.2,-4.85),(2,2.4,.15),(75,44,28)); sc.box((4.6,6.2,-4.73),(1.6,2,.1),(250,205,120))

def courtyard(sc):
    ground(sc,(180,130,95))
    for x,z,col,yaw in((-9,-9,(178,82,55),.35),(0,-13,(232,190,120),0),(9,-9,(165,70,52),-.35)):
        house(sc,x,z,8,9,col,(120,45,40),yaw)
    flags(sc,8,-6)
    for x in(-5,5): sc.box((x,.6,-3),(1,1.2,1),(170,90,50)); sc.box((x,1.6,-3),(1.4,1,1.4),(60,140,60))

    sc.box((0,.7,-7),(1.8,1.4,1.8),(180,70,50)); sc.box((0,1.55,-7),(2.2,.3,2.2),(230,220,200))   # tulsi math
    sc.box((0,2.4,-7),(.9,1.4,.9),(60,150,70))
    sc.box((-7,2.5,-3),(.9,5,.9),(105,70,45))
    for dx,dy,s in((0,6,3.4),(-1.2,5.2,2),(1.3,5.4,2),(.1,7.7,2)): sc.box((-7+dx,dy,-3),(s,s*.8,s),(70,135,65))
    for i in range(24): sc.box(((i*1.7)%13-6.5,.04,(i*2.9)%9-5),(.9,.02,.6),(165,115,82))

SETS={"street":street,"home":home,"door":door,"courtyard":courtyard}
POSES=["idle","walk","sit","point","hold","hug","wave","cry","dance"]
PROPS=["drawing","bags","phone"]
MOODS=["neutral","happy","sad","shock","angry","cry"]
