"""Trace causal order, including shots before the first visible board mismatch."""
from assess import *
def replay(ver):
    eng=engine(ver)
    data={}
    for k in ['D02','water8']:
        p=plan_for(PANELS['development'],k)
        r=eng.simulate(p,180,True,[108.6,110,111.8,112,113.4,113.5,114,114.2,115,116.5,117.3,119.6,119.7,122.05])
        assert r['metrics']['cause']['t']==ev.read(HERE/f'{ver}_development.json')['trials'][k]['first_invasion']['t']
        data[k]=dict(
            frames=[dict(t=f['t'],as_of=f['as_of'],units=list(f['units']),enemies={i:e for i,e in f['enemies'].items() if e['name'] in ('挟潮・来','浪裏玄跳','抜山','操戈')}) for f in r['frames']],
            events=[e for e in r['log'] if 100<=e['t']<=125 and e['event'] in ('slow','stone','nerve','burst','paralyze','capture','death','hit','block','unblock','cancel','aim')],
            movement=[e for e in r['stage_events'] if 100<=e['t']<=125 and e['op'] in ('dive','swim','surface')])
    save(ver+'_window.json',data)
if __name__=='__main__':replay(sys.argv[1])

