"""Replay the successful Gemini actions at their original post-engagement phase."""
from itertools import groupby
from math import inf, nextafter
from wideb_audit import PLAN, Model


def replay_after(plan, cut, end):
    actions = plan['events']
    b = Model(dict(plan, events=[a for a in actions if a['t'] < cut]))
    for t, group in groupby((a for a in actions if a['t'] >= cut), key=lambda a:a['t']):
        if b.run(end, pause=nextafter(t, inf)) is not b:
            return b
        if b.t != t:
            raise ValueError(f'Missing simulation tick at {t}')
        for a in group:
            b.action(a)
            b.done += 1
    b.run(end)
    return b


if __name__ == '__main__':
    plan = dict(PLAN, seed=2001, model=dict(drone_cd_f=0,keep_mountain_glyph=False))
    for cut in (156.5, 500):
        b = replay_after(plan, cut, 500)
        print(cut,b.t,b.kills,b.done,b.errors,b.leaks)
        print([a for a in b.log if a['event']=='coin' and a['id'] in (40,41)])
        print([a for a in b.log if a['event']=='kill' and a['id'] in (42,43,44)])
