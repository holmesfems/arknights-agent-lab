"""Conditional windows. No full-board state is inferred from the kill counter."""
from own340_sim.replay340 import build, sim16, Video2
from v2_sim import WANG, SILVER, T, MANTRA, KAL, ASC, TRAG, E


class Window(Video2):
    def __init__(self, p):
        super().__init__(p)
        self.stage.next_stamp = float("inf")
        self.swapped = True

    def spawn(self, i, key, route, *, wave=False):
        if i in self.include:
            super().spawn(i, key, route, wave=wave)


class Tail(Window):
    opening_dp = 16
    include = ()
    def __init__(self, p):
        super().__init__(p)
        self.used.update({SILVER:1, T:2, MANTRA:1})
        self.stock_sp.add(SILVER)
        self.kills = 28
        self.dp = 99
        self.shot = None

    def dispatch(self, a):
        if a.get("name") == SILVER and a["op"] == "deploy":
            self.dp = self.opening_dp
            # Last visible 2 -> 3 tick before the 13 DP refund.
            self.rec.phase = int((238.64 - 236.93)*200)
        super().dispatch(a)

    def advance(self, dt):
        super().advance(dt)
        if self.shot is None and self.t >= 246.42:
            self.shot = self.units.get(SILVER)
            self.record("coin_launch", target=SILVER)
        if self.shot and self.t >= 246.58:
            if self.units.get(SILVER) is self.shot:
                self.remove(SILVER, "death")
            self.record("coin_impact", dp=self.dp)
            self.shot = False


def tail(retreat=246.5, dp=16, stone=True):
    p = build()
    events = []
    for a in p["events"]:
        if a["op"] == "deploy" and a["name"] in (WANG, ASC, TRAG, E):
            events.append(a)
        elif 180 < a["t"] < 210 and a.get("name") in (ASC,TRAG):
            events.append(a)
        elif 238.64 <= a["t"] <= 262 and a.get("name") != KAL:
            t = a["t"]
            if a.get("name") == SILVER:
                t = dict(deploy=238.64, skill=238.75, retreat=retreat)[a["op"]]
            if a.get("name") == T and a["op"] == "deploy":
                t = max(t,retreat)
            events.append(dict(a,t=t))
    p["events"] = sorted(events,key=lambda a:a["t"])
    if not stone:
        p["events"] = [a for a in p["events"] if a.get("value") != "Stone"]
    class Scenario(Tail):
        opening_dp = dp
    return sim16(p,108524,263,Scenario)



class Flyers(Window):
    include = (42,43,44)

    def __init__(self, p):
        super().__init__(p)
        self.dp = 99
        self.stage.walls = frozenset({(3,2)})
        self.stage.ridges[(3,2)] = self.stage._ridge((3,2))


def flyers(at):
    p = build()
    events = [a for a in p["events"] if
              (a.get("name") == WANG and a["op"] == "deploy") or
              (a.get("name") == KAL and 191 < a["t"] < 239) or
              a["t"] in (200.87,229.44) and a.get("value") == "Stone"]
    if at:
        events.append(dict(t=at,op="device",value="Stone",pos=[8,3]))
    p["events"] = sorted(events,key=lambda a:a["t"])
    return sim16(p,108524,246.4,Flyers)
