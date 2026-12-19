"""Offline paired diagnostics; one variant per process."""
from engine import *
from assess import PANELS, plan_for, ev, run_one
import shoal
MODES = dict(r5=dict(variant='r5'),field={},late7=dict(delay=7),late8=dict(delay=8),
             radius=dict(shape='radius'),tile=dict(shape='tile'),combined=dict(delay=8,shape='radius'),
             writer=dict(writer=12),order=dict(reverse=True),linked=dict(link=11),
             r5late=dict(variant='r5',delay=8))

def panel(mode):
    class Variant(Model):
        def __init__(self,p,diagnostic=False):
            super().__init__(p,diagnostic,**MODES[mode])
    shoal.Battle = battle.Battle = Variant
    rows, valid, groups, first = {},[],{},{}
    for group,path in PANELS.items():
        sub={}
        for k,obs in ev.observations(path).items():
            trial,sub[k],_,_=run_one(shoal,plan_for(path,k),k,obs,group=='development',False,hz=30)
            if trial['valid']:
                valid.append(k)
            else:
                first[k]=trial['first_error'] or trial['strict_outcome']
        groups[group]=ev.aggregate(sub)['all']['micro']
        rows.update(sub)
    assert len(rows)==38
    data=dict(valid=valid,metrics=ev.aggregate(rows)['all']['micro'],groups=groups,fail=first)
    save('panels/'+mode+'.json',data)
    print(mode,len(valid),data['metrics'],flush=True)

if __name__=='__main__':
    for mode in sys.argv[1:] or MODES:
        panel(mode)

