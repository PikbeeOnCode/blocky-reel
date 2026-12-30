"""Measure audio/video sync in a rendered reel.
   python tests/audio_sync.py                              render a synthetic 10-shot episode and check it
   python tests/audio_sync.py episode/shots_1to5.json      measure that episode's out/reel.mp4
   python tests/audio_sync.py shots.json other/reel.mp4    measure another file against the same timeline
Offset = (where a voice file is heard) - (when it should start). + means late. Two ways of reading the audio:
  stamps:  samples placed by their timestamps, compared with the video frame's timestamp
  samples: samples counted in order (players/editors that ignore timestamps), compared with the episode timeline"""
import array, math, os, random, shutil, subprocess, sys, tempfile
import _cli
reel=_cli.reel; FF=reel.FF
RATE=8000; LIMIT=0.005                                   # seconds of offset allowed

def run(*a): return subprocess.run([FF,"-v","error",*a],capture_output=True,check=True).stdout
def pcm(path,*filters):
    return array.array("h",run("-i",path,"-map","0:a:0",*filters,"-ac","1","-ar",str(RATE),"-f","s16le","-"))
def timeline_pcm(path):                                  # samples placed by their timestamps, as a player does
    return pcm(path,"-af","aresample=async=1:min_hard_comp=0.001:first_pts=0")
def video_times(path):
    tb=1.0; out=[]
    for line in run("-i",path,"-map","0:v:0","-c","copy","-f","framecrc","-").decode().splitlines():
        if line.startswith("#tb"): n,d=line.split(":")[1].strip().split("/"); tb=int(n)/int(d)
        elif line and line[0]!="#": out.append(int(line.split(",")[2])*tb)
    return sorted(out)

def onset(heard,voice,expected,reach=0.4):
    """Time at which `voice` starts inside `heard`, by cross-correlating its loudest 0.25 s."""
    n=min(len(voice),RATE//4)
    at=max(range(0,len(voice)-n+1,n//4 or 1),key=lambda i:sum(v*v for v in voice[i:i+n]))
    t=voice[at:at+n]; lo=max(0,round((expected-reach)*RATE)+at); hi=min(len(heard)-n,round((expected+reach)*RATE)+at)
    energy=sum(v*v for v in heard[lo:lo+n]); best=(-2.0,lo)
    for i in range(lo,hi+1):
        score=sum(map(int.__mul__,t,heard[i:i+n]))/(math.sqrt(energy)+1)
        if score>best[0]: best=(score,i)
        if i+n<len(heard): energy+=heard[i+n]**2-heard[i]**2
    return (best[1]-at)/RATE

def measure(cfg,video):
    """[(shot, audio file, offset by stamps, offset by samples)] per line, the video frame times and the audio."""
    heard=timeline_pcm(video); ordered=pcm(video); frames=video_times(video); first=0; out=[]
    for n,sh in enumerate(cfg["shots"],1):
        for start,_,path,ln in sh["_lines"]:
            want=frames[first]+start; nominal=first/reel.FPS+start; voice=pcm(path)
            out.append((n,ln["audio"],onset(heard,voice,want)-want,onset(ordered,voice,nominal)-nominal))
        first+=int(round(sh["_dur"]*reel.FPS))
    return out,frames,heard

def report(rows):
    for n,name,a,b in rows: print(f"  shot {n:2d} {name:12s} stamps {a*1000:+7.1f} ms   samples {b*1000:+7.1f} ms")

fails=[]
def check(ok,name): print(("PASS " if ok else "FAIL ")+name); ok or fails.append(name)

def synthetic(tmp,silent=True):
    """Ten shots of seeded noise bursts in MP3 files, rendered by the real reel.render with tiny blank frames."""
    rnd=random.Random(1); os.makedirs(os.path.join(tmp,"audio")); shots=[]
    for i,length in enumerate((0.71,1.13,0.94,1.37,0.66,1.02,0.83,1.21,0.77,0.98),1):
        lines=[]
        for j in range(2 if i%3==0 else 1):
            name=f"s{i}_{j}.mp3"; raw=os.path.join(tmp,"n.raw")
            array.array("h",(rnd.randint(-9000,9000) for _ in range(int(44100*length)))).tofile(open(raw,"wb"))
            run("-y","-f","s16le","-ar","44100","-ac","1","-i",raw,os.path.join(tmp,"audio",name))
            lines.append({"audio":name,"speaker":"narrator"})
        shots.append({"set":"home","lines":lines})
    if silent: shots.insert(5,{"set":"home","lines":[]})            # a silent shot must stay silent
    path=os.path.join(tmp,"shots.json"); _cli.json.dump({"audio_dir":"audio","shots":shots},open(path,"w"))
    cfg,base=reel.load(path)
    from PIL import Image
    reel.E.W=reel.E.H=64
    reel.frames=lambda cfg,sh,times:(Image.new("RGB",(64,64)) for _ in times)
    reel.render(cfg,base)
    return cfg,os.path.join(base,"out","reel.mp4")

FLAGS=[a for a in sys.argv if a.startswith("--")]
def main():
    sys.argv=[a for a in sys.argv if a not in FLAGS]
    if len(sys.argv)>1:
        cfg,base=_cli.load(sys.argv,__doc__)
        video=sys.argv[2] if len(sys.argv)>2 else os.path.join(base,"out","reel.mp4")
        if not os.path.isfile(video): _cli.die(f"no rendered video at {video}")
        rows,frames,heard=measure(cfg,video)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            cfg,video=synthetic(tmp,"--no-silent" not in FLAGS); rows,frames,heard=measure(cfg,video)
    report(rows)
    total=sum(int(round(s["_dur"]*reel.FPS)) for s in cfg["shots"])
    worst=max(abs(v) for r in rows for v in r[2:])
    check(worst<=LIMIT,f"every line starts on time (worst {worst*1000:.1f} ms, limit {LIMIT*1000:.0f})")
    check(len(frames)==total,f"frame count {len(frames)}/{total}")
    bad=max(abs(t-i/reel.FPS) for i,t in enumerate(frames))
    check(bad<0.001,f"frame times match the timeline (worst {bad*1000:.2f} ms)")
    extra=len(heard)/RATE-total/reel.FPS
    check(abs(extra)<=1024/48000+0.001,f"audio length - video length = {extra*1000:+.1f} ms (limit one AAC frame)")
    if len(sys.argv)==1:                                 # pauses and the silent shot
        busy=[]; at=0.0
        for sh in cfg["shots"]:
            busy+=[(at+s-0.06,at+s+d+0.06) for s,d,_,_ in sh["_lines"]]; at+=sh["_dur"]
        loud=max((abs(v) for i,v in enumerate(heard) if not any(a<=i/RATE<=b for a,b in busy)),default=0)
        check(loud<200,f"pauses and silent shot are silent (peak {loud}/32767)")
    sys.exit(bool(fails))

if __name__=="__main__": main()
