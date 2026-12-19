"""Compare the filmed upper lane with #229, using identical live costs and seeds."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import json
from pathlib import Path

from v2_run import result
from v2_sim import ASC, E, T, TRAG, MANTRA, fork34, simulate


def upper_lane(src, variant):
    p = deepcopy(src)
    if variant == "best":
        return p
    for a in p["events"]:
        if a["t"] == 219.4 and a.get("name") == E:
            a["t"] = 229.3
        if variant == "timing":
            continue
        if a["t"] == 142.6 and a.get("name") == E:
            a["pos"] = [5, 0]
        if a["t"] == 247.8 and a.get("name") == T:
            a["pos"] = [8, 0]
    if variant != "timing":
        p["model"].update(cage_route=2 if variant == "release" else 1, dp_bind=False)
        p["events"].append(dict(t=149.0, op="device", value="Stone", pos=[3, 0]))
    p["events"].sort(key=lambda a: a["t"])
    return p


def trace(args):
    src, variant, seed = args
    p = upper_lane(src, variant)
    focus = variant == "best" and seed in (108524, 108530)
    b = simulate(p, seed, end=252 if focus else 480)
    snapshot = None
    if focus and b.t == 252 and not b.errors and not b.leaks:
        snapshot = dict(kills=b.kills, stones=list(b.stones),
                        units={k: [u["pos"], u["active"]] for k, u in b.units.items()},
                        fish={i: dict(pos=e["pos"], hp=e["hp"], block=e["block"],
                                      bind=e["bind"], toxin=e.get("stacks_asc", 0),
                                      in_range=[n for n in (E, ASC, TRAG, MANTRA)
                                                if n in b.units and b.affected(e, b.units[n])])
                              for i, e in b.enemies.items() if i in (19, 26, 60)})
        b = fork34(b, p, 480)
    row = result(b)
    out = dict(seed=seed, t=b.t, leak=row["leak"], error=row["error"], snapshot=snapshot)
    if b.leaks:
        i = b.leaks[0]["id"]
        out["control"] = [e for e in b.log if e.get("id") == i and e["t"] >= 110
                          and e["event"] in ("block", "unblock", "ethan_bind", "slow", "burst")]
        out["skills"] = [(e["t"], e["name"]) for e in b.log if e["event"] == "skill"
                         and e.get("name") in (E, TRAG, ASC) and e["t"] > 140]
        out["hits_last_5s"] = Counter(e["source"] for e in b.log if e["event"] == "hit"
                                      and e.get("target") == i and e["t"] >= b.t-5)
    return out


def main():
    base = json.loads(Path("v2_best_229.json").read_text(encoding="utf8"))
    # All changes are after 142.5. Earlier terminal trials are unchanged.
    seeds = [x["seed"] for x in base["rows"] if x["t"] > 142.5]
    runs = {}
    with ProcessPoolExecutor(6) as pool:
        for mode in ("best", "timing", "film", "release"):
            rows = list(pool.map(trace, [(base["plan"], mode, s) for s in seeds]))
            if mode == "best":
                assert [x["t"] for x in rows] == [x["t"] for x in base["rows"] if x["seed"] in seeds]
            runs[mode] = rows
            print(mode, len(seeds), max(x["t"] for x in rows),
                  [sum(x["t"] >= t for x in rows) for t in (150, 187, 200, 250)],
                  Counter(x["error"]["reason"] if x["error"] else x["leak"]["id"]
                          if x["leak"] else "other" for x in rows))
    Path("v2_exit_232.json").write_text(json.dumps(runs, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
