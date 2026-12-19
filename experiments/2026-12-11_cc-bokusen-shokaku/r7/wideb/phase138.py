"""Reproduce the measured inputs from A121, ending at the last stone before Closure."""
from fork119 import *
def opening():
    root=HERE.parents[3]/'tmp/cc/film/G3A121'
    steps=[x for x in read('live117')['steps'] if x['op'] not in ('run','until')]
    table={s['id']:e for s,e in zip(steps,P['events'])}
    seq=[]
    for line in (root/'index.jsonl').read_text('utf8').splitlines():
        row=json.loads(line)
        if row['op'] not in ('run','until'):
            seq.append(dict(table[row['id']],t=row['game_t']))
        if row['id']=='wave5':break
    return dict(P,events=seq)
if __name__=='__main__':
    p=opening()
    save('phase138',p)
    g=snap(p,103.9)
    h=pickle.loads(g)
    for e in p['events'][-13:]:
        if e['t']>=104:
            step(h,e['t'])
            print(e['t'],h.dp,h.rec.phase,h.rec.next_tick(h.dp))
    rows=[]
    for i in range(35):
        t=round(108.5+i/30,4)
        q=edit(p,{108.5:t})
        b=test(g,q,140)
        rows.append([t,result(b)])
    print('earliest bend+drone',next((x for x in rows if x[1][2]=='ok'),None))
    g=snap(p,139.75)
    for i in range(100):
        t=round(139.8+i/30,4)
        q=edit(p,{139.8:t})
        b=test(g,q,143)
        if not b.errors:
            print('earliest wave5',t,result(b))
            save('phase138_later',q)
            break

