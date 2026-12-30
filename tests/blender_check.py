"""Run every frame of an episode through Blender's scene code WITHOUT rendering images.
   python tests/blender_check.py episode/shots_1to5.json      (needs Blender)"""
import os, sys, json, subprocess, tempfile
import _cli
reel=_cli.reel; S=os.path.dirname(reel.__file__)
cfg,_=_cli.load(sys.argv,__doc__); bad=0
mdir=os.path.join(S,"..","assets","models")
src=open(os.path.join(S,"blender_scene.py"),encoding="utf-8").read()
call="bpy.ops.render.render(write_still=True)"; assert call in src
src=src.replace(call,"open(sc.render.filepath,'w').close()")
with tempfile.TemporaryDirectory() as tmp:
    script=os.path.join(tmp,"dry.py"); open(script,"w",encoding="utf-8").write(src)
    for n,sh in enumerate(cfg["shots"],1):
        sh=dict(sh,_models=[w for w in reel.Wd.MODELS if os.path.exists(os.path.join(mdir,w+".blend"))])
        jobs=[]
        for f in range(int(round(sh["_dur"]*reel.FPS))):
            sc,_,_,_,tm,cam=reel.build(sh,f/reel.FPS)
            jobs.append({"models":sc.models,"boxes":sc.boxes,"quads":sc.quads,"cam":cam,"time":tm,"sky":reel.Wd.SKY.get(tm,reel.Wd.SKY["day"]),"out":os.path.join(tmp,f"{n}_{f}.ok")})
        job=os.path.join(tmp,"job.json")
        json.dump({"model_dir":mdir,"w":64,"h":64,"engine":"CYCLES","frames":jobs},open(job,"w",encoding="utf-8"))
        r=subprocess.run([reel.find_blender(),"-b","--factory-startup","--python-exit-code","1","-P",script,"--",job],capture_output=True,text=True,errors="ignore")
        done=sum(os.path.exists(j["out"]) for j in jobs); ok=r.returncode==0 and done==len(jobs); bad+=not ok
        print(f"shot {n}: {'OK' if ok else 'FAIL'} {done}/{len(jobs)} frames",flush=True)
        if not ok: print("\n".join((r.stdout+r.stderr).strip().splitlines()[-8:]))
sys.exit(1 if bad else 0)
