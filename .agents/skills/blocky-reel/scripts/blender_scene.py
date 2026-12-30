# Runs INSIDE Blender: blender -b --factory-startup -P blender_scene.py -- job.json
import bpy, bmesh, json, sys, math
from mathutils import Vector
job=json.load(open(sys.argv[sys.argv.index("--")+1],encoding="utf-8"))
def B(p): return Vector((p[0],-p[2],p[1]))            # our y-up -> Blender z-up
def lin(c): return tuple(((v/255+0.055)/1.055)**2.4 if v>10 else v/255/12.92 for v in c)+(1,)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; mats={}
def mat(c):
    k=tuple(c)
    if k not in mats:
        m=bpy.data.materials.new("m"); m.use_nodes=True
        b=m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value=lin(c); b.inputs["Roughness"].default_value=0.55
        mats[k]=m
    return mats[k]

def obj(verts,faces,color,bevel=0.0):
    me=bpy.data.meshes.new("g"); me.from_pydata(verts,[],faces)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(mat(color))
    o=bpy.data.objects.new("g",me); sc.collection.objects.link(o)
    if bevel>0:
        md=o.modifiers.new("b","BEVEL"); md.width=bevel; md.segments=3; md.harden_normals=True
        for p in me.polygons: p.use_smooth=True
        if hasattr(me,"use_auto_smooth"): me.use_auto_smooth=True

def decals(v,items,off):
    o=B(v[0]); ex=B(v[1])-o; ey=B(v[3])-o; n=ex.cross(ey).normalized()
    at=lambda q,k: o+ex*q[0]+ey*q[1]+n*(off*k)
    for i,(kind,pts,col) in enumerate(items):
        k=1+i*0.12                                     # later decals sit slightly in front
        if kind=="poly": obj([at(q,k) for q in pts],[list(range(len(pts)))],col)
        else:
            w=min(ex.length,ey.length)*0.018
            for a,b in zip(pts,pts[1:]):
                p,q=at(a,k),at(b,k); side=(q-p).cross(n).normalized()*w; along=(q-p).normalized()*w*0.6
                obj([p-along+side,q+along+side,q+along-side,p-along-side],[[0,1,2,3]],col)

engine=job.get("engine")
if not engine:
    for e in ("BLENDER_EEVEE_NEXT","BLENDER_EEVEE"):
        try: sc.render.engine=e; break
        except TypeError: pass
else: sc.render.engine=engine
if sc.render.engine=="CYCLES":
    sc.cycles.samples=job.get("samples",32); sc.cycles.use_denoising=job.get("denoise",False)
else:
    ee=sc.eevee
    for name,val in (("taa_render_samples",32),("use_gtao",True),("use_raytracing",True),("use_soft_shadows",True)):
        if hasattr(ee,name): setattr(ee,name,val)
sc.render.resolution_x,sc.render.resolution_y=job["w"],job["h"]
sc.view_settings.view_transform="Standard"
sc.render.image_settings.file_format="PNG"
world=bpy.data.worlds.new("w"); sc.world=world; world.use_nodes=True

import os
cast={}; keep=set(); keep_me=set()
def load_model(who):
    with bpy.data.libraries.load(os.path.join(job["model_dir"],who+".blend")) as (src,dst): dst.objects=list(src.objects)
    parts={}; every=[]
    for o in dst.objects:
        if o is None or o.type in ("CAMERA","LIGHT"): continue
        sc.collection.objects.link(o); keep.add(o); every.append(o); parts.setdefault(o.name.split(".")[0],o)
        if o.type=="MESH": keep_me.add(o.data)
    return parts,every

mouths={}
TALK_MIN=0.18                     # loudness at which the talking mouth replaces the still one
def still_mouth(o):
    """Mouth or teeth of an expression: objects m/t, or a line in the lip material. Brows, lids and tears are not."""
    if o.name.split(".")[0] in("m","t"): return True
    mats=getattr(o.data,"materials",None) if o.data else None
    return bool(mats) and mats[0] is not None and mats[0].name.split(".")[0]=="lip"
def mouth(k,p,a):
    if k not in mouths:
        bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=16,radius=1)
        me=bpy.data.meshes.new("talk"); bm.to_mesh(me); bm.free(); me.materials.append(mat((95,28,30)))
        o=bpy.data.objects.new("talk",me); sc.collection.objects.link(o); keep.add(o); keep_me.add(me)
        o.parent=p["head"]; bpy.context.view_layer.update(); mouths[k]=o
    o=mouths[k]; y,z=a["mouth"]; lv=a.get("talk",0)
    h=p["head"]; base=h.location                  # mouth position relative to the neck pivot
    o.matrix_parent_inverse.identity()
    o.location=(0-base.x,y-0.06-base.y,z-base.z); o.scale=(0.14,0.05,0.035+0.1*lv); o.hide_render=lv<TALK_MIN

def pose_models(items):
    for o in keep: o.hide_render=True
    count={}
    for a in items:
        who=a["who"]; k=(who,count.get(who,0)); count[who]=k[1]+1
        if k not in cast: cast[k]=load_model(who)
        p,every=cast[k]
        for o in every: o.hide_render=False
        root=p[who]; x,y,z=a["pos"]; root.location=(x,-z,y); root.scale=(a["scale"],)*3; root.rotation_euler=(0,0,a["yaw"])
        for name,(rx,rz) in a["joints"].items(): p[name].rotation_euler=(rx,-rz,0)
        mood={"shock":"surprised"}.get(a["mood"],a["mood"])
        if "face_"+mood not in p: mood="sad" if mood=="cry" else "neutral"
        talking=a.get("talk",0)>=TALK_MIN
        mouth(k,p,a)
        p["head"].rotation_euler=(a["head"][0],0,a["head"][1])
        for name,g in p.items():
            if name.startswith("face_"):
                for c in g.children_recursive: c.hide_render=name!="face_"+mood or (talking and still_mouth(c))

for fr in job["frames"]:
    for o in list(sc.collection.objects):
        if o not in keep: bpy.data.objects.remove(o)
    for me in list(bpy.data.meshes):
        if me not in keep_me: bpy.data.meshes.remove(me)
    pose_models(fr.get("models",[]))
    for cs,color,dec,size in fr["boxes"]:              # cs: {face: 4 corners}
        verts=[]; faces=[]
        for name,quad in cs.items():
            faces.append([len(verts)+i for i in range(4)]); verts+=[B(p) for p in quad]
        me_v=[]; idx={}; fs=[]
        for f in faces:
            nf=[]
            for i in f:
                key=tuple(round(c,4) for c in verts[i])
                if key not in idx: idx[key]=len(me_v); me_v.append(verts[i])
                nf.append(idx[key])
            fs.append(nf)
        bev=min(0.12,size*0.12)
        obj(me_v,fs,color,bev)
        for name,items in dec.items(): decals(cs[name],items,0.012)
    for layer,v,color,dec in fr["quads"]:
        if layer==0.5: continue                        # painted shadows: Blender makes real ones
        obj([B(p) for p in v],[list(range(len(v)))],color)
        if dec: decals(v,dec,0.02)
    c=fr["cam"]; cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
    pos,look=B(c["pos"]),B(c["look"]); co.location=pos
    co.rotation_euler=(look-pos).to_track_quat("-Z","Y").to_euler()
    cam.sensor_fit="VERTICAL"; cam.angle_y=math.radians(c["fov"])
    cam.dof.use_dof=True; cam.dof.focus_distance=(look-pos).length; cam.dof.aperture_fstop=0.35
    night=fr["time"]=="night"
    sun=bpy.data.lights.new("s","SUN"); sun.energy=1.0 if night else 3.2; sun.angle=math.radians(12)
    sun.color={"night":(0.45,0.55,1.0),"evening":(1.0,0.6,0.35),"warm":(1.0,0.82,0.62)}.get(fr["time"],(1.0,0.95,0.86))
    so=bpy.data.objects.new("s",sun); sc.collection.objects.link(so); so.rotation_euler=(math.radians(48),0,math.radians(32))
    nt=world.node_tree; nt.nodes.clear()
    geo=nt.nodes.new("ShaderNodeTexCoord"); sep=nt.nodes.new("ShaderNodeSeparateXYZ"); ramp=nt.nodes.new("ShaderNodeValToRGB")
    bg=nt.nodes.new("ShaderNodeBackground"); out=nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(geo.outputs["Generated"],sep.inputs[0]); nt.links.new(sep.outputs["Z"],ramp.inputs[0])
    top,low=fr["sky"]; els=ramp.color_ramp.elements
    els[0].position=0.0; els[0].color=lin(low); els[1].position=0.45; els[1].color=lin(top)
    nt.links.new(ramp.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=0.8; nt.links.new(bg.outputs[0],out.inputs[0])
    sc.render.filepath=fr["out"]; bpy.ops.render.render(write_still=True)
