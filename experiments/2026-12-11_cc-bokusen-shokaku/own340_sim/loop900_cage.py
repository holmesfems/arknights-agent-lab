"""Offline paired tests of Tragodia S3. Fork after stone 10.

The checkpoint is an approximation from an earlier DP contract. The follow-up
uses the 900 DP rate, fixed 105 s DP and the observed 141 s kill. Report both
the raw lane model and the older correction, never pool their results.
"""
import argparse
import json
from collections import Counter
from functools import lru_cache
from math import dist
from multiprocessing import Pool
from pathlib import Path

from own340_sim.ethan145 import Stone10, events, move, p0, sim16, stone
from own340_sim.loop_lower import FasterRecovery
from own340_sim.replay340 import Passed29
from v2_sim import TRAG


class Lane(Stone10):
    # Suppress the inherited remap (5,0) -> (6,0) unless requested.
    aligned = True

    def advance(self, dt):
        if getattr(self, "observed_kill", True):
            return super().advance(dt)
        return super(Passed29, self).advance(dt)

    def device(self, a):
        if a.get("value") == "Stone" and 118 <= self.t < 204:
            q = tuple(a["pos"])
            if q in self.reserved() or self.t - self.last_stone < 3.9999 or not self.stock or self.dp < -3 or any(
                not e["air"] and dist(e["pos"], q) <= self.cfg["stone_occupancy"] for e in self.visible()
            ):
                self.record("missed_stone", pos=q)
                return
        if a.get("value") == "RemoveStone" and tuple(a["pos"]) not in self.stones:
            return
        return super().device(a)


@lru_cache(None)
def checkpoint():
    s = sim16(p0, 108602, 105.7, Lane)
    assert not s.errors and not s.leaks and s.t == 105.7
    return s


def trial(job):
    seed, t2, t3, shift, observed, end = job

    def prep(s):
        s.rec = FasterRecovery(s.rec.at, s.rec.phase)
        s.dp = 0
        s.aligned = not shift
        s.observed_kill = observed
        s.rng.seed(seed)

    times = {111.54: t2, 181.64: t3, 204.59: 204.6, 210: 209.7, 223.71: 223.85}
    ops = [dict(a, t=times.get(a["t"], a["t"])) for a in events(105.7, 238.5)]
    ops.extend([stone(141.39, 1, 0), stone(186.84, 1, 0)])
    ops.sort(key=lambda a: a["t"])
    b = checkpoint()
    samples = {}
    for t in (118.1, 134.5, 142.8, 157.4, 170.9, 179.5, 186.8, 193.2, 210.1, 225.1, 238.6):
        b = move(b, [a for a in ops if b.t < a["t"] <= t], t, prep if not samples else None)
        if b.errors or b.leaks:
            break
        samples[str(t)] = {i: [round(e["pos"][0], 2), round(e["pos"][1], 2), e["block"]]
                           for i, e in b.enemies.items() if e["name"] == "浪裏玄跳" and e["pos"][1] < 1.5}
        if t >= end:
            break
    log = [e for e in b.log if e["t"] > 105.7]
    return dict(seed=seed, second=t2, third=t3, correction=shift, kill=observed, t=b.t, k=b.kills,
                error=b.errors[0]["reason"] if b.errors else None, leak=b.leaks[0]["id"] if b.leaks else None,
                casts=[e["t"] for e in log if e["event"] == "skill" and e["name"] == TRAG],
                cages=[(e["t"], e["pos"], e["ids"]) for e in log if e["event"] == "capture"],
                missed=[(e["t"],e["pos"]) for e in log if e["event"] == "missed_stone"],
                samples=samples)


def report(rows):
    for opts in sorted({(r["second"], r["third"], r["correction"]) for r in rows}):
        data = [r for r in rows if (r["second"], r["third"], r["correction"]) == opts]
        reach = [sum(t in r["samples"] for r in data) for t in ("142.8","170.9","193.2","238.6")]
        cage = [sum(any(str(e[2]).endswith("@7,0") for e in r["samples"].get(t, {}).values())
                    for r in data) for t in ("118.1","134.5","142.8","157.4","170.9","179.5","193.2")]
        print(opts, len(data), "reach", reach, "7,0", cage,
              Counter((round(r["t"],1),r["error"]) for r in data if r["error"]).most_common(3),flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("label")
    cli.add_argument("seed", type=int)
    cli.add_argument("count", type=int)
    cli.add_argument("--times", nargs="+", type=float, default=[109.98, 110.5, 111.45, 112, 113])
    cli.add_argument("--third", type=float, default=0)
    cli.add_argument("--correction", action="store_true")
    cli.add_argument("--natural-kill", action="store_true")
    cli.add_argument("--end", type=float, default=238.6)
    cli.add_argument("--workers", type=int, default=3)
    opt = cli.parse_args()
    jobs = [(i,t,opt.third or max(180, round(t+70.1,3)),shift,not opt.natural_kill,opt.end)
            for i in range(opt.seed, opt.seed+opt.count) for t in opt.times
            for shift in ([False,True] if opt.correction else [False])]
    path = Path("../../tmp/cc/codex920") / f"cage900_{opt.label}.jsonl"
    results = []
    with path.open("x",encoding="utf8") as out, Pool(opt.workers) as pool:
        for r in pool.imap(trial,jobs):
            print(json.dumps(r, ensure_ascii=False),file=out,flush=True)
            results.append(r)
    report(results)
