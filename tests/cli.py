"""Bad command lines give a message and exit code 2, not a traceback.   python tests/cli.py"""
import os, subprocess, sys, tempfile
HERE=os.path.dirname(os.path.abspath(__file__))
fails=[]
with tempfile.TemporaryDirectory() as tmp:
    broken=os.path.join(tmp,"broken.json"); open(broken,"w").write('{"shots": [,]}')
    other=os.path.join(tmp,"other.json"); open(other,"w").write('[1,2]')
    cases=(("no argument",[],"Usage"),("missing file",[os.path.join(tmp,"nope.json")],"no such file"),
           ("invalid JSON",[broken],"invalid JSON"),("wrong structure",[other],"not an episode file"))
    for script in ("captions.py","overlap.py","blender_check.py","stills_multi.py","audio_sync.py"):
        for name,args,words in cases:
            if script=="audio_sync.py" and not args: continue          # no argument = run the synthetic test
            r=subprocess.run([sys.executable,os.path.join(HERE,script),*args],capture_output=True,text=True,errors="ignore")
            ok=r.returncode==2 and words in r.stderr and "Traceback" not in r.stderr
            print(("PASS " if ok else "FAIL ")+f"{script}: {name} (exit {r.returncode})"); ok or fails.append(name)
sys.exit(bool(fails))
