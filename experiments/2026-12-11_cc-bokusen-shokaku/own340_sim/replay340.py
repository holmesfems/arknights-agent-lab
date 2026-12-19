"""Offline only. Run from the experiment directory."""
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]),
                str(Path.home() / "Documents/Codex/2026-12-18/920/work")]
import v2_run
from v2_sim import Video2, sim16

CC = Path("../../tmp/cc")
OUT = Path("own340_sim")
ROWS = [json.loads(x) for x in (CC/"film/own340/index.jsonl").read_text(encoding="utf8").splitlines()]
ACTIONS = [r for r in ROWS if not r.get("error") and r["op"] in
           ("deploy", "skill", "retreat", "device", "withdraw_token")]


def build():
    p = json.loads(Path("v2_best_229.json").read_text(encoding="utf8"))["plan"]
    p["model"].update(own340=True, dp_bind=False, cage_route=0)
    # v2_best_229 supplies tiles and facings only. Swapped order at the
    # opening, two uses of stone 19's tile, early S3, no failed device taps.
    base = p["events"]
    order = [*range(9),10,9,*range(11,21),22,23,21,*range(24,63),
             *range(64,69),67,69,68,70,71,76,*range(72,76),*range(77,83),85,84,86]
    events = []
    for r, i in zip(ACTIONS, order, strict=True):
        a = dict(base[i], t=r["game_t"])
        assert a["op"] == ("device" if r["op"] == "withdraw_token" else r["op"]), (r,i)
        if i == 62:
            a["pos"] = [5,0]
        if i == 81:
            a["pos"] = [8,3]
        events.append(a)
    tail, _ = v2_run.convert_ops(json.loads((CC/"v2_ops.json").read_text(encoding="utf8")))
    events.extend(dict(a,t=max(238.64,a["t"])) for a in tail["events"]
                  if a["t"] >= 238.1 and not (a["t"] == 238.1 and a["op"] == "retreat"))
    return dict(p, events=events)



class ObservedLane(Video2):
    """Sensitivity test only. Use the occupied tile visible in the 287s frame."""
    aligned = False

    def cage(self, pos, u, source=None):
        if not self.aligned and 111 < self.t < 143 and pos == (5,0):
            self.aligned = True
            for e in self.visible():
                if e["name"] == "浪裏玄跳" and abs(e["pos"][0]-5)<.5 and abs(e["pos"][1])<.5:
                    self.record("lane_alignment", id=e["id"], origin=e["pos"])
                    e["pos"] = (6.,0.)
            pos = (6,0)
        super().cage(pos,u,source)


def aligned_plan():
    p = build()
    p["model"]["medic_windup_frames"] = 9
    drift = 0
    by_id = {}
    for r in ROWS:
        if r.get("bar") and r["game_t"] >= 157:
            drift = r["game_t"] - r["bar"]
        by_id[r["id"]] = drift
    for a,r in zip(p["events"],ACTIONS):
        if r["id"] == "s132_sail2_ret":
            a["t"] = 179.6  # 179.59 bar, preselect before the stamp
        elif r["id"] != "s133_chil3":
            a["t"] = round(a["t"]-by_id[r["id"]],2)
    return p


class Passed29(ObservedLane):
    """Condition on the filmed outcome, never use to estimate success rates."""
    def advance(self, dt):
        super().advance(dt)
        if self.t >= 141.3 and 29 in self.enemies:
            enemy = self.enemies[29]
            self.record("observed_outcome", id=29, hp=enemy["hp"])
            self.hit("実測条件", enemy, enemy["hp"]+1, "true")


def candidate(stone=209.8, bind=219.4, retreat=246.5, texas_ret=248.3):
    p = aligned_plan()
    for a in p["events"]:
        if a.get("value") == "Stone" and 204 < a["t"] < 205:
            a["t"] = stone
        if a.get("name") == "イーサン" and 229 < a["t"] < 230:
            a["t"] = bind
        if a["t"] == 246.5:
            a["t"] = retreat
        if a["t"] == 248.3:
            a["t"] = texas_ret
    p["events"].sort(key=lambda a:a["t"])
    return p
