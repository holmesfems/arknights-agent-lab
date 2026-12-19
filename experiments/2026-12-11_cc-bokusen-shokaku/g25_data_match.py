"""Matched observation IDs for dev clock ablation. No hold-out data."""
from pathlib import Path
import argparse
import sys

from g25_eval import aggregate, read, save


def matched(old=False):
    root = Path(__file__).resolve().parent
    if old:
        sys.path.insert(0,str(root/"g25_old"))
    from battle import simulate
    base = root/"g25_data"
    folders = ("log","sync","onset")
    observed = {k:read(base/k/"observed.json") for k in folders}
    result = {k:{} for k in folders}
    keys = {}
    for name in observed["log"]:
        selected = {}
        for mode in folders:
            last = {r[0]:r for r in observed[mode][name]["observations"]}
            selected[mode] = {r[1]:r for r in last.values()}
        keys[name] = [key for key in selected["log"]
                      if all(key in d for d in selected.values())]
        for mode in folders:
            times = [selected[mode][key][0] for key in keys[name]]
            plan = read(base/mode/f"{name}.json")
            frames = simulate(plan,180,True,times)["frames"]
            table = {f["t"]:[f[k] for k in ("kills","dp","slots")] for f in frames}
            result[mode][name] = [
                (t, selected[mode][key][2:], table[t]) for key,t in zip(keys[name],times)]
    return dict(steps=keys,diagnostic=True,metrics={k:aggregate(v)["all"] for k,v in result.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", action="store_true")
    old = parser.parse_args().old
    save("clock_matched_"+("old" if old else "new")+".json",matched(old))
