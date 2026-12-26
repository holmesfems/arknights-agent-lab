"""Event decisions over geometric candidates. Nothing in this module identifies a level or tile."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from dataclasses import replace
from typing import NamedTuple

from combat import Action, skill_delay
from field import FPS, Tile, frames


class Pick(NamedTuple):
    name: str
    pos: Tile
    facing: str


@dataclass(frozen=True)
class Coverage:
    pick: Pick
    length: float                  # sum of moving path lengths, no waiting
    exposure: float                # includes checkpoint waits
    per_enemy: tuple               # (first, last, exposure) in free-route frames
    pressure: int                  # peak overlapping traversals at this tile
    survival: float                # pessimistic seconds vs strongest simultaneous hits
    value: float


@dataclass(frozen=True)
class Draft:
    order: tuple[Pick, ...]
    timing: str = "asap"
    slack: int = 0
    withdraw: int = -1


class Pool:
    def __init__(self, field):
        self.b = field
        self.units = field.case["units"]
        self.start = field.case["start"]
        self.horizon = max(a.at for a in field.spawns)
        self.options = {name: [] for name in self.units}
        self.coverage = {}
        cache = {}
        for (name, pos, facing), mask in field.areas.items():
            key = pos, mask
            spec = self.units[name]
            if key not in cache:
                cache[key] = self.measure(pos, mask)
            length, exposure, windows, pressure, attacks = cache[key]
            incoming = sorted((max(a*.05, a-spec["armor"])/interval for a, interval in attacks), reverse=True)
            survival = spec["hp"]/max(.01, sum(incoming[:min(spec["block"], pressure)]))
            # Soft preference only. Keep lower-ranked and off-path alternatives.
            value = length + min(50, exposure)*.35
            if spec["position"] == "MELEE":
                value += min(pressure, spec["block"])*min(10, survival)
            pick = Pick(name, pos, facing)
            option = Coverage(pick, length, exposure, windows, pressure, min(999, survival), value)
            self.coverage[pick] = option
            self.options[name].append(option)
        for options in self.options.values():
            options.sort(key=lambda o: -o.value)

    def measure(self, pos, mask):
        length = 0.
        exposure = 0
        windows, hits, crossings = [], [], Counter()
        for sp in self.b.spawns:
            track = self.b.rail[sp.route]
            seen = []
            touches = False
            for i, pt in enumerate(track):
                if pt.mask & mask:
                    length += pt.remaining - (track[i+1].remaining if i+1 < len(track) else 0)
                    seen.append(sp.at+i)
                if pos in pt.contact:
                    crossings[sp.at+i] += 1
                    touches = True
            windows.append((seen[0], seen[-1], len(seen)) if seen else (-1, -1, 0))
            exposure += len(seen)
            if touches:
                enemy = self.b.case["enemies"][sp.key]
                hits.append((enemy["atk"], enemy["interval"]))
        return round(length, 6), exposure/FPS, tuple(windows), max(crossings.values(), default=0), hits

    def greedy(self):
        """Earliest affordable card, longest static path in range, then raw attack."""
        free = set(self.units)
        picks = []
        while free:
            cost = min(self.units[n]["cost"] for n in free)
            taken = {p.pos for p in picks}
            opts = [o for n, v in self.options.items() if n in free and self.units[n]["cost"] == cost
                    for o in v if o.pick.pos not in taken]
            if not opts:
                free = {n for n in free if self.units[n]["cost"] != cost}
                continue
            best = max(opts, key=lambda o: (o.length, self.units[o.pick.name]["atk"]))
            picks.append(best.pick)
            free.remove(best.pick.name)
        return Draft(tuple(picks))

    def choose(self, rng, name, taken, focus=None):
        opts = [o for o in self.options[name] if o.pick.pos not in taken]
        if not opts:
            return None
        if focus is not None and 0 <= focus < len(self.b.spawns):
            # Prefer shots near the end of the route implicated in the previous failure.
            def key(o):
                first, last, ticks = o.per_enemy[focus]
                return o.value + (last/FPS + min(ticks/FPS, 20)) if ticks else o.value*.2
            opts.sort(key=key, reverse=True)
        return rng.choice(opts if rng.random() < .15 else opts[:6]).pick

    def random(self, rng):
        names = list(self.units)
        rng.shuffle(names)
        picks = []
        for name in names[:rng.randint(1, len(names))]:
            p = self.choose(rng, name, {a.pos for a in picks})
            if p:
                picks.append(p)
        withdraw = rng.randrange(len(picks)) if len(picks)>1 and rng.random()<.08 else -1
        return Draft(tuple(picks), rng.choice(["asap", "crowd", "hold"]),
                     rng.choice([0, 6, 12, 30]), withdraw)

    def build(self, draft):
        # A wait is implicit until the indicated DP, skill or range-entry event.
        actions = []
        used, last = 0, self.start["pause_F_est"]
        for i, pick in enumerate(draft.order[:self.start["slots"]]):
            u = self.units[pick.name]
            used += u["cost"]
            at = max(last, frames((used-self.start["cost"])*self.b.case["dp_s"])+draft.slack)
            if at > self.horizon:
                break
            actions.append(Action(at, "deploy", *pick))
            last = at+1
            windows = self.coverage[pick].per_enemy
            retire = None
            if i == draft.withdraw:
                exits = sorted(b+1 for a, b, n in windows if n and b >= at+FPS)
                if exits and exits[0] <= self.horizon:
                    retire = exits[0]
                    actions.append(Action(retire,"retreat",pick.name))
                    # Refund is available for later placements once withdrawal occurs.
                    used -= u["cost"]//2
                    last = retire+1
            if u["skill"].get("mode") != "MANUAL" or draft.timing == "hold":
                continue
            ready = at+skill_delay(u)+draft.slack
            duration = frames(u["skill"]["duration"])
            limit = self.horizon if retire is None else retire-1
            while ready <= limit:
                if draft.timing == "crowd":
                    times = [ready]+[a for a, b, n in windows if n and ready <= a <= limit]
                    def utility(t):
                        return sum(min(duration, max(0, min(t+duration, b+1)-max(a, t))) for a, b, n in windows)
                    ready = max(times, key=utility)
                    if not utility(ready):
                        break
                actions.append(Action(ready, "skill", pick.name))
                ready += duration + skill_delay(u, initial=False) + draft.slack
        return tuple(sorted(actions, key=lambda a:a.f))

    def coverage_rows(self):
        for opt in self.coverage.values():
            yield dict(name=opt.pick.name, pos=opt.pick.pos, facing=opt.pick.facing,
                       path=round(opt.length, 2), exposure_s=round(opt.exposure, 2),
                       peak=opt.pressure, survival_s=round(opt.survival, 2), value=round(opt.value, 3))

    def repair(self, rng, draft, diagnostic, variant):
        """Rewind to the threatened unit or last decision before a breach.

        All DP times, skill choices and subsequent combat are recalculated from scratch.
        """
        items = list(draft.order)
        failures = diagnostic["deaths"] + diagnostic["leaks"]
        incident = min(failures, key=lambda x: x["F"], default=None)
        focus = incident.get("id", incident.get("enemy")) if incident else None
        index = None
        if incident:
            if "name" in incident:
                index = next((i for i, p in enumerate(items) if p.name == incident["name"]), None)
            if index is None:
                last = incident.get("contact_F") or incident["F"]
                past = [a for a in self.build(draft) if a.op == "deploy" and a.f <= last]
                index = max(0, len(past)-1)
        n = len(items)
        pivot = min(n-1, index) if index is not None and rng.random()<.8 else rng.randrange(n)
        cut = items[pivot]
        occupied = {p.pos for p in items if p != cut}
        missing = [k for k in self.units if all(k != p.name for p in items)]
        if variant == "reduce" and n > 1:
            items.pop(pivot)
        elif variant == "order" and n > 1:
            items.insert(rng.randrange(pivot+1) if pivot else rng.randrange(1,n), items.pop(pivot))
        elif variant == "aim":
            opts = [o.pick for o in self.options[cut.name] if o.pick.pos == cut.pos and o.pick != cut]
            items[pivot] = rng.choice(opts)
        elif variant == "add" and missing:
            extra = self.choose(rng, rng.choice(missing), occupied | {cut.pos}, focus)
            if extra:
                items.insert(pivot, extra)
        elif variant == "withdraw":
            return replace(draft, withdraw=pivot)
        elif variant == "time":
            return replace(draft, timing=rng.choice(["asap", "crowd", "hold"]),
                           slack=rng.choice([0, 6, 12, 30]))
        else:
            if variant == "replace" and missing:
                name = rng.choice(missing)
            else:
                name = cut.name
            new = self.choose(rng, name, occupied, focus)
            if new:
                items[pivot] = new
        return Draft(tuple(items), draft.timing, draft.slack)


def neighbor(rng, pool, parent, step):
    draft, diagnostic = parent
    if step <= 6:
        op = ("position", "order", "aim", "time", "reduce", "withdraw")[step-1]
    else:
        op = rng.choice(["position","order","aim","time","time","add","replace","withdraw",
                         "reduce","reduce","position"])
    return op, pool.repair(rng, draft, diagnostic, op)
