"""python reel.py check|stills|render shots.json"""
import array, functools, re, sys, json, os, math, random, subprocess, glob, hashlib, shutil, tempfile
from PIL import Image, ImageDraw
import imageio_ffmpeg
import engine as E, world as Wd

FF=imageio_ffmpeg.get_ffmpeg_exe(); FPS=24; GAP=0.3; AR=48000
NUM=str.maketrans("0123456789","०१२३४५६७८९")

def duration(path):
    r=subprocess.run([FF,"-i",path],capture_output=True,text=True,errors="ignore").stderr
    h,m,s=r.split("Duration: ")[1].split(",")[0].split(":"); return int(h)*3600+int(m)*60+float(s)

@functools.lru_cache(maxsize=None)
def envelope(path):
    """Loudness 0..1 for every video frame of a voice file."""
    raw=subprocess.run([FF,"-v","error","-i",path,"-ac","1","-ar","8000","-f","s16le","-"],capture_output=True).stdout
    a=array.array("h",raw[:len(raw)//2*2]); n=8000//FPS
    r=[math.sqrt(sum(v*v for v in a[i:i+n])/max(1,len(a[i:i+n]))) for i in range(0,len(a),n)]
    peak=sorted(r)[int(len(r)*0.95)] if r else 1
    return [min(1,v/(peak or 1)) for v in r]

def load(p):
    cfg=json.load(open(p,encoding="utf-8")); base=os.path.dirname(os.path.abspath(p)); errs=[]
    for i,sh in enumerate(cfg["shots"],1):
        if sh["set"] not in Wd.SETS: errs.append(f"shot {i}: unknown set {sh['set']}")
        for a in sh.get("actors",[]):
            for key,ok in(("who",Wd.CAST),("pose",Wd.POSES),("mood",Wd.MOODS),("prop",Wd.PROPS)):
                if key in a and a[key] not in ok: errs.append(f"shot {i}: unknown {key} {a[key]}")
        sh["_no"]=i; errs+=ref_errors(sh)
        t=0; sh["_lines"]=[]
        for ln in sh["lines"]:
            f=os.path.join(base,cfg.get("audio_dir","."),ln["audio"])
            if not os.path.exists(f): errs.append(f"shot {i}: missing audio {ln['audio']}"); continue
            d=duration(f); sh["_lines"].append((t,d,f,ln)); t+=d+GAP
        sh["_dur"]=math.ceil(max(t,1)*FPS)/FPS
    if cfg.get("quality","medium") not in QUALITY: errs.append("quality must be draft, medium or high")
    if errs: sys.exit("FIX THESE:\n"+"\n".join(errs))
    return cfg,base

@functools.lru_cache(maxsize=None)
def speech(path):
    """[(start,end)] of the parts of a voice file that are not silent (pauses of 0.2 s or more)."""
    r=subprocess.run([FF,"-i",path,"-af","silencedetect=n=-35dB:d=0.2","-f","null","-"],capture_output=True,text=True,errors="ignore").stderr
    total=duration(path)
    starts=[max(0,float(x)) for x in re.findall(r"silence_start: (-?[0-9.]+)",r)]
    ends=[float(x) for x in re.findall(r"silence_end: ([0-9.]+)",r)]+[total]
    out=[]; at=0.0
    for a,b in zip(starts,ends):
        if a-at>0.08: out.append((at,a))
        at=b
    if total-at>0.08: out.append((at,total))
    return tuple(out) or ((0.0,total),)

def phrases(text,limit=22):
    """Split at sentence and comma punctuation first, then at words. Returns [(phrase, ends_at_punctuation)]."""
    out=[]
    for clause in re.findall(r"[^,।.!?…]+[,।.!?…]*",text):
        words=clause.split()
        if not words: continue
        n=math.ceil(len(" ".join(words))/limit); target=len(" ".join(words))/n; cur=""
        for i,w in enumerate(words):
            if cur and (len(cur)+1+len(w)>limit or (len(cur)>=target*0.8 and len(" ".join(words[i:]))>4)):
                out.append((cur,False)); cur=w
            else: cur=(cur+" "+w).strip()
        out.append((cur,clause.rstrip()[-1] in ",।.!?…"))
    i=0                                             # join very short phrases so none just flashes by
    while i<len(out)-1:
        joined=out[i][0]+" "+out[i+1][0]
        if min(len(out[i][0]),len(out[i+1][0]))<8 and len(joined)<=limit: out[i:i+2]=[(joined,out[i+1][1])]
        else: i+=1
    return out

def caption_plan(text,segments):
    """[(start,end,phrase)] inside one voice file. Time is spread over the spoken parts only,
    and a break at punctuation snaps to a real pause when one is close. An estimate, not word alignment."""
    parts=phrases(text)
    if not parts: return []
    lens=[len(p) for p,_ in parts]; voiced=sum(b-a for a,b in segments)
    pauses=[]; v=0
    for a,b in segments[:-1]: v+=b-a; pauses.append(v)
    cuts=[0.0]; used=-1
    for i in range(len(parts)-1):
        guess=voiced*sum(lens[:i+1])/sum(lens)
        if parts[i][1]:
            near=[(abs(q-guess),j) for j,q in enumerate(pauses) if j>used and abs(q-guess)<0.9 and q>cuts[-1]+0.2]
            if near: used=min(near)[1]; guess=pauses[used]
        cuts.append(max(guess,cuts[-1]+0.2))
    cuts.append(voiced)
    def real(t,starting):                       # voiced time -> file time
        for a,b in segments:
            if t<b-a-1e-6 or (not starting and t<=b-a+1e-6): return a+t
            t-=b-a
        return segments[-1][1]
    times=[(real(cuts[i],True),real(cuts[i+1],False)) for i in range(len(parts))]
    plan=[]
    for i,((x,y),(p,_)) in enumerate(zip(times,parts)):
        nxt=times[i+1][0] if i+1<len(times) else None
        end=nxt if nxt is not None and nxt-y<0.35 else y+0.15     # no flicker in tiny gaps, gone in real pauses
        plan.append((x,max(end,x+0.25),p))
    return plan

def fit(im,maxw=960):
    return im if im.width<=maxw else im.resize((maxw,int(im.height*maxw/im.width)),Image.LANCZOS)

def paste(img,im,cx,cy):
    img.paste(im,(int(cx-im.width/2),int(cy-im.height/2)),im)

QUALITY={"draft":0.5,"medium":2/3,"high":1.0}

def scale_of(cfg):
    s=cfg.get("scale",QUALITY[cfg.get("quality","medium")])
    return (int(E.W*s)//2*2)/E.W

def actor_ids(actors):
    """Stable id per actor: its "id", else its model name, numbered in list order (boy#1, boy#2) if the shot has several."""
    total={}; seen={}; ids=[]
    for a in actors: total[a["who"]]=total.get(a["who"],0)+1
    for a in actors:
        w=a["who"]; seen[w]=seen.get(w,0)+1
        ids.append(a["id"] if "id" in a else w if total[w]==1 else f"{w}#{seen[w]}")
    return ids

def find_actor(actors,ref):
    """Index of the actor a speaker/badge/camera reference means, or None if unknown or ambiguous."""
    if ref is None: return None
    ids=actor_ids(actors)
    if ref in ids: return ids.index(ref)
    same=[i for i,a in enumerate(actors) if a["who"]==ref]     # old JSON and SKILL.md refer by model name
    return same[0] if len(same)==1 else None

def ref_errors(sh):
    """Problems with actor ids and with everything that refers to an actor: speakers, badges, camera."""
    at=f"shot {sh.get('_no','?')}"; acts=sh.get("actors",[])
    if not all("who" in a for a in acts): return [f"{at}: every actor needs \"who\""]
    ids=actor_ids(acts)
    errs=[f"{at}: two actors have the same id '{x}'" for x in dict.fromkeys(ids) if ids.count(x)>1]
    refs=[(f"line {j} speaker",l["speaker"]) for j,l in enumerate(sh.get("lines",[]),1) if l.get("speaker") not in(None,"narrator")]
    refs+=[(f"badge {j} over",b.get("over")) for j,b in enumerate(sh.get("badges",[]),1)]
    cam=sh.get("camera")
    if isinstance(cam,str) and ":" in cam and cam.partition(":")[2]: refs.append(("camera",cam.partition(":")[2]))
    for where,r in refs:
        if find_actor(acts,r) is not None: continue
        same=[ids[i] for i,a in enumerate(acts) if a["who"]==r]
        if r is None: errs.append(f"{at}: {where} is missing")
        elif len(same)>1: errs.append(f"{at}: {where} '{r}' is ambiguous, {len(same)} actors use that model. Use one of: {', '.join(same)}")
        else: errs.append(f"{at}: {where} '{r}' matches no actor. Actors in this shot: {', '.join(ids) or 'none'}")
    return errs

def auto_camera(sh):
    """camera: "wide" | "medium" | "close:<actor id>" -> framing that keeps actors inside 9:16."""
    spec=sh.get("camera","medium"); acts=sh.get("actors",[])
    if not isinstance(spec,str): return spec
    kind,_,who=spec.partition(":")
    pts=[]; only=find_actor(acts,who) if who else None
    if who and only is None: sys.exit(f"camera '{spec}': unknown or ambiguous actor")
    for i,a in enumerate(acts):
        if a.get("background") or (who and i!=only): continue
        for x,z in (a["at"],a.get("to",a["at"])): pts.append((x,z,Wd.CAST[a["who"]]["scale"]))
    if not pts: sys.exit(f"camera '{spec}': no matching actor")
    lo=min(x-2*s for x,z,s in pts); hi=max(x+2*s for x,z,s in pts)
    front=max(z for x,z,s in pts); tall=max(7.2*s for x,z,s in pts); cx=(lo+hi)/2
    if kind=="close":
        sat=only is not None and acts[only].get("pose")=="sit"
        y=(4.8-(1.45 if sat else 0))*pts[0][2]; d=max(9*pts[0][2],6); look=[cx,y,front]
    else:
        d=max((hi-lo)/2/0.172, tall/0.5, 14)*(1.2 if kind=="wide" else 1.0); look=[cx,tall*0.52,front]
    pos=[cx,look[1]+d*0.07,front+d]
    return {"pos":pos,"look":look,"pos_to":[cx,look[1]+d*0.06,front+d*0.95]}

def build(sh,t):
    errs=ref_errors(sh)                        # also guards callers that skip load()
    if errs: raise ValueError("; ".join(errs))
    p=min(1,t/sh["_dur"]); p=p*p*(3-2*p)
    cam=auto_camera(sh); lerp=lambda k:[a+(b-a)*p for a,b in zip(cam[k],cam.get(k+"_to",cam[k]))]
    camera=E.Camera(tuple(lerp("pos")),tuple(lerp("look")),cam.get("fov",38))
    cur=next((l for l in reversed(sh["_lines"]) if t>=l[0]),None)
    speaking=cur[3].get("speaker") if cur and t<cur[0]+cur[1] else None
    level=0.0
    if speaking:
        e=envelope(cur[2]); i=int((t-cur[0])*FPS); level=e[i] if i<len(e) else 0.0
    actors=sh.get("actors",[]); ids=actor_ids(actors); talker=find_actor(actors,speaking)
    spots=[]                                                       # where everyone is at this moment
    for a in actors:
        x,z=a["at"]
        if "to" in a: x+=(a["to"][0]-x)*min(1,t/sh["_dur"]); z+=(a["to"][1]-z)*min(1,t/sh["_dur"])
        spots.append((x,z))
    sc=E.Scene()
    if sh.get("_models"): sc.use_models=sh["_models"]
    Wd.SETS[sh["set"]](sc); anchors={}
    for i,a in enumerate(actors):
        x,z=spots[i]; who=a["who"]; look=0.0
        if talker is not None and talker!=i and a.get("pose")!="walk" and not a.get("background"):   # turn to the speaker
            sx,sz=spots[talker]; want=math.atan2(sx-x,(sz-z)+2.5)
            look=max(-0.6,min(0.6,want-math.radians(a.get("yaw",0))))
        Wd.character(sc,who,(x,0,z),math.radians(a.get("yaw",0)),a.get("pose","idle"),a.get("mood","neutral"),t,
                     talk=level if talker==i else 0.0, speaking=talker==i, look=look, head=math.radians(a.get("head",0)), prop=a.get("prop"))
        anchors[ids[i]]=(x,Wd.MODELS[who]["top"] if who in sc.use_models else 7.5*Wd.CAST[who]["scale"],z)
    tm=sh.get("time","day")
    return sc,camera,anchors,cur,tm,{"pos":lerp("pos"),"look":lerp("look"),"fov":cam.get("fov",38)}

def flat(sc,camera,tm):
    return E.render(sc,camera,Wd.SKY.get(tm,Wd.SKY["day"]),Wd.LIGHT.get(tm,(1,1,1)))

def overlay(img,sh,t,camera,anchors,cur):
    for b in sh.get("badges",[]):
        if t<b.get("from",0) or t>b.get("until",999): continue
        i=find_actor(sh.get("actors",[]),b["over"])
        if i is None: continue
        v=camera.view(anchors[actor_ids(sh["actors"])[i]])
        if v[2]<1: continue
        x,y=camera.proj(v); x/=E.SS; y/=E.SS
        txt=fit(E.text_img("तिमी #"+str(b["number"]).translate(NUM),64,(255,236,90),sw=0),360)
        pop=min(1,(t-b.get("from",0))*6+.4)
        card=Image.new("RGBA",(txt.width+60,txt.height+44),(0,0,0,0))
        ImageDraw.Draw(card).rounded_rectangle([0,0,card.width-1,card.height-1],24,fill=(25,25,35,235),outline=(255,236,90,255),width=5)
        card.alpha_composite(txt,(30,22))
        card=card.resize((int(card.width*pop),int(card.height*pop)),Image.LANCZOS)
        x=max(card.width/2+20,min(E.W-card.width/2-20,x)); y=max(card.height/2+100,y)
        paste(img,card,x,y)
    if cur:
        start,_,path,ln=cur
        if ln.get("text"):
            for x,y,phrase in caption_plan(ln["text"],speech(path)):
                if x<=t-start<y: paste(img,fit(E.text_img(phrase,76)),E.W/2,E.H*0.83); break
    return img

def find_blender():
    c=[os.environ.get("BLENDER"),shutil.which("blender")]
    c+=sorted(glob.glob(r"C:\Program Files\Blender Foundation\*\blender.exe"),reverse=True)
    for d in "CDEF":
        c+=[d+r":\Program Files\blender.exe"]+sorted(glob.glob(d+r":\Program Files\Blender*\**\blender.exe",recursive=True),reverse=True)
    c+=["/Applications/Blender.app/Contents/MacOS/Blender"]
    for p in c:
        if p and os.path.exists(p): return p
    sys.exit("Blender not found. Install it, or set BLENDER to the full path of blender.exe")

def frames(cfg,sh,times):
    """Yield finished frames (3D + badges + captions) for one shot."""
    if cfg.get("renderer")!="blender":
        for t in times:
            sc,camera,anchors,cur,tm,_=build(sh,t)
            yield overlay(flat(sc,camera,tm),sh,t,camera,anchors,cur)
        return
    mdir=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","assets","models")
    sh=dict(sh,_models=[w for w in Wd.MODELS if cfg.get("models",True) and os.path.exists(os.path.join(mdir,w+".blend"))])
    with tempfile.TemporaryDirectory() as tmp:
        jobs=[]; keep=[]
        for i,t in enumerate(times):
            sc,camera,anchors,cur,tm,cam=build(sh,t)
            jobs.append({"models":sc.models,"boxes":sc.boxes,"quads":sc.quads,"cam":cam,"time":tm,"sky":Wd.SKY.get(tm,Wd.SKY["day"]),"out":os.path.join(tmp,f"f{i:05d}.png")})
            keep.append((camera,anchors,cur))
        job=os.path.join(tmp,"job.json")
        json.dump({"model_dir":mdir,"w":int(E.W*scale_of(cfg)),"h":int(E.H*scale_of(cfg)),"engine":cfg.get("engine"),"samples":cfg.get("samples",32),"denoise":cfg.get("denoise",False),"frames":jobs},open(job,"w",encoding="utf-8"))
        here=os.path.dirname(os.path.abspath(__file__)); log=os.path.join(tmp,"blender.log")
        with open(log,"w") as lf:
            code=subprocess.run([find_blender(),"-b","--factory-startup","--python-exit-code","1","-P",os.path.join(here,"blender_scene.py"),"--",job],stdout=lf,stderr=lf).returncode
        if code or not os.path.exists(jobs[-1]["out"]): sys.exit("Blender failed:\n"+open(log,errors="ignore").read()[-3000:])
        for t,j,(camera,anchors,cur) in zip(times,jobs,keep):
            yield overlay(Image.open(j["out"]).convert("RGB").resize((E.W,E.H)),sh,t,camera,anchors,cur)

def check(cfg):
    total=sum(s["_dur"] for s in cfg["shots"])
    print(f"OK: {len(cfg['shots'])} shots, {total:.1f}s")

def stills(cfg,base):
    out=os.path.join(base,"out"); os.makedirs(out,exist_ok=True)
    ims=[im.resize((360,640)) for s in cfg["shots"] for im in frames(cfg,s,[s["_dur"]*k for k in(.1,.5,.95)])]
    sheet=Image.new("RGB",(1080,640*(len(ims)//3)))
    for i,im in enumerate(ims): sheet.paste(im,((i%3)*360,(i//3)*640))
    p=os.path.join(out,"stills.jpg"); sheet.save(p,quality=88); print("wrote",p)

def episode_audio(shots,path):
    """Write the voice track of the whole episode as raw float stereo PCM, exactly as long as the video.
    Every line is placed by its position on the episode timeline, so no error can add up across shots."""
    size=8                                                  # bytes per stereo float sample
    edges=[0]
    for sh in shots: edges.append(edges[-1]+int(round(sh["_dur"]*FPS))*(AR//FPS))
    track=bytearray(edges[-1]*size)
    for sh,first,end in zip(shots,edges,edges[1:]):
        starts=[first+round(l[0]*AR) for l in sh["_lines"]]
        for a,stop,line in zip(starts,starts[1:]+[end],sh["_lines"]):
            r=subprocess.run([FF,"-v","error","-i",line[2],"-af",f"aresample={AR},aformat=channel_layouts=stereo","-f","f32le","-"],capture_output=True)
            if r.returncode: sys.exit(f"ffmpeg could not decode {line[2]}:\n"+r.stderr.decode(errors="ignore")[-1000:])
            pcm=r.stdout[:(min(stop,end)-a)*size]            # never past the next line or the end of the shot
            track[a*size:a*size+len(pcm)]=pcm
    with open(path,"wb") as f: f.write(track)

def render(cfg,base):
    out=os.path.join(base,"out"); os.makedirs(out,exist_ok=True); parts=[]
    here=os.path.dirname(os.path.abspath(__file__))
    code=b"".join(open(f,"rb").read() for f in sorted(glob.glob(os.path.join(here,"*.py"))+glob.glob(os.path.join(here,"..","assets","models","*.blend"))))
    for i,sh in enumerate(cfg["shots"],1):
        key=hashlib.md5(code+json.dumps({k:v for k,v in sh.items() if k not in("_lines","_no")},ensure_ascii=False).encode()
                        +str((cfg.get("renderer"),cfg.get("models"),cfg.get("engine"),cfg.get("samples"),scale_of(cfg))).encode()+b"".join(open(l[2],"rb").read() for l in sh["_lines"])).hexdigest()[:8]
        part=os.path.join(out,f"shot{i:02d}_{key}.mp4"); parts.append(part)
        if os.path.exists(part): print("cached shot",i); continue
        n=int(round(sh["_dur"]*FPS)); inputs=[]; flt=[]
        for j,(s,d,f,_) in enumerate(sh["_lines"],1):
            inputs+=["-i",f]; ms=int(s*1000)
            flt.append(f"[{j}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{j}]")
        k=len(flt)
        if k: flt.append("".join(f"[a{j}]" for j in range(1,k+1))+f"amix=inputs={k}:normalize=0,apad,atrim=0:{sh['_dur']}[a]")
        else: flt.append(f"anullsrc=r={AR}:cl=stereo,atrim=0:{sh['_dur']}[a]")
        cmd=[FF,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{E.W}x{E.H}","-r",str(FPS),"-i","-",*inputs,
             "-filter_complex",";".join(flt),"-map","0:v","-map","[a]","-c:v","libx264","-preset","veryfast","-crf","20",
             "-pix_fmt","yuv420p","-c:a","aac","-ar","48000",part+".tmp.mp4"]
        pr=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for im in frames(cfg,sh,[f/FPS for f in range(n)]): pr.stdin.write(im.convert("RGB").tobytes())
        pr.stdin.close()
        if pr.wait(): sys.exit(f"ffmpeg failed on shot {i}")
        os.replace(part+".tmp.mp4",part); print("rendered shot",i,flush=True)
    # The video is stream-copied. The shots' own AAC is dropped (its priming and padding add up when joined):
    # the voice files are assembled again as one PCM track and encoded once.
    final=os.path.join(out,"reel.mp4"); lst=os.path.join(out,"list.txt")
    with tempfile.TemporaryDirectory() as tmp:
        entries=[]                               # video-only copies: an AAC track would shift the video's start by 21 ms
        for i,(p,sh) in enumerate(zip(parts,cfg["shots"]),1):
            silent=os.path.join(tmp,f"v{i:04d}.mp4")
            subprocess.run([FF,"-y","-loglevel","error","-i",p,"-map","0:v","-c","copy",silent],check=True)
            entries.append(f"file '{os.path.basename(silent)}'\nduration {int(round(sh['_dur']*FPS))/FPS:.6f}\n")
        joined=os.path.join(tmp,"list.txt")
        with open(joined,"w",encoding="utf-8") as f: f.write("".join(entries))
        with open(lst,"w",encoding="utf-8") as f: f.write("".join(f"file '{os.path.basename(p)}'\n" for p in parts))  # record of the shots used
        track=os.path.join(tmp,"episode.f32"); episode_audio(cfg["shots"],track)
        subprocess.run([FF,"-y","-loglevel","error","-f","concat","-safe","0","-i",joined,"-f","f32le","-ar",str(AR),"-ac","2","-i",track,
                        "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac",final+".tmp.mp4"],check=True)
    os.replace(final+".tmp.mp4",final)
    print("DONE",final)

if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1] not in("check","stills","render"): sys.exit(__doc__)
    cfg,base=load(sys.argv[2])
    if sys.argv[1]=="check": check(cfg)
    elif sys.argv[1]=="stills": stills(cfg,base)
    else: render(cfg,base)
