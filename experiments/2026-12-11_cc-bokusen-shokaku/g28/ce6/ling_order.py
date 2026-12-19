"""Vary only Ling's event order on a fixed CE-6 input."""
import csv,sys
from pathlib import Path
from combat import CE
from tail_audit import FORWARD
class Isolated(CE):
    def __init__(self,delay=False,defer=False,**options):
        super().__init__(**options)
        self.delay=delay
        self.defer=defer
    def actor(self,a,enemy):
        old=self.cancel_on_loss
        if self.delay and a['key']=='ling':self.cancel_on_loss=False
        try:return super().actor(a,enemy)
        finally:self.cancel_on_loss=old
    def defer_retry(self,key):
        if self.defer and key=='ling':return True
        return super().defer_retry(key)

def trial(**change):
    b=Isolated(**dict(FORWARD,**change))
    f,op=min((f,a) for f,actions in b.actions.items() for a in actions if a[0]=='deploy' and a[1]['key']=='soul1')
    b.actions[f].remove(op)
    b.actions.setdefault(22,[]).append(op)
    return b.run_frames()['log']

def trace(log):
    def ling(kind):
        return [e for e in log if e['event']==kind and e.get('source',e.get('name'))=='ling']
    failure=ling('launch_failed')[0]
    shots=ling('launch')
    hits=ling('hit')
    skill=next(e for e in ling('skill') if e['frame']>shots[23]['frame'])
    kill=next(e for e in log if e['event']=='kill' and e['id']==hits[23]['target'])
    return [failure['frame'],shots[14]['frame'],shots[23]['frame'],skill['frame'],
            hits[23]['frame'],round(hits[23]['amount'],3),round(hits[27]['hp'],3),
            kill['count'],kill['frame'],len(shots)]

def run(out):
    with (out/'hits.csv').open(encoding='utf-8-sig') as source:
        observed=list(csv.DictReader(source))
    with (out/'order.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['mode','failed_F','next_release_F','release24_F','skill_F','impact24_F',
                    'damage24','remaining_after28','kill_count','kill_F','releases','contacts_within1','normal_staff_within1'])
        for mode,opts in [('current',{}),('delay_check',dict(delay=True)),
                          ('next_tick',dict(defer=True)),('release_stat',dict(ling_on_impact=False))]:
            log=trial(**opts)
            row=trace(log)
            for k,kind in [('observed_F','hit'),('staff_F','launch')]:
                pred=[e['frame'] for e in log if e['event']==kind and e.get('source',e.get('name'))=='ling']
                if len(pred)!=33:
                    row.append(None) # ordinal correspondence broken
                    continue
                errors=[pred[int(x['shot'])-1]-float(x[k]) for x in observed if x['shot']!='cancel'
                        and x[k] and (k!='staff_F' or int(x['shot'])<=24)]
                row.append(sum(abs(e)<=1 for e in errors))
            print(mode,row)
            w.writerow([mode,*row])
if __name__=='__main__':run(Path(sys.argv[1]))

