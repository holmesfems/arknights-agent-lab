"""Replay measured input times without supplying observed DP or kills."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import random

from own340_sim.replay340 import ACTIONS, OUT, build, sim16, Video2

CHECKS = (50,100,141,187,200,238)


def replay(seed, mode):
    p = build()
    frames = {"legacy":0, "seven_left":9,
              "sample":random.Random(seed ^ 340).randint(6,11)}[mode]
    p["model"]["medic_windup_frames"] = frames
    b = sim16(p,seed,360,Video2)
    return p,b


def compare(b):
    actions = iter(b.actions)
    for r in ACTIONS:
        a = next((x for x in actions if x["action"]["t"] == r["game_t"] and x["action"]["op"] == ("device" if r["op"]=="withdraw_token" else r["op"])), None)
        if a is None:
            break
        dp = a["after"]["dp"]
        # The paused card cost precedes the shadow's on-hit income.
        if a["action"].get("name") == "イネス" and r["op"] == "deploy":
            dp = next((x["dp"] for x in b.log if x["event"]=="deploy" and
                       x["name"]=="イネス" and x["t"]==r["game_t"]),dp)
        yield [r["id"], r["game_t"], r["cost"], dp, dp-r["cost"]]


def trial(arg):
    seed, mode = arg
    p,b = replay(seed, mode)
    dp = list(compare(b))
    kills = [x for x in b.log if x["event"]=="kill" and x["id"]<57]
    dead = [[x["name"],x["t"]] for x in b.log if x["event"]=="death" and x["name"] in b.load]
    return dict(seed=seed,mode=mode,frames=p["model"]["medic_windup_frames"],
        t=b.t, dp_ok=sum(abs(x[-1])<=2 for x in dp), actions=len(dp),
        kills=[sum(x["t"]<=t for x in kills) if b.t>=t else None for t in CHECKS],
        deaths=dead, picks=[x["amount"] for x in b.log if x["event"]=="pick"],
        wall=any(x["op"]=="wall" and x["pos"]==(3,2) and x["t"]<61 for x in b.stage.events),
        wang=any(x["event"]=="deploy" and x["name"]=="ウァン" and x["t"]==25.4 for x in b.log),
        stone=any(x["event"]=="device" and x["t"]==25.4 for x in b.log),
        asc=any(x["event"]=="deploy" and x["name"]=="アスカロン" and x["t"]==72.12 for x in b.log),
        kill29=next((x["t"] for x in kills if x["id"]==29),None),
        error=b.errors[:1],leak=b.leaks[:1])


if __name__=="__main__":
    with ProcessPoolExecutor(4) as pool:
        for mode in ("seven_left","legacy","sample"):
            results=list(pool.map(trial,[(s,mode) for s in range(108524,108608)]))
            (OUT/(mode+".json")).write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding="utf8")
            print(mode,Counter(round(x["t"],2) for x in results),flush=True)
            best=max(results,key=lambda x:(x["t"],x["dp_ok"]))
            p,b=replay(best["seed"],mode)
            if mode=="seven_left":
                (OUT/"plan.json").write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding="utf8")
                with (OUT/"actions.csv").open("w",newline="",encoding="utf8") as f:
                    w=csv.writer(f)
                    w.writerow(["id","game_t","actual","sim","delta"])
                    w.writerows(compare(b))
