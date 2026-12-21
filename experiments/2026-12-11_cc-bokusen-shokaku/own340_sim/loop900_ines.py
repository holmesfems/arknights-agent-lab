"""Compare the 136 s Ines tile using the same 136 s state within each pair.

Lane 5 is the raw model. Lane 6 is the existing filmed-lane correction.
Lane 7 is a sensitivity test of a first group one more tile to the right.
None of the three is an estimate of the frequency of a free tile in play.
"""
import argparse
from collections import Counter
from functools import lru_cache
import json
from multiprocessing import Pool
from pathlib import Path

from own340_sim.loop900_cage import Lane, FasterRecovery, events, move, p0, sim16, stone
from v2_sim import INES


class Formation(Lane):
    lane = 5
    adjusted = False

    def cage(self, pos, u, source=None):
        if self.lane != 5 and not self.adjusted and 111 < self.t < 143 and pos == (5, 0):
            self.adjusted = True
            for e in self.visible():
                if e["name"] == "浪裏玄跳" and abs(e["pos"][0]-5) < .5 and abs(e["pos"][1]) < .5:
                    e["pos"] = (float(self.lane), 0.)
            pos = (self.lane, 0)
        return super().cage(pos, u, source)


@lru_cache(None)
def start():
    b = sim16(p0, 108602, 105.7, Formation)
    assert not b.errors and not b.leaks and b.t == 105.7
    return b


def board(seed, lane, second):
    def fix(s):
        s.lane = lane
        s.rec = FasterRecovery(s.rec.at, s.rec.phase)
        s.dp = 0
        s.rng.seed(seed)

    ops = [dict(a,t=second) if a["t"] == 111.54 else a for a in events(105.7, 136.2)]
    return move(start(), ops, 136.2, fix)


def route(b, x, face, second, observed):
    times = {181.64: round(second+70.1, 3), 204.59: 204.6, 210: 209.7, 223.71: 223.85}
    y = 1 if face == "up" else 0
    ops = [dict(a, pos=[x,y], facing=face) if a.get("name")==INES and a["op"]=="deploy"
           else dict(a,t=times.get(a["t"],a["t"])) for a in events(136.2, 238.5)]
    ops.extend([stone(141.39,1,0), stone(186.84,1,0)])
    ops.sort(key=lambda a:a["t"])
    # The 136.2 checkpoint precedes Chilchuck's retreat at 136.37.
    # His current tile is freed in the same paused frame as the Ines drop.
    if (x,y) in b.reserved() and b.units["チルチャック"]["pos"] != (x,y):
        return {"blocked":True}
    s = move(b,[e for e in ops if e["t"]<=141.4],141.4,
             lambda a:setattr(a,"observed_kill",observed))
    hits = [e["target"] for e in s.log if e["t"]==136.37 and e["event"]=="hit" and e["source"]==INES]
    dp = next((e["after"]["dp"] for e in s.actions if e["action"]["t"]==138.11),None)
    result = dict(blocked=False, hits=hits, refund=dp, shadow=sorted(s.shadow),
                  writer_hp=round(s.enemies[29]["hp"]) if 29 in s.enemies else 0,
                  k141=s.kills, left={})
    if observed:
        for end in (145, 179.5, 193.2, 238.6):
            if s.errors or s.leaks:
                break
            s = move(s,[e for e in ops if s.t<e["t"]<=end],end)
            if s.t==end and not s.errors and not s.leaks:
                result["left"][str(end)]=round(min((e["pos"][0] for e in s.enemies.values()
                    if e["name"]=="浪裏玄跳" and abs(e["pos"][1])<.65),default=10),2)
    return dict(result,t=s.t,k=s.kills,leak=s.leaks[0]["id"] if s.leaks else None,
                error=s.errors[0]["reason"] if s.errors else None)


def compare(job):
    seed,lane,second,natural=job
    s=board(seed,lane,second)
    assert s.t==136.2 and not s.errors and not s.leaks, (s.t,s.errors,s.leaks)
    opts={"8L":(8,"left"),"6L":(6,"left"),"6R":(6,"right"),"7L":(7,"left"),"71U":(7,"up")}
    return dict(seed=seed,lane=lane,second=second,natural=natural,
                cages=[k for k in s.units if "檻" in k],dp=s.dp,
                rows={k:route(s,x,face,second,not natural) for k,(x,face) in opts.items()})


def report(rows):
    for lane in sorted(set(r["lane"]for r in rows)):
        g=[r for r in rows if r["lane"]==lane]
        for k in g[0]["rows"]:
            a=[r["rows"][k] for r in g if not r["rows"][k]["blocked"]]
            print(lane,k,len(a),"free of",len(g),"hits",Counter(len(x["hits"])for x in a),
                  "refund",Counter(x["refund"] for x in a),"23",sum(x["k141"]>=23 for x in a),
                  [sum(t in x["left"]for x in a)for t in ("145","179.5","193.2","238.6")],
                  Counter(x["error"]for x in a if x["error"]),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("label")
    cli.add_argument("seed",type=int)
    cli.add_argument("count",type=int)
    cli.add_argument("--times",nargs="+",type=float,default=[111.45])
    cli.add_argument("--lanes",nargs="+",type=int,default=[5,6,7])
    cli.add_argument("--workers",type=int,default=2)
    cli.add_argument("--natural",action="store_true")
    opt=cli.parse_args()
    jobs=[(i,l,t,opt.natural) for i in range(opt.seed,opt.seed+opt.count) for t in opt.times for l in opt.lanes]
    results=[]
    dst=Path("../../tmp/cc/codex920")/f"ines136_{opt.label}.jsonl"
    with dst.open("x",encoding="utf8")as f, Pool(opt.workers)as pool:
        for row in pool.imap(compare,jobs):
            results.append(row)
            print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
    report(results)
