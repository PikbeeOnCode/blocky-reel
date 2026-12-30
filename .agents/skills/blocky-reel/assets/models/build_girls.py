# Run: blender -b -P build_girls.py   (build_krish.py must be in the same folder)
import os
HERE=os.path.dirname(os.path.abspath(__file__))
SRC=open(os.path.join(HERE,"build_krish.py")).read()
HELPERS=SRC.split('root=empty("krish"')[0]                 # imports, materials, shape functions
STUDIO=SRC.split("# ---- studio and renders")[1].split('show("neutral")\nfor name')[0]

def features(FY,cz,ex,er,iris,happy_y,head,MOODS):
    faces={}
    for mood in MOODS:
        g=empty("face_"+mood,(0,FY,cz),head)
        def line(pts,r=.028,m=BLACK): return tube("l",[(x,FY-.02,z) for x,z in pts],r,m,g)
        for s in (-1,1):
            cx=s*ex
            if mood=="happy": line([(cx-er,cz+.06),(cx,cz+happy_y),(cx+er,cz+.06)],.035)
            else:
                ball("w",(cx,FY,cz+.08),(er,.035,er*1.08),WHITE,g); ball("i",(cx-s*.015,FY-.03,cz+.07),(er*.84,.025,er*.97),IRIS,g)
                ball("p",(cx-s*.015,FY-.05,cz+.07),(er*.55,.018,er*.66),BLACK,g); ball("g",(cx+.06,FY-.075,cz+.16),(.05,.01,.055),WHITE,g); ball("g2",(cx-.06,FY-.075,cz),(.022,.01,.024),WHITE,g)
                line([(cx-er-.02,cz+.1),(cx,cz+.08+er),(cx+er+.02,cz+.1)],.032)
            a,b={"angry":(.29,.46),"sad":(.45,.31),"cry":(.46,.3),"surprised":(.48,.46)}.get(mood,(.38,.4))
            line([(s*.18,cz+a),(s*.37,cz+(a+b)/2+.045),(s*.56,cz+b)],.024)
            ball("blush",(s*.55,FY+.045,cz-.19),(.1,.008,.048),BLUSH,g)
            if mood=="cry": line([(cx,cz-.08),(cx+s*.03,cz-.36),(cx+s*.02,cz-.62)],.05,TEAR)
        ball("nose",(0,FY+.01,cz-.12),(.045,.03,.03),SKIN,g)
        if mood=="neutral": line([(-.16,cz-.32),(0,cz-.39),(.16,cz-.32)],.026,LIP)
        elif mood=="happy": ball("m",(0,FY,cz-.36),(.2,.04,.12),MOUTH,g)
        elif mood=="surprised": ball("m",(0,FY,cz-.38),(.11,.04,.12),MOUTH,g)
        elif mood=="sad": line([(-.15,cz-.4),(0,cz-.32),(.15,cz-.4)],.026,LIP)
        elif mood=="cry": ball("m",(0,FY,cz-.38),(.22,.04,.13),MOUTH,g)
        else: ball("m",(0,FY,cz-.36),(.18,.035,.08),MOUTH,g)
        faces[mood]=g
    return faces
MOODS=["neutral","happy","surprised","sad","cry","angry"]

def smooth_hair(head,voxel,passes):
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    parts=[o for o in head.children if o.type in("MESH","CURVE") and o.data.materials and o.data.materials[0]==HAIR]
    bm=bmesh.new()
    for o in parts:
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bm.from_mesh(me); bpy.data.meshes.remove(me)
    me=bpy.data.meshes.new("hair"); bm.to_mesh(me); bm.free(); me.materials.append(HAIR)
    h=bpy.data.objects.new("hair",me); sc.collection.objects.link(h)
    md=h.modifiers.new("r","REMESH"); md.mode="VOXEL"; md.voxel_size=voxel; md.use_smooth_shade=True
    sm=h.modifiers.new("s","SMOOTH"); sm.factor=.8; sm.iterations=passes
    bpy.context.view_layer.update()
    done=bpy.data.meshes.new_from_object(h.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    h.modifiers.clear(); h.data=done
    for p in done.polygons: p.use_smooth=True
    for o in parts: bpy.data.objects.remove(o)
    attach(h,head)

def finish_up(name,faces,height,scale):
    g=globals()
    def show(mood):
        for m,e in faces.items():
            for o in e.children: o.hide_render=o.hide_viewport=(m!=mood)
    exec(STUDIO,g)
    show("neutral")
    for n,deg in (("front",0),("side",-90),("back",180)): g["shot"](f"{name}_{n}",deg,height,scale,460,860)
    for m in ("neutral","happy","surprised","sad","cry"): show(m); g["shot"](f"{name}_face_{m}",0,g["FACEZ"],3.3,276,276)
    show("neutral"); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,name+".blend"))

def extra_mats():
    global BLUSH,TEAR
    BLUSH=mat("blush","F0A58C",.8); TEAR=mat("tear","8FD0F5",.15)

def putali():
    global FACEZ
    RED=mat("red","A81622",.75); DRED=mat("dred","7C0E18",.75); CLOTH=mat("cloth","EFECE8",.85); SKIRT=mat("skirt","17151A",.85)
    GOLD=mat("gold","E7A928",.3); SKINP=mat("skinp","F6C9A0",.55); SOLEW=mat("solew","E8E0DA")
    globals()["SKIN"]=SKINP
    root=empty("putali",(0,0,0)); torso=empty("torso",(0,0,1.55),root); head=empty("head",(0,0,2.95),root)
    for n,s in (("leg_L",1),("leg_R",-1)):
        leg=empty(n,(s*.36,0,1.3),root)
        box("shin",(s*.37,0,.62),(.54,.54,.8),SKINP,leg,.08)
        box("shoe",(s*.37,-.08,.2),(.66,.86,.32),RED,leg,.15,top=(.94,.86)); box("sole",(s*.37,-.08,.04),(.68,.88,.08),SOLEW,leg,.03)
    box("skirt",(0,0,1.3),(1.62,.98,1.16),SKIRT,torso,.07,top=(.84,.84))
    box("border",(0,0,.82),(1.66,1.02,.16),RED,torso,.04,top=(.98,.98))
    tube("fold",[(.1,-.445,1.88),(-.06,-.49,1.35),(-.19,-.525,.9)],.045,RED,torso)
    box("waist",(0,0,2.0),(1.42,.9,.4),CLOTH,torso,.1)
    for z in (1.92,2.08): tube("wrinkle",[(-.66,-.455,z+.02),(0,-.465,z-.03),(.66,-.455,z+.02)],.016,CLOTH,torso)
    box("blouse",(0,0,2.55),(1.4,.84,.76),RED,torso,.1)
    tube("wrap1",[(-.34,-.42,2.95),(.02,-.445,2.56),(.42,-.43,2.22)],.04,DRED,torso)
    tube("wrap2",[(.34,-.42,2.95),(.1,-.44,2.66)],.04,DRED,torso)
    for n,s in (("arm_L",1),("arm_R",-1)):
        arm=empty(n,(s*.72,0,2.85),root)
        box("sleeve",(s*1.01,0,2.5),(.6,.66,.95),RED,arm,.09)
        box("forearm",(s*1.01,0,1.78),(.54,.58,.6),SKINP,arm,.07)
        for z in (1.82,1.72,1.62): box("bangle",(s*1.01,0,z),(.6,.64,.07),RED,arm,.03)
        box("hand",(s*1.01,0,1.43),(.57,.61,.34),SKINP,arm,.14)
    box("skull",(0,0,3.75),(1.68,1.4,1.5),SKINP,head,.52)
    ball("cap",(0,.21,4.05),(1.0,.86,.82),HAIR,head)
    ball("back",(0,.36,3.72),(.92,.6,.8),HAIR,head)
    for s in (-1,1): ball("side",(s*.62,.2,3.92),(.34,.62,.72),HAIR,head)
    for x,tip,end in ((-.66,-.86,3.85),(-.4,-.68,3.98),(-.18,-.3,4.02),(.1,.06,3.98),(.34,.55,4.08),(.6,.86,3.9)):
        tube("bang",[(x*.6,-.52,4.62),(x,-.77,4.4),(tip,-.75,end)],.17,HAIR,head,taper=False)
    for s in (-1,1):
        tube("lock",[(s*.74,-.4,4.4),(s*.9,-.45,3.8),(s*.76,-.55,3.15)],.12,HAIR,head,taper=False)
        ball("tie",(s*1.02,.05,4.32),(.2,.22,.2),HAIR,head)
        for dx,dy,end in ((.5,0,3.45),(.3,.12,3.3),(.62,.1,3.75),(.34,-.12,3.55),(.18,.05,3.5)):
            tube("tail",[(s*1.0,.05,4.38),(s*(1.02+dx*.85),.05+dy,4.18),(s*(1.02+dx*.7),.05+dy,end)],.19,HAIR,head,taper=False)
        for d in (-1,1): ball("bow",(s*(1.02+d*.14),-.2,4.42+d*.04),(.17,.09,.1),RED,head,rot=(0,d*s*.5,0))
        tube("ribbon",[(s*1.02,-.22,4.38),(s*1.1,-.24,4.12),(s*1.06,-.23,3.9)],.05,RED,head)
        for i in range(5): ball("petal",(s*.88+.07*math.cos(i*1.257),-.42,3.42+.07*math.sin(i*1.257)),(.055,.04,.055),GOLD,head)
        ball("stud",(s*.88,-.46,3.42),(.04,.03,.04),GOLD,head)
    smooth_hair(head,.045,5)
    faces=features(-.71,3.68,.37,.21,.8,.2,head,MOODS)
    FACEZ=3.9; finish_up("putali",faces,2.5,6.4)

def priya():
    global FACEZ
    LAV=mat("lav","9B7BC0",.85); DLAV=mat("dlav","8566AA",.85); JEAN=mat("jean","6F8DBD",.9); DJEAN=mat("djean","55719F",.9)
    SNEAK=mat("sneak","F1EEEA",.45); BAG=mat("bag","E8DCC8",.5); SILVER=mat("silver","C9CDD4",.25); SKINA=mat("skina","EDB58C",.55)
    globals()["SKIN"]=SKINA
    root=empty("priya",(0,0,0)); torso=empty("torso",(0,0,2.55),root); head=empty("head",(0,0,4.15),root)
    for n,s in (("leg_L",1),("leg_R",-1)):
        leg=empty(n,(s*.4,0,2.6),root)
        box("jeans",(s*.43,0,1.48),(.93,.95,2.3),JEAN,leg,.16,top=(.8,.82))
        tube("seam",[(s*.43,-.39,2.55),(s*.43,-.47,.45)],.009,DJEAN,leg)
        box("shoe",(s*.43,-.14,.24),(.78,1.08,.34),SNEAK,leg,.16,top=(.9,.82)); box("sole",(s*.43,-.15,.06),(.81,1.11,.12),SNEAK,leg,.05)
    box("hips",(0,0,2.66),(1.5,.82,.42),JEAN,torso,.08); box("belt",(0,0,2.86),(1.52,.84,.08),DJEAN,torso,.02)
    ball("button",(0,-.43,2.76),(.05,.03,.05),SILVER,torso)
    box("top",(0,0,3.5),(1.5,.84,1.24),LAV,torso,.2,top=(1.08,1.02)); box("hem",(0,0,2.94),(1.52,.86,.14),DLAV,torso,.05)
    tube("neck",[(-.42,-.4,4.1),(0,-.46,3.94),(.42,-.4,4.1)],.045,DLAV,torso)
    for n,s in (("arm_L",1),("arm_R",-1)):
        arm=empty(n,(s*.78,0,3.95),root)
        box("sleeve",(s*1.06,0,3.5),(.66,.72,1.1),LAV,arm,.26)
        box("roll",(s*1.06,0,2.96),(.7,.76,.2),DLAV,arm,.09)
        box("forearm",(s*1.07,0,2.6),(.5,.54,.62),SKINA,arm,.18)
        box("hand",(s*1.08,0,2.18),(.48,.52,.36),SKINA,arm,.15)
    box("bracelet",(1.07,0,2.42),(.5,.54,.08),SILVER,bpy.data.objects["arm_L"],.03)
    bag=torso
    box("handbag",(-1.45,-.12,2.85),(.42,.62,.66),BAG,bag,.18)
    tube("strap",[(-1.45,-.2,3.15),(-.95,-.5,4.03),(-.8,.2,4.15),(-1.45,.05,3.15)],.04,BAG,bag)
    box("skull",(0,0,4.95),(1.62,1.34,1.5),SKINA,head,.5)
    ball("cap",(0,.22,5.25),(1.02,.88,.86),HAIR,head)
    for s in (-1,1):
        ball("stud",(s*.83,-.45,4.62),(.07,.05,.07),WHITE,head)
        tube("sweep",[(s*.05,-.5,5.95),(s*.5,-.7,5.75),(s*.82,-.55,5.3),(s*.9,-.3,4.8)],.21,HAIR,head)
        tube("lock",[(s*.86,-.12,5.3),(s*1.02,-.2,4.6),(s*.9,-.36,4.0),(s*1.06,-.46,3.45),(s*.92,-.52,2.95)],.23,HAIR,head)
        ball("curl",(s*.94,-.5,2.92),(.2,.19,.24),HAIR,head)
        ball("side",(s*.82,.15,4.7),(.3,.55,.9),HAIR,head)
    ball("mass",(0,.5,4.55),(1.04,.4,1.35),HAIR,head)
    for k in range(7):
        x=-.84+k*.28; end=2.75+.22*(k%2)
        w=[(x*.8,.62,5.3)]+[(x*(1+.04*i)+.09*math.sin(i*1.9),.66,5.3-(5.3-end)*i/6) for i in range(1,7)]
        tube("long",w,.23,HAIR,head); ball("tip",w[-1],(.22,.2,.24),HAIR,head)
    smooth_hair(head,.05,4)
    faces=features(-.68,4.88,.36,.21,.82,.2,head,MOODS)
    FACEZ=4.75; finish_up("priya",faces,3.2,6.8)

for who in (putali,priya):
    exec(HELPERS,globals())       # fresh empty scene + materials
    extra_mats(); who()
