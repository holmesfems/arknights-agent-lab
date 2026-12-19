"""Independent checks by Claude (review only; does not modify the lab).
Run from the experiment folder:  python -X utf8 review_out/review_check.py
"""
import copy, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import os
os.chdir(HERE)

from lab import load, snapshot, coverage, rank
from lab_routes import Tracks, DATA, TILES
from lab_team import timeline, area, allowed
from lab_sp import clock

R = {}


def rec(key, value):
    R[key] = value
    print(f"## {key}\n{json.dumps(value, ensure_ascii=False)[:1200]}\n")


def ids_all(tr):
    return list(tr.events)


# 1. arbitrary times on a recorded plan (incl. before start / after end)
p = load("water8")
tr = Tracks(p)
ids = ids_all(tr)
rec("n_spawns", len(ids))
for t in (0.0, 30.5, 99.99, 155.05, 200.0, 400.0, 2000.0):
    s = snapshot(p, t, tr, ids)
    rec(f"water8_t{t}", dict(dp=s["dp"], slots=s["slots_left"], units={k: [v["pos"], v["facing"], v["slot"]] for k, v in s["units"].items()}, n_enemies=len(s["enemies"]), errors=s["errors"]))
try:
    snapshot(p, -5, tr, ids)
    rec("negative_time", "accepted silently")
except Exception as e:
    rec("negative_time", repr(e))

# 2. change position / facing of an operator in a recorded plan
def variant_plan(base, name, pos=None, facing=None, after=0):
    q = copy.deepcopy(base)
    for e in q["events"]:
        if e["op"] == "deploy" and e["name"] == name and e["t"] >= after:
            if pos: e["pos"] = list(pos)
            if facing: e["facing"] = facing
    return q

base_cov = coverage(p, 100, 155.05, tr, ids)
rec("water8_cov_base", {k: base_cov[k] for k in ("union", "overlap", "elemental_pair")})
for facing in ("up", "down", "left", "right"):
    q = variant_plan(p, "マントラ", facing=facing)
    c = coverage(q, 100, 155.05, Tracks(q), ids)
    rec(f"mantra_facing_{facing}", {k: c[k] for k in ("union", "overlap", "elemental_pair")} | {"errors": c["errors"]})
# move to an illegal tile (banned (4,0)) and to an occupied tile
for pos in ((4, 0), (2, 3), (99, 99)):
    q = variant_plan(p, "マントラ", pos=pos)
    tl = timeline(q, 155.05)
    rec(f"mantra_pos_{pos}", dict(errors=tl["errors"][:3], mantra=tl["units"].get("マントラ", {}).get("pos")))

# 3. skill/loadout change and recompute
q = copy.deepcopy(p)
for e in q["events"]:
    if e["op"] == "skill" and e["name"] == "マントラ":
        e["slot"] = 1
c = coverage(q, 100, 155.05, Tracks(q), ids)
rec("mantra_skill1", {k: c[k] for k in ("union", "overlap", "elemental_pair")} | {"errors": c["errors"][:3]})
q["loadout"] = dict(q["loadout"], マントラ=1)
rec("mantra_skill1_sp", clock(q, 155.05)["units"].get("マントラ"))

# 4. a from-scratch plan unlike any recorded pattern (conditional mode)
def fresh(events, **kw):
    return dict(contract="five", events=events, **kw)

for label, evs in {
    "scratch_ok": [
        dict(t=1, op="deploy", name="イネス", pos=[3, 0], facing="right"),
        dict(t=20, op="deploy", name="ミュルジス", pos=[2, 2], facing="right"),
        dict(t=60, op="deploy", name="トラゴーディア", pos=[4, 1], facing="right", cost=32),
    ],
    "scratch_poor": [
        dict(t=1, op="deploy", name="マントラ", pos=[2, 1], facing="right"),
    ],
    "scratch_dup_tile": [
        dict(t=1, op="deploy", name="イネス", pos=[3, 0], facing="right"),
        dict(t=2, op="deploy", name="テキサス", pos=[3, 0], facing="right"),
    ],
}.items():
    pl = fresh(evs)
    tl = timeline(pl, 120)
    rec(label, dict(dp=tl["dp"], errors=tl["errors"], hist=[(h["t"], h["op"], h["name"], h["before"], h["after"]) for h in tl["history"]]))

# DP recovery sanity: idle from 12 DP, 0.25 DP/s -> 12 + 25 at t=100 ?
rec("dp_idle_100s", timeline(fresh([]), 100)["dp"])
rec("dp_idle_400s_cap", timeline(fresh([]), 400)["dp"])

# 5. SVG vs JSON consistency
s = snapshot(load("sealed30"), 155.05, Tracks(load("sealed30")), [30, 34])
from lab_svg import draw
out = HERE / "review_out" / "chk.svg"
draw(s, out)
svg = out.read_text(encoding="utf8")
names_in_svg = {n: (n in svg) for n in s["units"]}
rec("svg_names_present", names_in_svg)
rec("svg_text_snippets", re.findall(r"<text[^>]*>([^<]{1,40})</text>", svg)[:40])

# 6. determinism / not precomputed: perturb enemy speed and see exits move
import lab_routes
old = DATA["speed"]
tr1 = Tracks(p)
DATA["speed"] = old * 0.5
tr2 = Tracks(p)
DATA["speed"] = old
rec("exit_speed_halved", {i: [round(tr1.ends[i], 2), round(tr2.ends[i], 2)] for i in (0, 10, 30, 34)})

# 7. rank sensitivity to window
rec("rank_A", rank(load("ice"), Tracks(load("ice")), ids, 100, 120, "マントラ", 3)[:3])
rec("rank_B", rank(load("ice"), Tracks(load("ice")), ids, 140, 160, "マントラ", 3)[:3])

json.dump(R, open(HERE / "review_out" / "review_check.json", "w", encoding="utf8"), ensure_ascii=False, indent=1, default=str)
