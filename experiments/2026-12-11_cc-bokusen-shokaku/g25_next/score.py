"""Lock predictor and measures before reading second panel. One engine per process."""
from pathlib import Path
import argparse
import sys
import json
import subprocess
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.append(str(ROOT))
import g25_eval as ev
import g25_freeze as base
LOCK = HERE/"lock.json"
ev.OUT = HERE/"results"

def manifest():
    files = sorted({*HERE.glob("*.py"),*HERE.glob("battle*.json"),
                    HERE/"reserve.json",base.LOCK, ROOT/"g25_freeze.py"})
    return {p.relative_to(ROOT).as_posix():base.digest(p) for p in files}

def verify():
    base.verify()
    if manifest() != ev.read(LOCK):
        raise ValueError("secondary predictor or measurement code changed")

if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", choices=["seal","open","verify","development","validation","secondary"])
    p.add_argument("--old",action="store_true")
    args=p.parse_args()
    ev.OUT.mkdir(exist_ok=True)
    base.verify()
    if args.task=="seal":
        if (HERE/"secondary").exists():
            raise RuntimeError("already extracted")
        with LOCK.open("x",encoding="utf8") as f:
            json.dump(manifest(),f,indent=1)
    if args.task in ("seal","open","verify","secondary"):
        verify()
        print("Verified",base.digest(LOCK))
    if args.task=="open":
        subprocess.run([sys.executable,"-B","-X","utf8",str(HERE/"secondary.py"),"--after-freeze"],check=True)
    if args.task in ("development","validation","secondary"):
        if args.task=="secondary":
            ev.DATA=HERE
        ev.evaluate(args.task,args.old)
        import battle
        assert Path(battle.__file__).resolve().parent==(ROOT/"g25_old" if args.old else HERE)

