"""Replay 920 late play from six stored boards and seven observed DP phases.

Run from the experiment directory using python -m own340_sim.loop920_stones.
Phases and enemies were observed separately. Counts compare the two routes
using identical snapshots. They do not measure live clear probabilities.
"""
from collections import Counter

from seven_sim import Recovery
from own340_sim.loop920_direct import (
    BOARDS, LAST, SAIL, alive, move, opening, start, stone
)

# Source film suffix, DP at 271.17, next natural tick without stones.
PHASES = (
    ('49042', 2, 273.37), ('50070', 2, 274.53), ('51034', 2, 273.85),
    ('51064', 2, 273.98), ('51162', 2, 271.79), ('51198c', 1, 271.24),
    ('52010', 1, 271.65),
)
STONE_TIMES = (271.2, 275.4333333, 280.0333333)
POLL = (305.1, 306.9, 307.4, 308, 308.5, 309, 309.5, 309.7,
        310.9, 312.9, 314.9, 316.9)
ROUTES = ((1, 3, 2), (1, 2, 0))


def board_at_271(board, seed, dp):
    s = opening(start(board), dp, seed, 'ines')
    if alive(s):
        s = move(s, [e for e in LAST if s.t < e['t'] <= 271.16], 271.1666667)
        if alive(s):
            return s


def stones_until_301(s, dp, next_tick, route, wang=291.5666667):
    def reset(a):
        a.dp = dp
        a.stock_sp.add(SAIL)
        a.rec = Recovery(a.rec.at, 800 - 2 * (round(next_tick * 100) - 27117))

    events = [stone(t, x, 0) for t, x in zip(STONE_TIMES, route) if x]
    events.extend(dict(e, t=wang) if e['t'] == 291.5 else e for e in LAST
                  if 271.17 < e['t'] < 301)
    return move(s, sorted(events, key=lambda e: e['t']), 301.1, reset)


def finish(s, flag_min=310.8333333, poll=POLL):
    # Coarse samples approximate the wait for DP 15. Deployment occurs
    # one frame later, then S3 needs about one second with stored SP.
    for t in poll:
        if s.dp >= 15 or not alive(s):
            break
        s = move(s, [], t)
    if not alive(s) or s.dp < 15:
        return s
    deploy = round(s.t + .0333333, 7)
    flag = max(flag_min, round(deploy + 1.0666667, 7))
    events = [dict(e, t=deploy) if e['t'] == 301 else
              dict(e, t=flag) if e['t'] == 311.1 else e
              for e in LAST if e['t'] >= 301]
    return move(s, events, 450)


def compare(origin, dp, tick, route):
    s = stones_until_301(origin, dp, tick, route)
    placed = sum(e['event'] == 'try10' and not e['why'] for e in s.log
                 if e['t'] > 271.15)
    d = finish(s) if alive(s) and s.t >= 301 else s
    def when(event):
        return next((round(e['t'], 2) for e in d.log if e['t'] > 301
                     and e['event'] == event and e.get('name') == SAIL), None)
    return dict(stones=placed, dp301=s.dp if s.t >= 301 else None,
                deploy=when('deploy'), flag=when('skill'), win=d.victory(),
                kills=d.kills, t=round(d.t, 2))


def cases(first=95200):
    for j, board in enumerate(BOARDS):
        for i, (film, dp, tick) in enumerate(PHASES):
            seed = first + j * len(PHASES) + i
            init = (20, 21, 22, 23, 22, 21, 20)[(i + j) % 7]
            origin = board_at_271(board, seed, init)
            if origin:
                yield board, seed, film, origin, dp, tick


if __name__ == '__main__':
    results = {r: [] for r in ROUTES}
    for b, seed, film, origin, dp, tick in cases():
        for r in ROUTES:
            results[r].append(compare(origin, dp, tick, r))
    for r, rows in results.items():
        print(r, 'alive at 271', len(rows), 'stones', Counter(x['stones'] for x in rows),
              'dp301', Counter(x['dp301'] for x in rows),
              'deploy', Counter(x['deploy'] for x in rows),
              'flag', Counter(x['flag'] for x in rows),
              'won', sum(x['win'] for x in rows))
