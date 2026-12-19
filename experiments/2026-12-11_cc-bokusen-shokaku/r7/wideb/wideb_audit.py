"""Replay WideB ED2 as a fixed chart. Diagnostic controls are never counted as clears."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import Counter
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from model import Model

PLAN = json.loads((HERE / 'ed2.json').read_text(encoding='utf8'))


class NoGoalCage(Model):
    def cage(self, pos, u, source=None):
        if pos != (4, -1):
            super().cage(pos, u, source)


def replay(task):
    mode, seed = task
    plan = dict(PLAN, seed=seed)
    if mode != 'current':
        plan['model'] = dict(drone_cd_f=0,keep_mountain_glyph=False)
    if mode == 'durable':
        plan['stage'] = dict(wall_hp=10**7)
    if mode == 'next_tick':
        plan['events'] = [dict(a, t=round(a['t']+1/30, 7)) if a['t']>156.5 else a
                          for a in plan['events']]
    b = (NoGoalCage if mode == 'no_goal' else Model)(plan)
    result = b.run(500)
    coins = [e['target'] for e in b.log if e['event']=='coin' and e['id'] in (40,41)]
    kills = {e['id']:round(e['t'],3) for e in b.log if e['event']=='kill'}
    return dict(mode=mode, seed=seed, outcome=result['outcome'], end=round(b.t,3),
                kills=b.kills, life=b.life, errors=b.errors, leaks=b.leaks,
                executed=b.done, coins=coins, flyers=[kills.get(i) for i in (42,43,44)],
                fish=[kills.get(i) for i in (18,19,45)],
                walls=[a for a in b.stage.events if a['op'].startswith('wall')],
                deaths=[e for e in b.log if e['event']=='death' and e['name'] in b.load],
                goal_cages=[e['t'] for e in b.log if e['event']=='capture' and e['pos']==(4,-1)])


if __name__ == '__main__':
    seeds = [2001, *range(32)]
    with ProcessPoolExecutor(6) as pool:
        rows = list(pool.map(replay, [(mode,s) for mode in
                         ('fixed','next_tick','no_goal','durable','current') for s in seeds]))
    (HERE/'audit.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
    for mode in dict.fromkeys(a['mode'] for a in rows):
        group = [r for r in rows if r['mode']==mode]
        print(group[0])
        print(Counter((r['outcome'], r['leaks'][0]['id'] if r['leaks'] else None) for r in group))
