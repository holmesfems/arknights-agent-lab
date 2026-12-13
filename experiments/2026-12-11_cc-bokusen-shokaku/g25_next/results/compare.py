"""Strict cross-check with both frozen snapshots, no evaluation labels needed."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from statistics import mean, pstdev

NEXT = Path(__file__).resolve().parents[1]
ROOT = NEXT.parent
sys.path.insert(0,str(NEXT))
sys.path.append(str(ROOT))
from score import verify
import battle
from g25_search import CASES
from g25_study import run

def strict(plan, condition, end):
    result = run(plan, condition, end)
    return battle.brief(result)

def earlier(label, end):
    command=[sys.executable, "-B", "-X", "utf8", str(ROOT/"battle.py"), label, "--until", str(end)]
    p=subprocess.run(command,capture_output=True,encoding="utf8")
    if p.returncode not in (0,2) or not p.stdout:
        raise RuntimeError(p.stderr)
    return json.loads(p.stdout)[label]

def compare(label,end):
    p=battle.load(label)
    current={k:strict(p,c,end) for k,c in CASES.items()}
    previous=earlier(label,end)
    all_runs=[previous,*current.values()]
    values=[x["score"]["defense"] for x in current.values() if x.get("valid")]
    complete=all(x.get("valid") for x in all_runs)
    return dict(original=previous, scenarios=current, n_valid=len(values),
                variants=len(current),all_valid=complete,
                victories=sum(x.get("valid") and x["outcome"]=="VICTORY" for x in current.values()),
                right_censored=sum(x.get("valid") and x["outcome"]=="TIMEOUT" for x in current.values()),
                valid_only=dict(mean=mean(values),sd=pstdev(values),worst=min(values),best=max(values)) if values else None,
                unanimous_victory=complete and all(x["outcome"]=="VICTORY" for x in all_runs))

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plans",nargs="+")
    cli.add_argument("--until",type=float,default=330)
    cli.add_argument("--out",type=Path)
    args=cli.parse_args()
    verify()
    out=json.dumps({k:compare(k,args.until) for k in args.plans},ensure_ascii=False,indent=1)
    if args.out:
        with args.out.open("x",encoding="utf8") as f:
            f.write(out+"\n")
    else:
        print(out)

