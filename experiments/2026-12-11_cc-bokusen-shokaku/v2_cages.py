"""#236. Trace upper lane positions and the source of each cage attempt."""
from copy import deepcopy
import json
from pathlib import Path

from v2_sim import Video2, fork34, sim16


class Trace(Video2):
    def cage(self, pos, u, source=None):
        before = self.units.get(self.cage_name(pos))
        super().cage(pos, u, source)
        after = self.units.get(self.cage_name(pos))
        if pos[1] in (0, 1) and self.t >= 110:
            self.record("cage_attempt", pos=pos, source=source["id"] if source else None,
                        status="blocked" if not after else "new" if not before else
                               "replace" if before is not after else "retained",
                        caught=sorted(after["caught"]) if after else [])


def trace(p, seed):
    frames = []
    b = sim16(p, seed, 94, Trace)
    for t in (94, 98, 101, 104, 107, 110, 111.3, 111.9, 114, 116, 118, 121, 124, 127.5,
              128.4, 129.1, 132.1, 132.6, 134, 137.4, 139, 141, 142.5):
        if t > b.t:
            b = fork34(b, p, t)
        assert not (b.errors or b.leaks) and b.t == t
        frames.append(dict(t=t, enemies={i: dict(name=e["name"], pos=e["pos"],
                           nerve=e["nerve"], burst=e["burst"], block=e["block"])
                           for i, e in b.enemies.items() if i in (13, 19, 60, 66)},
                           cages={k: dict(hp=u["hp"], caught=sorted(u["caught"]))
                                  for k, u in b.units.items() if "檻" in k}))
    events = [e for e in b.log if e["t"] >= 90 and (
        e["event"] in ("cage_attempt", "cage_heal") or
        e["event"] == "burst" and e["id"] in (13, 19, 60, 66) or
        e["event"] in ("hit", "death", "block", "unblock") and "檻" in str(e))]
    direct = sim16(p, seed, 142.5, Trace)
    assert direct.log == b.log
    return dict(frames=frames, events=events)


if __name__ == "__main__":
    plan = json.loads(Path("v2_best_229.json").read_text(encoding="utf8"))["plan"]
    data = {seed: trace(deepcopy(plan), seed) for seed in (108524, 108530)}
    Path("v2_cages_236.json").write_text(json.dumps(data, ensure_ascii=False, indent=2),
                                         encoding="utf8")
