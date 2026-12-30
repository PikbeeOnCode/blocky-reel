# Run: blender -b -P build_krish.py   -> krish.blend + preview renders next to this file
import bpy, bmesh, math, os, random
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__)); random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene

def lin(h): return tuple((((v/255)+.055)/1.055)**2.4 for v in bytes.fromhex(h))+(1,)
def mat(name,hexc,rough=.6):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=lin(hexc); b.inputs["Roughness"].default_value=rough
    return m
GREEN=mat("green","A9D830"); DGREEN=mat("dgreen","8FBC24"); SKIN=mat("skin","EFBF8E",.55); HAIR=mat("hair","141214",.45)
PANTS=mat("pants","232325",.8); SHOE=mat("shoe","121213",.4); SOLE=mat("sole","2E2E30"); WHITE=mat("white","F6F6F2",.25)
BLACK=mat("black","0C0B0C",.25); IRIS=mat("iris","4A2A18",.3); LIP=mat("lip","8A3B34"); MOUTH=mat("mouth","4A1516")

def empty(name,loc,parent=None):
    e=bpy.data.objects.new(name,None); sc.collection.objects.link(e); e.location=loc
    if parent: attach(e,parent)
    return e
def attach(o,p):
    bpy.context.view_layer.update(); o.parent=p; o.matrix_parent_inverse=p.matrix_world.inverted()
def finish(name,bm,m,parent,smooth=True,sub=0,bevel=0):
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o)
    if bevel:
        md=o.modifiers.new("bevel","BEVEL"); md.width=bevel; md.segments=4; md.harden_normals=True
        if hasattr(me,"use_auto_smooth"): me.use_auto_smooth=True
    if sub: md=o.modifiers.new("sub","SUBSURF"); md.levels=md.render_levels=sub
    if parent: attach(o,parent)
    return o
def box(name,c,s,m,parent,bevel=.12,top=(1,1)):     # top = taper of the upper face
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:
        k=top if v.co.z>0 else (1,1)
        v.co=Vector((v.co.x*s[0]*k[0],v.co.y*s[1]*k[1],v.co.z*s[2]))+Vector(c)
    return finish(name,bm,m,parent,bevel=bevel)
def ball(name,c,r,m,parent,rot=(0,0,0),cut=None):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=40,v_segments=24,radius=1)
    if cut is not None:
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<cut],context="VERTS")
    for v in bm.verts: v.co=Vector((v.co.x*r[0],v.co.y*r[1],v.co.z*r[2]))
    o=finish(name,bm,m,None); o.location=c; o.rotation_euler=rot
    if parent: attach(o,parent)
    return o
def tube(name,pts,radius,m,parent,taper=False):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions="3D"; cu.bevel_depth=radius; cu.bevel_resolution=5; cu.use_fill_caps=True
    sp=cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts)-1)
    for i,(p,bp) in enumerate(zip(pts,sp.bezier_points)):
        bp.co=p; bp.handle_left_type=bp.handle_right_type="AUTO"
        bp.radius=1-i/(len(pts)-1)*.95 if taper else 1
    cu.materials.append(m); o=bpy.data.objects.new(name,cu); sc.collection.objects.link(o)
    if parent: attach(o,parent)
    return o

root=empty("krish",(0,0,0))
torso=empty("torso",(0,0,2),root); head=empty("head",(0,0,3.95),root)
# ---- legs and shoes (character's left is +X, front is -Y)
for n,s in (("leg_L",1),("leg_R",-1)):
    leg=empty(n,(s*.5,0,2.05),root)
    box("pant",(s*.52,0,1.2),(.98,.96,1.8),PANTS,leg,.12,top=(.93,.93))
    box("cuff",(s*.53,-.01,.5),(1.02,1.0,.34),PANTS,leg,.12)
    box("shoe",(s*.53,-.12,.24),(.99,1.22,.4),SHOE,leg,.16,top=(.93,.84))
    box("sole",(s*.53,-.13,.06),(1.02,1.26,.12),SOLE,leg,.05)
# ---- hoodie
box("body",(0,0,3.02),(2.04,1.08,1.98),GREEN,torso,.14,top=(.97,.97))
box("hem",(0,0,2.1),(2.07,1.11,.2),DGREEN,torso,.07)
bm=bmesh.new(); pts=[(-.68,2.22),(.68,2.22),(.68,2.52),(.42,2.92),(-.42,2.92),(-.68,2.52)]
f=bm.faces.new([bm.verts.new((x,-.565,z)) for x,z in pts]); ext=bmesh.ops.extrude_face_region(bm,geom=[f])
for v in [g for g in ext["geom"] if isinstance(g,bmesh.types.BMVert)]: v.co.y+=.05
finish("pocket",bm,GREEN,torso,smooth=False,bevel=.02)
tube("pocket_line",[(x,-.575,z) for x,z in ((-.68,2.52),(-.42,2.92),(.42,2.92),(.68,2.52))],.012,DGREEN,torso)
for s in (-1,1):
    tube("string",[(s*.2,-.55,3.98),(s*.24,-.64,3.65),(s*.25,-.6,3.3)],.027,DGREEN,torso)
    box("tip",(s*.25,-.6,3.21),(.085,.085,.2),BLACK,torso,.035)
bm=bmesh.new(); hp=[(-.82,3.96),(.82,3.96),(.6,3.5),(.16,3.12),(-.16,3.12),(-.6,3.5)]
f=bm.faces.new([bm.verts.new((x,.52,z)) for x,z in hp]); ext=bmesh.ops.extrude_face_region(bm,geom=[f])
for v in [g for g in ext["geom"] if isinstance(g,bmesh.types.BMVert)]: v.co.y+=.34
finish("hood",bm,GREEN,torso,bevel=.14)
tube("collar",[(-.72,-.1,3.96),(-.5,-.5,3.94),(0,-.6,3.86),(.5,-.5,3.94),(.72,-.1,3.96)],.13,GREEN,torso)
# ---- arms
for n,s in (("arm_L",1),("arm_R",-1)):
    arm=empty(n,(s*1.02,0,3.75),root)
    box("sleeve",(s*1.43,0,3.14),(.84,.88,1.66),GREEN,arm,.16,top=(.94,.94))
    box("wrist",(s*1.43,0,2.35),(.87,.91,.2),DGREEN,arm,.07)
    box("hand",(s*1.43,0,2.03),(.72,.76,.48),SKIN,arm,.17)
# ---- head, hair
box("skull",(0,0,4.72),(1.7,1.42,1.5),SKIN,head,.42)
ball("hair_back",(0,.26,4.9),(.97,.68,.82),HAIR,head)
for s in (-1,1):
    ball("hair_side",(s*.66,.22,5.0),(.34,.6,.66),HAIR,head)
    for j in range(5):
        y=-.3+j*.2
        tube("tuft",[(s*.82,y,5.35),(s*(.98+random.uniform(0,.06)),y+.06,4.95),(s*.88,y+.16,4.58+random.uniform(-.08,.1))],.15,HAIR,head,taper=True)
for x,drop,dx in ((-.78,.62,-.1),(-.56,.42,.12),(-.34,.55,-.14),(-.08,.4,.1),(.17,.58,-.12),(.42,.4,.14),(.62,.52,-.08),(.8,.64,.1)):
    tube("bang",[(x*.9,-.6,5.55),(x,-.79,5.3),(x+dx,-.75,5.5-drop)],.17,HAIR,head,taper=True)
for s in (-1,1):
    tube("side",[(s*.7,-.45,5.45),(s*.91,-.5,5.0),(s*.84,-.52,4.5)],.17,HAIR,head,taper=True)
for i in range(13):
    x=-.84+i*.14
    tube("nape",[(x*.9,.55,5.1),(x,.82,4.7),(x+random.uniform(-.1,.1),.7,4.18+random.uniform(0,.2))],.17,HAIR,head,taper=True)
# ---- alien beanie
ball("hat",(0,.06,5.4),(1.14,.98,.98),GREEN,head,cut=-.02)
tube("brim",[(1.12*math.cos(a),.06+.96*math.sin(a),5.4) for a in [i*math.tau/24 for i in range(25)]],.075,GREEN,head)
for x,z,ry in ((-.58,5.82,-.35),(0,6.02,0),(.58,5.82,.35)):
    y=.06-.98*math.sqrt(max(0,1-(x/1.14)**2-((z-5.4)/.98)**2))
    ball("eye_white",(x,y-.01,z),(.235,.09,.235),WHITE,head,rot=(-.42,0,ry))
    ball("eye_pupil",(x*1.02,y-.1,z+.02),(.1,.04,.1),BLACK,head,rot=(-.42,0,ry))
tube("stem",[(0,.02,6.35),(0,.02,6.68)],.07,GREEN,head); ball("antenna",(0,.02,6.76),(.17,.17,.17),GREEN,head)
for s in (-1,1):
    tube("flap",[(s*1.03,-.02,5.5),(s*1.13,-.1,4.9),(s*1.08,-.14,4.45)],.17,GREEN,head)
    ball("flap_end",(s*1.08,-.14,4.36),(.2,.17,.27),GREEN,head)
    ball("knob",(s*1.14,.12,5.66),(.13,.2,.2),GREEN,head)
# ---- faces: one collection per mood, only neutral visible
FY=-.715
def face(mood):
    g=empty("face_"+mood,(0,FY,4.7),head)
    def line(pts,r=.028,m=BLACK): return tube("l",[(x,FY-.02,z) for x,z in pts],r,m,g)
    for s in (-1,1):
        cx=s*.38
        if mood=="happy": line([(cx-.19,4.78),(cx,4.92),(cx+.19,4.78)],.035)
        else:
            h=.17 if mood=="surprised" else .125
            ball("w",(cx,FY,4.8),(.2,.035,h),WHITE,g)
            ball("i",(cx,FY-.03,4.79),(.105,.025,min(h,.125)),IRIS,g)
            ball("p",(cx,FY-.05,4.79),(.058,.018,.07),BLACK,g)
            ball("g",(cx+.04,FY-.068,4.84),(.024,.01,.024),WHITE,g)
            lid=4.8+h*(.95 if mood!="neutral" else .72)
            line([(cx-.22,lid-.02),(cx,lid+.03),(cx+.22,lid-.02)],.033)
        inner,outer={"angry":(4.98,5.17),"sad":(5.15,4.99),"surprised":(5.2,5.18)}.get(mood,(5.06,5.1))
        line([(s*.17,inner),(s*.58,outer)],.045)
    ball("nose",(0,FY+.01,4.56),(.05,.03,.035),SKIN,g)
    if mood=="neutral": line([(-.17,4.33),(.02,4.29),(.2,4.37)],.026,LIP)
    elif mood=="happy": ball("m",(0,FY,4.33),(.22,.04,.13),MOUTH,g)
    elif mood=="surprised": ball("m",(0,FY,4.29),(.13,.04,.14),MOUTH,g)
    elif mood=="sad": line([(-.17,4.27),(0,4.34),(.17,4.27)],.026,LIP)
    else: ball("m",(0,FY,4.3),(.21,.035,.09),BLACK,g); ball("t",(0,FY-.02,4.31),(.18,.028,.055),WHITE,g)
    return g
MOODS=["neutral","happy","surprised","sad","angry"]; faces={m:face(m) for m in MOODS}
def show(mood):
    for m,g in faces.items():
        for o in g.children: o.hide_render=o.hide_viewport=(m!=mood)

# ---- studio and renders
sc.render.engine="CYCLES"; sc.cycles.samples=24; sc.cycles.use_denoising=False
sc.view_settings.view_transform="Standard"
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes["Background"]; bg.inputs[0].default_value=lin("96969B"); bg.inputs[1].default_value=1.0
for rot,e in (((50,0,-35),2.2),((60,0,50),.8),((60,0,180),.8)):
    l=bpy.data.lights.new("s","SUN"); l.energy=e; l.angle=.5; o=bpy.data.objects.new("s",l); sc.collection.objects.link(o)
    o.rotation_euler=[math.radians(a) for a in rot]
cam=bpy.data.cameras.new("c"); cam.type="ORTHO"; co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
def shot(name,deg,z,scale,w_,h_):
    a=math.radians(deg); co.location=(20*math.sin(a),-20*math.cos(a),z); co.rotation_euler=(math.pi/2,0,a)
    cam.ortho_scale=scale; sc.render.resolution_x,sc.render.resolution_y=w_,h_
    sc.render.filepath=os.path.join(HERE,name+".png"); bpy.ops.render.render(write_still=True)
show("neutral")
for name,deg in (("front",0),("side",-90),("back",180)): shot(name,deg,3.5,7.4,460,860)
for m in MOODS: show(m); shot("face_"+m,0,5.3,3.0,330,330)
show("neutral")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,"krish.blend"))
