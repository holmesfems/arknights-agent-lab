"""Separate the empirical funnel, conditional combat and resource checks."""
import json
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from own340_sim.replay340 import OUT, sim16, aligned_plan, ObservedLane, Passed29, candidate
from own340_sim.window340 import flyers, tail
from own340_sim.screen340 import CHECKS


def funnel(n=100000, bag=1.):
    # Estimation only. Independent conditional draws, no adjustment to enemy HP.
    # 16 runs reaching s62 through own505, 14 continued past s67, 9 past s70.
    # Use the requested 1/3 stamp failure and 1/5 #29 success as separate inputs.
    rng = random.Random(340)
    rates = [26/54,10/26,bag,2/3,9/14,1/5]
    counts = [0]*len(rates)
    for _ in range(n):
        for i,rate in enumerate(rates):
            if rng.random() >= rate:
                break
            counts[i] += 1
    return counts


def lane(seed, model=ObservedLane):
    b = sim16(aligned_plan(),seed,360,model)
    return dict(seed=seed,t=b.t, error=b.errors[:1], leak=b.leaks[:1],
                deaths=[(x["t"],x["name"]) for x in b.log if x["event"]=="death" and x["name"] in b.load],
                kills=[sum(x["event"]=="kill" and x["id"]<57 and x["t"]<=t
                           for x in b.log) if t<=b.t else None for t in CHECKS])


def passed(seed):
    return lane(seed,Passed29)


def continuation(at):
    b=sim16(candidate(at),108602,360,Passed29)
    return dict(stone=at,t=b.t,errors=b.errors,leak=b.leaks,
                kills=[sum(x["event"]=="kill" and x["id"]<57 and x["t"]<=t for x in b.log)
                       if t<=b.t else None for t in CHECKS],
                actions=[(x["action"]["t"],x["after"]["dp"]) for x in b.actions if x["action"]["t"]>200],
                events=[x for x in b.log if x["t"]>200 and x["event"] in
                        ("medic_impact","kill","coin","coin_miss","death","wait","bird_aim")])


def summary():
    data = dict(funnel=funnel(),half_bag=funnel(bag=.5),flyers=[],tail=[])
    for at in (205,209.8,None):
        b=flyers(at)
        data["flyers"].append(dict(stone=at,end=b.t,errors=b.errors,
            impacts=[(x["t"],x["targets"]) for x in b.log if x["event"]=="medic_impact"],
            hp={i:round(e["hp"]) for i,e in b.enemies.items()}))
    for ret,dp,stone in [(246.8,16,True),(246.5,16,True),(246.5,16,False),
                         (246.5,17,True),(246.5,18,True)]:
        b=tail(ret,dp,stone)
        data["tail"].append(dict(retreat=ret,dp=dp,stone=stone,errors=b.errors,
            actions=[(x["action"]["t"],x["before"]["dp"],x["after"]["dp"]) for x in b.actions
                     if x["action"]["t"]>=238],
            events=[x for x in b.log if x["t"]>=238 and x["event"] in
                    ("wait","skip","skill","income","death","coin_launch","coin_impact")]))
    seeds = [x["seed"] for x in json.loads((OUT/"seven_left.json").read_text(encoding="utf8"))
             if x["t"]==142.89]
    with ProcessPoolExecutor(3) as pool:
        data["lane"] = list(pool.map(lane,seeds))
        data["passed29"] = list(pool.map(passed,seeds))
        data["continuation"] = list(pool.map(continuation,[204.59,209.8]))
    (OUT/"windows.json").write_text(json.dumps(data, ensure_ascii=False,indent=1),encoding="utf8")


if __name__=="__main__":
    summary()
