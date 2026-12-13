"""Offline DP and skill timing search for the JP seven-operator opening.
Times are integer centiseconds. No input is sent to the emulator.
"""
from dataclasses import dataclass, asdict
from itertools import product
import argparse
import csv
import heapq
from pathlib import Path


def spend(dp, price):
    """Closure debt applies only to the basic cost."""
    left = dp - price
    if left < -5:
        raise ValueError("insufficient DP")
    return min(0, left) + max(0, left - 10)


def ready(start, duration, sp):
    return start + duration + sp * 100


@dataclass
class Recovery:
    """1 DP = 800 units. Advance in game centiseconds, preserving gauge phase."""
    at: int
    phase: int = 0
    debt_time: int = 0

    def next_tick(self, dp):
        return self.at + ((800-self.phase) if dp < 0 else (801-self.phase)//2)

    def advance(self, dp, end):
        if end < self.at:
            raise ValueError("time reversed")
        while self.at < end:
            dt = min(end,self.next_tick(dp))-self.at
            self.at += dt
            if dp < 0:
                self.debt_time += dt
            gain,self.phase = divmod(self.phase + dt*(1 if dp < 0 else 2),800)
            dp += gain
        return dp


def redeploy(retreat, cooldown, multiplier=1.75):
    return retreat + round(100 * cooldown * multiplier)


def bagpipe_cycle(dp, price=16, initial=11, *, full_refund=True, center=True):
    """One redeployment in the center area, ignoring natural recovery.
    Return cost after placement, center refund, and immediate withdrawal.
    """
    placed = spend(dp, price)
    # First placement observed 11 -> 5, Wang 20 -> 8, Mantra 40 -> 16.
    refunded = placed + ((price*4+9)//10 if center else 0)
    return placed, refunded, refunded + (price if full_refund else initial)


@dataclass(frozen=True)
class Plan:
    stone: int
    order: str
    drone: int  # delay after Magallan, 0 disables
    ines_delay: int
    mag_delay: int  # after Mantra S3
    free_tile: int = 9425  # assumed release time, not a prediction
    avoid_debt: bool = False  # ordinary stone and Magallan only
    preplace: int | None = None  # optional extra stone after Ines S2
    mag_at: int | None = None  # independent activation, subject to initial SP
    knife_at: int = 0  # hold until this time even when affordable


@dataclass(frozen=True)
class Scenario:
    loss: int = 0  # missed Ines hits, per activation
    lag: int = 0   # additional delay on DP and SP gates
    bonus: int = 5  # upper courier. Use 0 when the center survives.


def ticks(start, end, count):
    return [start + round((end-start)*i/count) for i in range(1, count+1)]


def flock_budget(stones, dp=0, start=11375, *, ticks_at=(), hits=()):
    """Minimum extra DP needed just in time, given observed income events.

    Start immediately after the first stone. Remaining stone timings in
    centiseconds. A deficit is carried forward as if supplied by Ines.
    """
    previous, short = start, 0
    income = sorted([*ticks_at,*hits])
    for t in stones:
        if t < previous+400:
            raise ValueError("stone still cooling down")
        dp += sum(previous < x <= t for x in income)
        missing = max(0,-3-dp)
        short += missing
        dp = spend(dp+missing,2)
        yield t, dp, short
        previous = t


def fortune_budget(dp, phase, *, courier=True, drone=11120, withdraw=12216,
                   hits=(), knife=10245, central=True):
    """Start immediately before taking Fortune. Return balances and first failure.

    hits includes any extra DP income after the knife (not natural regeneration,
    courier or withdrawal). The free glyph itself does not trigger a DP debit.
    """
    gauge = Recovery(knife, phase)
    events = [(knife, "knife", 20), (10729, "horse", 2), (drone, "drone", 3),
              (withdraw, "refund", -4)]
    if courier:
        events.append((11073, "courier", -5))
    events.extend((t, "income", -1) for t in hits)
    events.extend((t, f"bird{i}", 2) for i,t in
                  enumerate((11375,11780,12205,12621,13026,13431), 1))
    if central:
        events.append((13836, "central", 2))
    trace = {}
    for t, name, cost in sorted(events, key=lambda event: (event[0],event[2])):
        dp = gauge.advance(dp,t)
        if dp-cost < -5:
            return trace, name
        dp = spend(dp,cost) if cost > 0 else dp-cost
        if name != "income":
            trace[name] = dp
    return trace, None


def water_window(withdraw, deploy, phase, *, cast=None, hits=(), upper=True):
    """Replay from the courier at 110.73 s (5 DP, Ines still deployed).

    At equal times the order is refund, placement, skill income, then stone.
    A borrowed placement cannot spend more than the 5 DP debt limit.
    """
    if withdraw > deploy or withdraw < 11073:
        raise ValueError("no free deployment slot")
    if cast is not None and cast < deploy+900:
        raise ValueError("Muelsyse S3 not ready")
    gauge, dp = Recovery(11073,phase), 5
    events = [(withdraw,"refund",-4),(deploy,"mu",9)]
    if cast is not None:
        events.append((cast+30,"skill",-15))
    events.extend((t,"hit",-1) for t in hits if 11073 <= t < withdraw)
    events.extend((t,f"stone{i}",2) for i,t in
                  enumerate((11375,11788,12215,12620,13025,13430),1))
    if upper:
        events.append((13835,"upper",2))
    trace = {}
    for t,key,cost in sorted(events,key=lambda event:event[0]):
        dp = gauge.advance(dp,t)
        if dp-cost < -5:
            return trace,key
        dp = spend(dp,cost) if cost > 0 else dp-cost
        trace[key] = dp
    return trace,None


def ines_return(withdraw, phase, *, hits=(), central=True):
    """Replay from the second bird stone (-2 DP), in centiseconds.
    Use measured 35 s effective redeploy. Only include confirmed S2 hits.
    Returns None if a stone is unaffordable.
    """
    gauge = Recovery(11780, phase)
    dp = -2
    events = [(t, "stone") for t in (12205,12621,13026,13431)]
    if central:
        events.append((14012, "stone"))
    else:
        events.append((14012, "check"))
    events.append((withdraw, "refund"))
    events.extend((t, "hit") for t in hits if t < withdraw)
    costs = []
    for t, action in sorted(events):
        dp = gauge.advance(dp, t)
        if action == "stone":
            if dp < -3:
                return None
            dp = spend(dp, 2)
            costs.append(dp)
        elif action == "check":
            costs.append(dp)
        else:
            dp += 4 if action == "refund" else 1
    return redeploy(withdraw, 35, 1), costs, gauge.debt_time


def return_cases():
    """Calibrate against the measured 126.21 s retreat. Counts are not odds."""
    phases = [p for p in range(800) if (z := ines_return(12621,p))
              and z[1] == [-4,-1,-3,-4,-5]]
    for central, withdraw in product((True,False), (11977,12216,12621)):
        runs = [r for p in phases if (r := ines_return(withdraw,p,central=central))]
        yield dict(central=central, withdraw=withdraw/100, cases=len(phases),
                   affordable=len(runs), ready_s=redeploy(withdraw,35,1)/100,
                   dp140=sorted({r[1][-1] for r in runs}),
                   max_debt_s=max((r[2]/100 for r in runs),default=None))


def simulate(plan, scenario=Scenario()):
    # Checkpoint after stone 6 and Ines S2. Measured -4 at 46.4.
    dp = -4
    trace = {}
    closure = ready(26, 3000, 40) + 47
    ines = ready(4640, 1200, 20) + 30 + plan.ines_delay + scenario.lag
    # Initial gauge phase is an estimate; preserve it across spends.
    recovery = Recovery(4640,420)
    income = []
    income += ticks(4640, 4850, 2) + ticks(4850, 5840, 17-scenario.loss)
    income += [closure+10] * 10 + [7080] * scenario.bonus
    income += [closure+200*i for i in range(1,16)]
    income += ticks(ines, ines+570, 7) + ticks(ines+570, ines+1200, 13-scenario.loss)
    income.sort(reverse=True)
    if plan.stone < max(4640, 4114 + 400):
        return trace, "stone cooldown or before checkpoint"

    pending = [(plan.stone,"horse_start",2), (closure,"closure_again",None),
               (ines,"ines3",None)]
    if plan.preplace is not None:
        if plan.preplace < 4640:
            raise ValueError("preplacement before simulated checkpoint")
        pending.append((plan.preplace, "preplace", 2))
    heapq.heapify(pending)
    def schedule(t, key, price=None):
        heapq.heappush(pending, (t,key,price))

    # DP-limited actions yield to independent skills instead of blocking them.
    while pending:
        now, key, price = heapq.heappop(pending)
        if now > 11000:
            break
        while income and income[-1] <= now:
            dp = recovery.advance(dp,income.pop()) + 1
        dp = recovery.advance(dp,now)
        if key == "horse_start" and plan.preplace is not None:
            if "preplace" not in trace:
                return trace, "preplacement too late"
            if now < trace["preplace"][0] + 400:
                schedule(trace["preplace"][0] + 400, key, price)
                continue
        if key == "refund":
            dp += 16
            continue
        if price is not None:
            reserve = 0 if plan.avoid_debt and key in ("horse_start","mag") else -5
            if dp < price + reserve:
                tick = recovery.next_tick(dp)
                schedule(min(income[-1],tick)+scenario.lag if income else tick+scenario.lag, key, price)
                continue
            dp = spend(dp, price)
        trace[key] = now, dp
        if key == "horse_start":
            if plan.order == "mag_first":
                schedule(now+10,"mag",11)
            else:
                schedule(closure+10,"mantra",40)
        if key == "mantra":
            schedule(now+9,"refund")
            schedule(ready(now,0,9)+10+scenario.lag,"mantra_s3")
            if plan.order == "mantra_first":
                schedule(now+10,"mag",11)
        if key == "mag":
            if plan.mag_at is not None:
                schedule(max(now+1000,plan.mag_at),"mag_s1")
            if plan.drone:
                schedule(now+plan.drone,"drone",3)
            if plan.order == "mag_first":
                schedule(max(now+10,closure+10),"mantra",40)
        if key in ("mag","mantra") and "mag" in trace and "mantra" in trace:
            schedule(max(now+10,plan.knife_at),"knife",20)
            if plan.mag_at is None:
                target = ready(trace["mantra"][0],0,9)+10+scenario.lag+plan.mag_delay
                if target < now and plan.mag_delay < 0:
                    raise ValueError("use mag_at for independent Magallan timing")
                schedule(max(ready(trace["mag"][0],0,10),target),"mag_s1")
        if key == "knife":
            schedule(max(now+150, plan.free_tile),"mountain",0)
        if key == "mountain":
            schedule(max(10250, now+10, trace["knife"][0]+1000),"knife2",20)
    return trace, None if "knife2" in trace else "timeout"

def debt_comparison():
    """Isolate the 46.4–59s checkpoint from center and later skill decisions."""
    for loss, lag, avoid in product((0,1,2,3,4),(0,20),(False,True)):
        plan = Plan(4865,"mag_first",0,0,0,avoid_debt=avoid)
        trace,_ = simulate(plan,Scenario(loss,lag,0))
        stone,mag,closure = [trace.get(key,(None,None)) for key in
                            ("horse_start","mag","closure_again")]
        yield dict(loss=loss,lag=lag,avoid_debt=avoid,
                   stone=stone[0],stone_dp=stone[1],mag=mag[0],mag_dp=mag[1],
                   before_s2=closure[1],sync_ok=mag[0] is not None and mag[0]<5900)


def cage_release(cast, remove=None):
    """Upper cage exists until S3 ends + 30s, unless withdrawn first.
    Doesn't predict death of the enemy occupying the same tile.
    """
    expiry = cast + 3000 + 3000
    return expiry if remove is None else min(expiry, max(cast, remove))


def late_ines():
    """Require both allied skill triggers during S3 and the next stone by 107.5."""
    cases = [Scenario(*x) for x in product((0, 2, 4), (0, 20), (0, 5))]
    rows = []
    for cast, stone, delay, gap in product((2990, 3200, 3490), (4800,4850,5000),
                                           range(350,801,25), (900,1000,1100,1200)):
        tile = cage_release(cast) + 30
        plan = Plan(stone, "mantra_first", 0, delay, gap, tile)
        passes = 0
        for case in cases:
            tr, err = simulate(plan,case)
            if err:
                continue
            m, i, g = [tr[k][0] for k in ("mantra_s3","ines3","mag_s1")]
            # After knife2, a 2-DP stone needs at least -3. Count only
            # natural recovery here (second Closure S2 is over).
            k, dp = tr["knife2"]
            if (m+15 <= i <= 8600 and i+100 <= g <= 9540
                and tr["mountain"][0] <= 9800 and k <= 10600
                and dp+(10750-k)//800 >= -3):
                passes += 1
        tr, _ = simulate(plan)
        rows.append(dict(cast=cast,**asdict(plan),passes=passes,
                         **{k: tr[k][0] if k in tr else None for k in
                            ("mantra_s3","ines3","mag_s1","knife","mountain","knife2")}))
    return sorted(rows,key=lambda r:(-r['passes'],r['ines_delay'],abs(r['stone']-4850)))


def search():
    # Independent stress cases, not probability weights.
    cases = [Scenario(*x) for x in product((0, 2, 4), (0, 20), (0, 5))]
    plans = product(range(4800, 5601, 25), ("mag_first", "mantra_first"),
                    (0, 155), (0, 50, 100), (150, 400, 700, 1000), (8770,9275,9425))
    rows = []
    for args in plans:
        plan = Plan(*args)
        early = both = 0
        for case in cases:
            tr, err = simulate(plan, case)
            if ({"mountain","mantra_s3","mag_s1","ines3"} <= tr.keys() and tr["horse_start"][0] <= 5550 and
                    tr["ines3"][0] <= 8050 and tr["mantra_s3"][0] <= 9450
                    and tr["mountain"][0] <= 9800 and tr["mag_s1"][0] <= 9500):
                early += 1
                both += int(err is None and tr["knife2"][0] <= 10750)
        tr, _ = simulate(plan)
        rows.append({**asdict(plan), "cases": len(cases), "first": early,
                     "second": both, **{k+"_s": tr[k][0]/100 if k in tr else None
                     for k in ("mantra","mag","mantra_s3","knife","mag_s1","mountain","knife2")}})
    return sorted(rows, key=lambda r: (-r["second"], -r["first"], r["mantra_s3_s"] or 999))


def report():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--late",action="store_true")
    parser.add_argument("--debt",action="store_true")
    parser.add_argument("--return-cases",action="store_true")
    args = parser.parse_args()
    if args.return_cases:
        for row in return_cases():
            print(row)
        return
    if args.debt:
        rows=list(debt_comparison())
        for row in rows:
            print(row)
        if args.csv:
            with args.csv.open("w",encoding="utf-8",newline="") as out:
                writer=csv.DictWriter(out,fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
        return
    if args.late:
        rows = late_ines()
        for t in (2990,3200,3490):
            print(next(r for r in rows if r["cast"]==t))
        if args.csv:
            with args.csv.open("w", encoding="utf-8", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
        return
    rows = search()
    print("plans", len(rows), "all first", sum(x["first"]==12 for x in rows),
          "any second", sum(x["second"]>0 for x in rows))
    for order in ("mag_first", "mantra_first"):
        for drone in (0, 155):
            print(next(row for row in rows if row["order"]==order and row["drone"]==drone))
    for t in (4850, 5500):
        print(t, simulate(Plan(t, "mantra_first", 155, 0, 150)))
    if args.csv:
        with args.csv.open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    report()
