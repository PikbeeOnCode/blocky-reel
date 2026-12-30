"""4 frames from every shot, one row per shot (needs Blender).
   python tests/stills_multi.py episode/shots_1to5.json  -> tests/out/<name>_multi.jpg"""
import os, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import _cli
reel=_cli.reel; from PIL import Image
cfg,_=_cli.load(sys.argv,__doc__); cfg.update(renderer="blender",scale=0.3)
if "--cycles" in sys.argv: cfg.update(engine="CYCLES",samples=8)
sheet=Image.new("RGB",(270*4,480*len(cfg["shots"])))
for r,sh in enumerate(cfg["shots"]):
    for c,im in enumerate(reel.frames(cfg,sh,[round(sh["_dur"]*k*reel.FPS)/reel.FPS for k in(.08,.37,.66,.95)])): sheet.paste(im.resize((270,480)),(c*270,r*480))
    print("shot",r+1,"done",flush=True)
os.makedirs(os.path.join(ROOT,"tests","out"),exist_ok=True)
p=os.path.join(ROOT,"tests","out",os.path.splitext(os.path.basename(sys.argv[1]))[0]+"_multi.jpg"); sheet.save(p,quality=90); print("wrote",p)
