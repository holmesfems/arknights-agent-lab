"""Partition using the scheduled action IDs alone. Never parse result logs here."""
from pathlib import Path
import sys, json, hashlib
sys.path.append(str(Path(__file__).resolve().parents[1]))
from seven_stage import CACHE, read

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

if __name__=="__main__":
    dest=Path(__file__).with_name('reserve.json')
    out={}
    for p in sorted((CACHE/'seven/attempts').glob("*/plan.json")):
        actions=read(p)["steps"]
        ids={s["id"] for s in actions}
        group="back" if "ines_back" in ids else "silver" if "silver_open" in ids else "excluded"
        out[p.parent.name]=dict(group=group,files={q.name:sha(q) for q in p.parent.glob("*.json")})
    with dest.open('x',encoding='utf8') as f:
        json.dump(out,f,indent=1)
    print(sha(dest))
