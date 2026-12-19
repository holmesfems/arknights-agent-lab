"""Pair the same action logs and observations at 30 Hz; never fit to outcomes."""
from pathlib import Path
import sys, json, math
import mechanics
from mechanics import shoal, TRAG
out = Path(__file__).resolve().parent
sys.path.insert(0, str(out.parent/'eval'))
from assess import PANELS, plan_for, ev, run_one


def compare(mode):
    cls = mechanics.install(mode)
    recent = {}
    for k, stop in [(3,113.55),(4,113.55),(5,117.99),(6,119.55)]:
        p = json.loads((out.parent/'ranged'/f'A0{k}.json').read_text('utf8'))
        b = cls(p, False)
        r = b.run(stop, [], 30)
        assert not r['errors'], r['errors']
        recent[k] = dict(through=b.t, kills=b.kills, live=TRAG in b.units,
                         aim=[a for a in r['log'] if a['event']=='writer_aim'],
                         hits=[a for a in r['log'] if a['event']=='hit' and a.get('target')==TRAG])
        if math.isfinite(getattr(b, 'nearest', math.inf)):
            recent[k]['nearest'] = round(b.nearest, 4)
    rows, valid, panels = {}, [], {}
    for group, path in PANELS.items():
        panel = {}
        for k,obs in ev.observations(path).items():
            trial,panel[k],_,_ = run_one(shoal,plan_for(path,k),k,obs,group=='development',False,hz=30)
            if trial['valid']:
                valid.append(k)
        panels[group] = ev.aggregate(panel)['all']['micro']
        rows.update(panel)
    assert len(rows) == 38
    return dict(hz=30,recent=recent,valid=valid,panels=panels,metrics=ev.aggregate(rows)['all']['micro'])


if __name__ == '__main__':
    for mode in sys.argv[1:] or ['r5','field','full','outgoing','regular','coins',
                                  'pulse','splash','blocking','geometry','inbound','skills','standard']:
        data = compare(mode)
        print(mode,len(data['valid']),data['metrics'],[(k,q['live'],q.get('nearest')) for k,q in data['recent'].items()],flush=True)
        (out/(mode+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),'utf8')
