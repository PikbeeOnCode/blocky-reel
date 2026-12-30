"""Shared command-line handling for the test scripts: import path, usage and readable file errors."""
import json, os, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,".agents","skills","blocky-reel","scripts")); sys.dont_write_bytecode=True
import reel

def die(message):
    """Bad input: explain on stderr and exit 2."""
    print("ERROR: "+message,file=sys.stderr); sys.exit(2)

def load(argv,usage):
    """reel.load() for argv[1], with a clear message instead of a traceback."""
    if len(argv)<2 or argv[1].startswith("-"): die("missing JSON path\n\nUsage:\n"+usage)
    path=argv[1]
    if not os.path.isfile(path): die(f"no such file: {path}")
    try:
        with open(path,encoding="utf-8") as f: data=json.load(f)
    except json.JSONDecodeError as e: die(f"invalid JSON in {path}: line {e.lineno}, column {e.colno}: {e.msg}")
    except (OSError,UnicodeDecodeError) as e: die(f"cannot read {path}: {e}")
    shots=data.get("shots") if isinstance(data,dict) else None
    if not isinstance(shots,list) or not all(isinstance(s,dict) and "set" in s and isinstance(s.get("lines"),list) for s in shots):
        die(f"{path} is not an episode file: it needs a \"shots\" list, each shot with \"set\" and \"lines\"")
    return reel.load(path)
