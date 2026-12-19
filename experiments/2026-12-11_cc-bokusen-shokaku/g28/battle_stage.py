"""Dynamic JP 05-01 geometry and stage effects. All times are battle seconds."""
from functools import lru_cache
from heapq import heappop, heappush
from math import dist, inf, isfinite
from pathlib import Path

from lab_routes import DATA, TILES, RULES, cell
from seven_stage import Board, adjacent, read

BOARD = Board.from_tiles(TILES)
KEY = {v["name"]: k for k, v in DATA["enemies"].items()}
GOALS = [p for p, tile in TILES.items() if tile["tileKey"] == "tile_end"]
DEFAULTS = read(Path(__file__).with_suffix(".json"))
FISH, HEAVY, THIEF = "浪裏玄跳", "抜山", "雲中墨賊・蝕"
SOLDIER, COURIER, WRITER = "操戈", "餉事", "挟潮・来"
EPS = 1e-8


@lru_cache(maxsize=8192)
def path(p, q, walls):
    if q in walls:
        return ()
    return tuple(BOARD.route(p, q, walls) or ())


@lru_cache(maxsize=2048)
def ground_path(p, q, walls):
    # Avoid granting an artificial victory by sealing a lane permanently.
    # When no clear detour exists approximate a ridge as cost 1000.
    if route := path(p, q, walls):
        return route
    queue = [(0, p, (p,))]
    visited = set()
    while queue:
        weight, node, steps = heappop(queue)
        if node in visited:
            continue
        visited.add(node)
        if node == q:
            return steps
        for n in adjacent(node):
            tile = TILES.get(n)
            if (tile and tile["passableMask"] == "ALL" and
                    tile["tileKey"] not in ("tile_hole", "tile_forbidden")):
                heappush(queue, (weight + (1000 if n in walls else 1), n, (*steps, n)))
    return ()


@lru_cache(maxsize=2048)
def shortcuts(nodes, walls):
    """Allow a diagonal across an open 2x2, never cut a blocked corner."""
    result = []
    i = 0
    while i < len(nodes):
        x, y = nodes[i]
        result.append((x, y))
        if i + 2 < len(nodes):
            a, b = nodes[i + 2]
            if (abs(a - x) == abs(b - y) == 1 and
                    all(p not in walls and TILES.get(p, {}).get("passableMask") == "ALL"
                        and TILES[p]["tileKey"] not in ("tile_hole", "tile_forbidden")
                        for p in ((a, y), (x, b), (a, b), (x, y)))):
                i += 1
        i += 1
    return tuple(result)


def bend(steps,origin,advance,trimmed=False,local=False):
    # Preserve checkpoint indices. Approach a long straight leg on the tangent
    # to the inner obstacle, keeping 0.5-advance clearance at the first corner.
    before=origin
    delta=0.
    for j in range(len(steps)-1):
        op,p,done=steps[j]
        kind,q,_=steps[j+1]
        if op!='MOVE':
            before=None
            continue
        if before is not None and done is None and kind=='MOVE':
            incoming=tuple(b-a for a,b in zip(before,p))
            outgoing=tuple(b-a for a,b in zip(p,q))
            if (dist(before,p)==1 and dist(p,q)==1 and 0 in incoming and 0 in outgoing
                    and sum(x*y for x,y in zip(incoming,outgoing))==0):
                end=j+1
                while end+1<len(steps) and steps[end][2] is None and steps[end+1][0]=='MOVE':
                    vector=tuple(b-a for a,b in zip(steps[end][1],steps[end+1][1]))
                    if not all(0<=a*b<=1 for a,b in zip(vector,outgoing)) or not all(
                            (a==0)==(b==0) for a,b in zip(vector,outgoing)):break
                    end+=1
                target=steps[end][1]
                length=dist(p,target)
                # A nominal two-cell leg can be shortened by diagonal entry.
                # Keep the original tangent clearance on that cropped leg.
                # On a cropped two-cell run, test steering toward the next
                # full tile instead of extending a tangent to the far bend.
                if local and abs(length-(2-advance))<EPS:
                    start=tuple(x-advance*d for x,d in zip(p,incoming))
                    steps[j]=("MOVE",start,None)
                    delta+=dist(start,q)-advance-dist(p,q)
                    before=start
                    continue
                if length < (2-advance-EPS if trimmed else 2):
                    before=p
                    continue
                entry=advance*length/(length-advance)
                start=tuple(x-entry*d for x,d in zip(p,incoming))
                delta+=dist(start,target)-entry-length
                for h in range(j,end):
                    old=steps[h][1]
                    f=dist(old,target)/length
                    steps[h]=('MOVE',tuple(x-entry*d*f for x,d in zip(old,incoming)),None)
        before=steps[j][1]
    return delta


class BaseStage:
    """State belongs to one run. Spawn order breaks simultaneous occupancy ties."""

    def __init__(self, options=None):
        cfg = self.cfg = {
            **DEFAULTS, **{k: RULES[k] for k in
                          ("stamp_first", "period", "stamp_stun", "camp_count")},
        }
        if unknown := (options or {}).keys() - cfg.keys():
            raise ValueError(f"unknown stage options {sorted(unknown)}")
        cfg.update(options or {})
        if options and "wall_hits" in options and "wall_hp" not in options:
            cfg["wall_hp"] = 0
        if any(not isfinite(cfg[k]) or cfg[k] < 0
               for k, v in DEFAULTS.items() if type(v) in (float, int)):
            raise ValueError("nonfinite or negative stage parameter")
        if cfg["fish_contention"] not in ("reserve", "wait"):
            raise ValueError("fish_contention must be reserve or wait")
        if not (all(type(cfg[k]) is int and cfg[k] >= 0 for k in ("wall_hits", "wall_block"))
                and isfinite(cfg["wall_hp"]) and cfg["wall_hp"] >= 0):
            raise ValueError("invalid wall durability or capacity")
        if cfg["swim_rule"] not in ("reachable", "surface"):
            raise ValueError("swim_rule must be reachable or surface")
        if min(cfg["period"], cfg["swim_seconds"]) <= 0:
            raise ValueError("stage durations must be positive")
        self.glyphs = BOARD.glyphs.copy()
        for item in cfg["glyphs"]:
            p = tuple(item["pos"])
            if p not in self.glyphs or item["value"] not in BOARD.glyphs.values():
                raise ValueError("invalid initial glyph")
            self.glyphs[p] = item["value"]
        self.walls = frozenset(map(tuple, cfg["walls"]))
        self.ridges = {p: self._ridge(p) for p in self.walls}
        self.next_stamp = cfg["stamp_first"]
        self.pending_print = inf
        self.camps = []
        self.hand = self.knife = None
        self.hand_ready = self.now = 0
        self.events = []
        self.choices = []
        self.swimmers = {}
        self.sealed = set()
        self.removed = set()
        self.unsupported = set()

    def _log(self, t, op, **fields):
        self.events.append(dict(t=round(t, 5), op=op, **fields))

    def state(self):
        return dict(glyphs=[[x, y, g] for (x, y), g in self.glyphs.items()],
                    ridges=[(p, u["hp"]) for p, u in self.ridges.items()],
                    walls=sorted(self.walls), next_stamp=self.next_stamp, hand=self.hand)

    def _ridge(self, p):
        return dict(name="山@%d,%d" % p, pos=p, ridge=True,
                    hp=self.cfg["wall_hp"] or self.cfg["wall_hits"])

    def strike(self, u, enemy, atk, t):
        """Conditional durability models. No hit or HP threshold inferred from proximity."""
        p = u["pos"]
        if self.ridges.get(p) is not u or not atk:
            return
        amount = max(.05*atk, atk-self.cfg["wall_defense"]) if self.cfg["wall_hp"] else 1
        u["hp"] = max(0, u["hp"] - amount)
        self._log(t, "wall_hit", id=enemy, pos=p, amount=amount, remaining=u["hp"])
        if not u["hp"]:
            glyph = self.glyphs.get(p)
            self._erase(p, t)
            # A destroyed ridge and an extracted/stolen glyph are distinct.
            # Opt in from R7 only; frozen replays keep the old rule.
            if getattr(self, 'keep_mountain_glyph', False) and glyph == 'Highland':
                self.glyphs[p] = glyph
                self._log(t, "glyph_retained", pos=p, glyph=glyph)

    def device(self, pos, glyph, t=None):
        """Validate glyph/inventory. The caller separately checks DP and tile occupants."""
        p = tuple(pos)
        t = self.now if t is None else t
        glyph = {"財": "Fortune", "山": "Highland", "兵": "Camp", "刀": "Knife"}.get(glyph, glyph)
        if self.knife or t + EPS < self.hand_ready or p not in self.glyphs:
            return False
        if glyph == "Knife":
            if self.hand or self.glyphs[p] in ("Empty", "Fish"):
                return False
            self.knife = (t + self.cfg["knife_delay"], p)
        elif glyph in ("Camp", "Highland", "Fortune"):
            if self.hand != glyph or self.glyphs[p] != "Empty":
                return False
            self.glyphs[p] = glyph
            self.hand = None
            self.hand_ready = t + .5
            self._log(t, "write", pos=p, glyph=glyph)
        else:
            return False
        return True

    def _erase(self, p, t):
        self.glyphs[p] = "Empty"
        if p in self.walls:
            self.walls = self.walls - {p}
            self.ridges.pop(p, None)
            self.removed.add(p)
            self._log(t, "wall_removed", pos=p)

    def start(self, e):
        r = e["route"]
        if isinstance(r, int):
            r = DATA["routes"][r]
        e.update(pos=tuple(r["start"]), air=r["mode"] == "FLY",
                 hidden=False, stolen=False, stealing=False,
                 _speed=DATA["speed"] * DATA["enemies"][KEY[e["name"]]]["base"]["move_speed"],
                 _steps=list(r["steps"]) + [["MOVE", r["end"]]],
                 _wait=0, _lock=0, _swim=False, _last=None, _scan=e.get("t", 0)+1)
        self._rebuild(e)

    # Optional continuous entry into an open diagonal. Keep checkpoints,
    # waits and the starting point of a resumed partial edge intact.
    diagonal_entry = 0.
    diagonal_exit = False
    open_leg = False
    inset_turn = False
    trimmed_leg = False
    local_turn = False
    continuous_turns = False
    rejoin_motion = False


    def _early_diagonals(self, steps, origin):
        advance = self.diagonal_entry
        adjustment = 0.
        previous = origin
        for j in range(len(steps)-1):
            op, corner, done = steps[j]
            if op != "MOVE":
                previous = None
                continue
            kind, target, _ = steps[j+1]
            if previous and done is None and kind == "MOVE" and dist(previous,corner) == 1:
                incoming = tuple(y-x for x,y in zip(previous,corner))
                outgoing = tuple(y-x for x,y in zip(corner,target))
                if (all(abs(d)==1 for d in outgoing)
                        and sum(a*b for a,b in zip(incoming,outgoing))==1):
                    start = tuple(y-d*advance for y,d in zip(corner,incoming))
                    steps[j] = ("MOVE", start, None)
                    adjustment += dist(start,target)-advance-dist(corner,target)
            previous = steps[j][1]
        return adjustment

    @staticmethod
    def _leave_diagonals(steps, origin, diagonals, margin, open_walls=None, inset_turn=False, local=False):
        """Turn inside the last diagonal cell and aim along the next straight run."""
        delta = 0.
        if not 0 < margin < .5:
            return delta
        for j in diagonals:
            op, corner, done = steps[j]
            if done is not None or j+1 == len(steps) or steps[j+1][0] != "MOVE":
                continue
            prev = steps[j-1][1] if j else origin
            incoming = tuple(a-b for a,b in zip(corner,prev))
            direction = tuple(a-b for a,b in zip(steps[j+1][1],corner))
            if (sorted(map(abs,direction)) != [0,1] or
                    sum(a*b for a,b in zip(direction,incoming)) <= 0):
                continue
            end = j+1
            while end+1 < len(steps) and steps[end][2] is None and steps[end+1][0] == "MOVE":
                if tuple(a-b for a,b in zip(steps[end+1][1],steps[end][1])) != direction:
                    break
                end += 1
            target = steps[end][1]
            # A single straight tile between a diagonal and another bend.
            # Test the chord only inside a completely open 2x3 rectangle.
            if (open_walls is not None and j and end == j+1 and steps[end][2] is None
                    and end+1 < len(steps) and steps[end+1][0] == "MOVE"
                    and abs(sum(map(abs,incoming))-2-margin) < EPS
                    and abs(sum(a*b for a,b in zip(direction,incoming))-1) < EPS):
                turn = tuple(a-b for a,b in zip(steps[end+1][1],target))
                start_tile = cell(prev)
                if (sorted(map(abs,turn)) == [0,1]
                        and sum(a*b for a,b in zip(turn,direction)) == 0
                        and sum(a*b for a,b in zip(turn,incoming)) > 0
                        and all((x,y) not in open_walls
                                and TILES.get((x,y),{}).get("passableMask") == "ALL"
                                and TILES[x,y]["tileKey"] not in ("tile_hole","tile_forbidden")
                                for x in range(min(start_tile[0],target[0]),max(start_tile[0],target[0])+1)
                                for y in range(min(start_tile[1],target[1]),max(start_tile[1],target[1])+1))):
                    # Experimental second turn inside the open rectangle.
                    # Follow the outgoing edge toward the next mandatory cell,
                    # keeping the same clearance as on diagonal entry.
                    if inset_turn:
                        exit_point = steps[end+1][1]
                        apex = tuple(x + margin*(a-b) for x,a,b in zip(corner,direction,turn))
                        steps[j] = ("MOVE",apex,None)
                        # Extend only through a free, collinear partial leg.
                        # Never shift a checkpoint or cross a terrain boundary.
                        if (local and steps[end+1][2] is None and end+2<len(steps)
                                and steps[end+2][0]=="MOVE"
                                and all(abs(y-x-(1-margin)*d)<EPS for x,y,d in
                                        zip(exit_point,steps[end+2][1],turn))
                                and all(tile not in open_walls
                                        and TILES.get(tile,{}).get("passableMask")=="ALL"
                                        and TILES[tile]["tileKey"] not in ("tile_hole","tile_forbidden")
                                        for tile in (cell(exit_point),cell(steps[end+2][1])))):
                            far=steps[end+2][1]
                            for h in (1,2):
                                steps[j+h]=("MOVE",tuple(a+(b-a)*h/3 for a,b in zip(apex,far)),None)
                            delta+=dist(apex,far)-dist(apex,exit_point)-dist(exit_point,far)
                        else:
                            steps[end] = ("MOVE",tuple((a+b)/2 for a,b in zip(apex,exit_point)),None)
                        delta += (dist(prev,apex)+dist(apex,exit_point)
                                  -dist(prev,corner)-dist(corner,target)-dist(target,exit_point))
                        continue
                    steps[j] = ("MOVE",tuple((a+b)/2 for a,b in zip(prev,target)),None)
                    delta += dist(prev,target)-dist(prev,corner)-dist(corner,target)
                    continue
            fraction = margin/max(map(abs,incoming))
            start = tuple(a-fraction*b for a,b in zip(corner,incoming))
            delta += dist(start,target)-dist(start,corner)-dist(corner,target)
            steps[j] = ("MOVE",start,None)
            # Preserve intermediate cells for terrain changes and pull bookkeeping.
            for h in range(j+1,end):
                weight = (h-j)/(end-j)
                steps[h] = ("MOVE",tuple(a+(b-a)*weight for a,b in zip(start,target)),None)
        return delta

    def _rebuild(self, e):
        """Compile remaining checkpoints. Newly placed ridges can invalidate waypoints."""
        p = cell(e["pos"])
        steps = []
        remaining = 0
        for i, (kind, v) in enumerate(e["_steps"]):
            if kind == "MOVE":
                q = tuple(v)
                nodes = (p, q) if e["air"] else ground_path(p, q, self.walls)
                if self.cfg["ground_shortcuts"] and not e["air"]:
                    nodes = shortcuts(nodes, self.walls)
                if not nodes:
                    if i == len(e["_steps"]) - 1:
                        steps.append(("NO_PATH", None, i))
                        remaining += 1000
                    continue
                # A released blocker must not walk backwards after destruction.
                # Keep the legacy grid-centre approximation on other reroutes.
                if not steps and dist(e["pos"], p) > EPS:
                    offset = dist(e["pos"], p)
                    if (len(nodes) > 1 and nodes[1] in e.get("_walls", ()) and
                            offset + dist(e["pos"], nodes[1]) <= dist(p, nodes[1]) + EPS):
                        remaining -= offset
                    else:
                        steps.append(("MOVE", p, None))
                        remaining += offset
                for node in nodes[1:]:
                    steps.append(("MOVE", node, i if node == q else None))
                    remaining += dist(p, node)
                    p = node
                if len(nodes) == 1:
                    steps.append(("MOVE", q, i))
            else:
                steps.append((kind, v, i))
                if kind == "APPEAR_AT_POS":
                    p = tuple(v)
        if self.diagonal_entry and self.cfg["ground_shortcuts"] and not e["air"]:
            if self.diagonal_exit:
                diagonals = [i for i,(op,q,_) in enumerate(steps)
                             if op == "MOVE" and (not i or steps[i-1][0] == "MOVE")
                             and all(abs(x-y)==1 for x,y in zip(q,steps[i-1][1] if i else e["pos"]))]
            remaining += self._early_diagonals(steps,e["pos"])
            if self.diagonal_exit:
                remaining += self._leave_diagonals(steps,e["pos"],diagonals,self.diagonal_entry,
                                                    self.walls if self.open_leg else None, self.inset_turn, self.local_turn)
            if self.continuous_turns:
                remaining += bend(steps, e["pos"], self.diagonal_entry, self.trimmed_leg, self.local_turn)
        e.update(_path=steps[::-1], remaining=remaining, _walls=self.walls, _done=-1)

    def _reroute(self, e):
        e["_steps"] = e["_steps"][e["_done"] + 1:]
        self._rebuild(e)

    def _terrain_changed(self, e):
        # Opening a shortcut doesn't invalidate an in-progress edge. Finish
        # that edge, then choose the next direction at its endpoint. A newly
        # blocked route still requires an immediate collision check.
        if self.cfg["finish_step"] and self.walls < e["_walls"] and e["_path"]:
            kind, node, _ = e["_path"][-1]
            if (kind == "MOVE" and node not in e["_walls"]
                    and dist(e["pos"], cell(e["pos"])) > EPS):
                return
        if self.cfg["local_repath"]:
            # Equivalent walk with unchanged checkpoints: keep continuous
            # position, avoiding a snap caused by a distant ridge.
            revised = e.copy()
            self._reroute(revised)
            new = [(k, v) for k, v, _ in reversed(revised["_path"])]
            old = [(k, v) for k, v, _ in reversed(e["_path"])]
            if new == old or (new and new[0] == ("MOVE", cell(e["pos"])) and new[1:] == old):
                e["_walls"] = self.walls
                return
        self._reroute(e)
        if self.continuous_turns:
            self._resume_edge(e, self.rejoin_motion)

    @staticmethod
    def _resume_edge(e, rejoin=False):
        # Rerouting back down the current edge must not visit its far end.
        path = e["_path"]
        if len(path) < 2 or path[-1][2] is not None:
            return
        op, p, _ = path[-1]
        kind, q, _ = path[-2]
        if op != "MOVE" or kind != "MOVE" or p != cell(e["pos"]):
            return
        d = dist(e["pos"], p)
        if d > EPS and d + dist(e["pos"], q) <= dist(p, q) + EPS:
            path.pop()
            e["remaining"] -= 2*d
        elif rejoin and not e.get("air"):
            # A diagonal approach can leave the actor off the new axis.
            # The shortcut stays within two adjacent cells and preserves q.
            dx, dy = q[0]-p[0], q[1]-p[1]
            if (abs(dx), abs(dy)) not in ((1, 0), (0, 1)):
                return
            x, y = e["pos"]
            if (x-p[0])*dx + (y-p[1])*dy > EPS:
                path.pop()
                e["remaining"] += dist(e["pos"], q) - d - 1

    def _enter(self, e, p, now):
        if e["name"] == WRITER and dist(e["pos"], p) > self.cfg["write_radius"] + EPS:
            return
        if e["name"] == FISH and dist(e["pos"], p) > self.cfg["dive_radius"] + EPS:
            return
        if p == e["_last"]:
            return
        e["_last"] = p
        glyph = self.glyphs.get(p)
        # Hypothesis: at a contested glyph, use an adjacent vacant glyph
        # toward the next waypoint, without pushing the earlier fish out.
        if (self.cfg["adjacent_vacancy"] and glyph == "Fish" and e["name"] == FISH
                and self.cfg["fish_contention"] == "wait" and self.cfg["swim"]
                and not e.get("block") and now + EPS >= e["_lock"]):
            goal = next((tuple(v) for k,v in e["_steps"] if k == "MOVE"), None)
            route = path(p, goal, self.walls) if goal else ()
            candidates = [(len(r), n) for n in adjacent(p)
                          if n not in self.sealed and self.glyphs.get(n) == "Empty"
                          and (r := path(n,goal,self.walls)) and len(r)<len(route)]
            if candidates:
                self._dive(e, min(candidates)[1], now)
                return
        if glyph == "Empty":
            if e["name"] == WRITER and not e.get("_written"):
                self.glyphs[p] = "Camp"
                e["_written"] = True
                self._log(now, "write", pos=p, glyph="Camp", id=e["id"])
            elif (e["name"] == FISH and not e.get("block") and p not in self.sealed
                  and self.cfg["swim"] and now + EPS >= e["_lock"]
                  and dist(e["pos"], p) <= self.cfg["dive_radius"] + EPS):
                self._dive(e, p, now)

    def _scan(self, e, now):
        """Thieves check once per second, including while stationary."""
        if not e["hidden"] and not e["stolen"] and not e["stealing"]:
            if self.glyphs.get(cell(e["pos"])) not in (None, "Empty", "Fish"):
                e.update(stealing=True, _theft=now, _taken=False)
        e["_scan"] = now + 1

    def _dive(self, e, p, now):
        e.pop("swing", None)
        e["block"] = None
        self.glyphs[p] = "Fish"
        self.swimmers[p] = e
        e.update(pos=p, hidden=True, _swim=True,
                 _hop=now+self.cfg["swim_seconds"]+self.cfg["entry_delay"])
        self._reroute(e)
        self._log(now, "dive", id=e["id"], pos=p)

    def _surface(self, e, p, now, printed):
        self.glyphs[e["pos"]] = "Empty"
        self.swimmers.pop(e["pos"])
        lock = self.cfg["print_lock" if printed else "normal_lock"]
        e.update(pos=p, hidden=False, _swim=False, _last=p,
                 _lock=now+lock if self.cfg["redive"] else inf)
        self._reroute(e)
        self._log(now, "surface", id=e["id"], pos=p, printed=printed)

    def _hop(self, e):
        now, p = e["_hop"], e["pos"]
        q = next(tuple(v) for k, v in e["_steps"] if k == "MOVE")
        # A dive triggers on cell entry, sometimes before the waypoint centre.
        if p == q:
            e["_steps"].pop(0)
            q = next((tuple(v) for k, v in e["_steps"] if k == "MOVE"), p)
        forbidden = self.walls | {n for n, g in self.glyphs.items() if g not in ("Fish", "Empty")}
        choices = []
        if self.cfg["swim_rule"] == "surface":
            forbidden = self.walls
        x, y = p
        for idx, n in enumerate(((x-1,y), (x+1,y), (x,y+1), (x,y-1))):
            if (n in forbidden or n in self.sealed or self.glyphs.get(n) == "Fish" or
                    TILES.get(n, {}).get("passableMask") != "ALL" or
                    TILES[n]["heightType"] != "LOWLAND" or
                    TILES[n]["tileKey"] in ("tile_fence", "tile_fence_bound", "tile_hole", "tile_forbidden")):
                continue
            if route := path(n, q, forbidden):
                # A competing swimmer may occupy the only forward neighbour.
                # A route through the departure tile would undo this hop.
                if self.cfg["fish_contention"] == "wait" and p in route:
                    continue
                choices.append((len(route), n not in self.glyphs, idx, n))
        self.choices.append(dict(t=now, id=e["id"], origin=p, goal=q,
                  occupied=sorted(n for n in adjacent(p) if self.glyphs.get(n)=="Fish"),
                  ranked=sorted(choices), rule=self.cfg["swim_rule"]))
        e["_hop"] += self.cfg["swim_seconds"]
        if not choices:
            self._log(now, "swim_wait", id=e["id"], pos=p)
            return
        n = min(choices)[-1]
        if self.glyphs.get(n) != "Empty":
            self._surface(e, n, now, False)
            return
        self.glyphs[p] = "Empty"
        self.swimmers.pop(p)
        self.glyphs[n] = "Fish"
        self.swimmers[n] = e
        e.update(pos=n, _last=n)
        self._reroute(e)
        self._log(now, "swim", id=e["id"], pos=n)

    def move(self, e, t, dt, factor):
        """Advance through [t-dt,t]. A block stops walking, not a checkpoint timer."""
        now = t - dt
        if e["name"] == THIEF and not e["stolen"] and t + EPS >= e["_scan"]:
            at = max(now, e["_scan"])
            if at > now + EPS and self._advance(e, at, now, factor):
                return True
            self._scan(e, at)
            now = at
        return self._advance(e, t, now, factor)

    def _advance(self, e, t, now, factor):
        while now < t - EPS:
            if e["_swim"]:
                if e["_hop"] > t + EPS:
                    break
                now = e["_hop"]
                self._hop(e)
                continue
            if e["stealing"]:
                p = cell(e["pos"])
                if (not e["_taken"] and t + EPS >= e["_theft"] + self.cfg["thief_delay"]
                        and self.glyphs.get(p) not in ("Empty", "Fish", None)):
                    self._erase(p, t)
                    e["_taken"] = True
                    self._log(t, "steal", pos=p, id=e["id"])
                now = max(now, e["_theft"] + self.cfg["thief_duration"])
                if now > t + EPS:
                    break
                e.update(stealing=False, stolen=e["_taken"])
                continue
            if e["_wait"] > EPS:
                d = min(t-now, e["_wait"])
                e["_wait"] -= d
                now += d
                continue
            if e["_walls"] != self.walls and not e["air"]:
                self._terrain_changed(e)
            if not e["_path"]:
                return True
            kind, v, done = e["_path"][-1]
            if kind == "MOVE":
                a = e["pos"]
                length = dist(a, v)
                speed = e["_speed"] * factor * (self.cfg["thief_speed"] if e["stolen"] else 1)
                if speed <= 0 and length > EPS:
                    break
                d = min(t-now, length / speed) if speed else 0
                ds = d*speed
                if ds + EPS >= length:
                    e["pos"] = v
                else:
                    e["pos"] = (a[0]+(v[0]-a[0])*ds/length, a[1]+(v[1]-a[1])*ds/length)
                e["remaining"] = max(0, e["remaining"] - ds)
                now += d
                if e["name"] in (FISH, WRITER):
                    self._enter(e, cell(e["pos"]), now)
                if e["_swim"] or ds + EPS < length:
                    continue
            elif kind == "WAIT_FOR_SECONDS":
                e["_wait"] = v
            elif kind == "DISAPPEAR":
                e["hidden"] = True
            elif kind == "APPEAR_AT_POS":
                e.update(pos=tuple(v), hidden=False)
                if e["name"] in (FISH, WRITER):
                    self._enter(e, e["pos"], now)
            elif kind == "NO_PATH":
                break
            else:
                raise ValueError(kind)
            e["_path"].pop()
            if done is not None:
                e["_done"] = done
        return not e["_path"] and not e["_swim"] and e["_wait"] <= EPS

    def exit(self, e):
        if e["name"] != COURIER:
            return []
        return [dict(op="dp", amount=self.cfg["courier_dp"]),
                dict(op="spawn", enemy=KEY[FISH], route=self.cfg["branch_route"])]

    def _summon(self, pos, name, t, effects):
        valid = [r for q in GOALS if (r := ground_path(pos, q, self.walls))]
        if not valid:
            self._log(t, "unreachable", pos=pos, name=name)
            return
        route = dict(start=pos, end=min(valid, key=len)[-1], mode="WALK", steps=[])
        effects.append(dict(op="spawn", enemy=KEY[name], route=route))

    def _print(self, t, es, allies, effects):
        blockers = [cell(e["pos"]) for e in es if e["name"] == HEAVY and not e["hidden"]]
        if self.cfg["ally_suppresses"]:
            blockers.extend(tuple(a["pos"]) for a in allies if a.get("suppresses", True))
        active = self.glyphs.keys() - self.walls - BOARD.suppressed(blockers)
        self._log(t, "print", blocked=sorted(BOARD.suppressed(blockers)))
        for p in sorted(active, key=lambda n: (-n[1], n[0])):
            glyph = self.glyphs[p]
            if glyph == "Fish":
                e = self.swimmers[p]
                self._surface(e, p, t, True)
                effects.append(dict(op="stun", id=e["id"], amount=self.cfg["fish_stun"]))
            elif glyph == "Highland":
                self.walls = self.walls | {p}
                self.ridges[p] = self._ridge(p)
                self._log(t, "wall", pos=p)
            elif glyph == "Fortune":
                self._summon(p, COURIER, t, effects)
            elif glyph == "Camp":
                for _ in range(self.cfg["camp_count"]):
                    self.camps.append((t + len(self.camps)*self.cfg["camp_interval"], p))

    def _stamp(self, t, es, allies, effects):
        self._log(t, "stamp")
        for a in allies:
            p = tuple(a["pos"])
            if p in self.glyphs and p not in self.walls:
                effects.append(dict(op="damage", name=a["name"], amount=self.cfg["ally_damage"]))
                effects.append(dict(op="stun", name=a["name"], amount=self.cfg["stamp_stun"]))
        for e in es:
            p = cell(e["pos"])
            if not e["hidden"] and p in self.glyphs and p not in self.walls:
                damage = self.cfg["enemy_damage"]
                if e["name"] == HEAVY:
                    damage *= self.cfg["heavy_factor"]
                effects.append(dict(op="damage", id=e["id"], amount=damage))

    absorb_radius = .8

    def tick(self, t, enemies, allies):
        self.now = t
        es, allies = list(enemies), list(allies)
        effects = []
        if self.knife and t + EPS >= self.knife[0]:
            _, p = self.knife
            self.knife = None
            if self.glyphs[p] not in ("Fish", "Empty"):
                self.hand = self.glyphs[p]
                self._erase(p, t)
                self._log(t, "extract", pos=p, glyph=self.hand)
            self.removed.update(adjacent(p))
        self.unsupported = self.removed.copy()
        if self.removed:
            for a in allies:
                if tuple(a["pos"]) in self.removed:
                    effects.append(dict(op="retreat", name=a["name"]))
            self.removed.clear()
        if t + EPS >= self.next_stamp:
            self._stamp(t, es, allies, effects)
            self.pending_print = self.next_stamp + self.cfg["print_delay"]
            self.next_stamp += self.cfg["period"]
        if t + EPS >= self.pending_print:
            self._print(t, es, allies, effects)
            self.pending_print = inf
        while self.camps and t + EPS >= self.camps[0][0]:
            self._summon(self.camps.pop(0)[1], SOLDIER, t, effects)
        for s in es:
            if s["name"] != SOLDIER or s["hidden"]:
                continue
            for e in es:
                if (e["name"] in (SOLDIER, COURIER) or e["air"] or e["hidden"]
                        or e.get("stacks", 0) >= 3 or dist(s["pos"], e["pos"]) > self.absorb_radius):
                    continue
                power = DATA["enemies"][KEY[SOLDIER]]["base"]["atk"] if self.cfg["base_transfer"] else s["atk"]
                bonus = e.setdefault("_bonus", dict(atk=.3*power, defense=s["defense"], res=s["res"]))
                for key, value in bonus.items():
                    e[key] += value
                e["stacks"] = e.get("stacks", 0) + 1
                effects.append(dict(op="absorb", id=s["id"], target=e["id"]))
                break
        # A swimmer may have vacated an occupied glyph, or a lock may
        # have expired while a walker remained on the same cell.
        if self.cfg["swim"] and self.cfg["fish_contention"] == "wait":
            for e in es:
                if (e["name"] == FISH and not e["hidden"] and not e.get("block")
                        and cell(e["pos"]) not in self.sealed
                        and dist(e["pos"], cell(e["pos"])) <= self.cfg["dive_radius"] + EPS
                        and t + EPS >= e["_lock"] and self.glyphs.get(cell(e["pos"])) == "Empty"):
                    self._dive(e, cell(e["pos"]), t)
        return effects

from detectors import detectors
class PrintedStage(detectors(BaseStage)):
    def __init__(self,options=None):
        # reserve disables the retry on an unchanged tile and permits detours.
        super().__init__(dict(dict(swim_rule='reachable',fish_contention='reserve',
                                   adjacent_vacancy=False),**(options or {})))
    def move(self,e,t,dt,factor):
        written=e.get('_written')
        result=super().move(e,t,dt,factor)
        if not written and e.get('_written'):
            e.pop('swing',None)
        return result

class Stage(PrintedStage):
    def __init__(self,options=None):
        opts=dict(options or {})
        self.previous_tie=opts.pop('previous_tie', True)
        self.drones_block=opts.pop('drones_block',False)
        self.drone_tiles=()
        self.stall_limit=opts.pop('stall_limit',2)
        if type(self.stall_limit)!=int or self.stall_limit<0 or any(type(x)!=bool for x in (self.previous_tie,self.drones_block)):
            raise ValueError('swim options')
        self.emergency=opts.pop('fortune_exit',False)
        self.max_cost=opts.pop('max_swim_cost',1999)
        if type(self.emergency)!=bool or type(self.max_cost)!=int or self.max_cost<1:
            raise ValueError('swim policy')
        super().__init__(opts)

    def _advance(self,e,t,now,factor):
        if not e.get('stealing'):
            return super()._advance(e,t,now,factor)
        # detectors.move splits the interval at both boundaries. Test the
        # glyph once, even when the attempt fails and a writer returns later.
        due=e['_theft']+self.cfg['thief_delay']
        if now+EPS < due <= t+EPS:
            q=cell(e['pos'])
            if self.glyphs.get(q) not in (None,'Empty','Occupied','Fish'):
                self._erase(q,due)
                e['_taken']=True
                self._log(due,'steal',pos=q,id=e['id'])
        if t+EPS >= e['_theft']+self.cfg['thief_duration']:
            e.update(stealing=False,stolen=e['_taken'])
        return False

    def _dive(self,e,p,now):
        e.update(previous_tile=None,missed_hops=0)
        super()._dive(e,p,now)

    def _hop(self,e):
        now,origin=e['_hop'],e['pos']
        # Complete arrived MOVE nodes only. Preserve intervening waits.
        while e['_steps'] and e['_steps'][0][0]=='MOVE' and tuple(e['_steps'][0][1])==origin:
            e['_steps'].pop(0)
        goal=next((tuple(q) for k,q in e['_steps'] if k=='MOVE'),None)
        if goal is None:
            self._surface(e,origin,now,False)
            return
        high=self.walls|{q for q,g in self.glyphs.items() if g not in ('Empty','Fish')}
        ranked,forced,occupied,rejected=[],[],[],[]
        x,y=origin
        for order,q in enumerate(((x-1,y),(x+1,y),(x,y+1),(x,y-1))):
            tile=TILES.get(q,{})
            glyph=self.glyphs.get(q)
            if q in self.walls or q in self.sealed or tile.get('passableMask')!='ALL' or tile.get('heightType')!='LOWLAND' or tile.get('tileKey') in ('tile_fence','tile_fence_bound','tile_hole','tile_forbidden'):
                rejected.append((q,'terrain'))
                continue
            if self.drones_block and q in self.drone_tiles and glyph=='Empty':
                rejected.append((q,'drone'))
                continue
            if glyph=='Fish':
                occupied.append(q)
                continue
            if glyph not in (None,'Empty','Fortune'):
                rejected.append((q,glyph))
                continue
            route=ground_path(q,goal,high)
            weight=sum(1000 if v in high else 1 for v in route[1:])
            if not route or weight>self.max_cost:
                rejected.append((q,'path',weight))
                continue
            (forced if glyph=='Fortune' else ranked).append((weight,glyph is None or (self.previous_tie and q==e.get("previous_tile")),order,q))
        # Speculative branch only. Also show the ordinary road(s) it would displace.
        rescue=self.emergency and occupied and forced and not any(self.glyphs.get(a[-1])=='Empty' for a in ranked)
        choices=sorted(forced if rescue else ranked)
        self.choices.append(dict(t=now,id=e['id'],origin=origin,goal=goal,
            previous=e.get('previous_tile'),occupied=occupied,ranked=choices,ordinary=sorted(ranked),fortune=forced,
            rejected=rejected,rule='F' if rescue else ('R' if self.previous_tie else 'Q')))
        e['_hop']+=self.cfg['swim_seconds']
        if not choices:
            e['missed_hops']=e.get('missed_hops',0)+1
            if self.stall_limit and e['missed_hops']>=self.stall_limit:
                self._log(now,'trapped',id=e['id'],pos=origin)
                self._surface(e,origin,now,False)
            else:
                self._log(now,'swim_wait',id=e['id'],pos=origin)
            return
        q=choices[0][-1]
        if self.glyphs.get(q)!='Empty':
            self._surface(e,q,now,False)
            return
        self.glyphs[origin]='Empty'
        self.swimmers.pop(origin)
        self.glyphs[q]='Fish'
        self.swimmers[q]=e
        e.update(pos=q,_last=q,previous_tile=origin,missed_hops=0)
        self._reroute(e)
        self._log(now,'swim',id=e['id'],pos=q)

