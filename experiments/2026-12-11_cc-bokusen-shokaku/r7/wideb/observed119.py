"""Compare actual paused HUD vs stock replay. No state corrections.
Use only successful, recognized actions from the contiguous opening.
"""
from search119 import *
def observe(key):
    root=HERE.parents[3]/'tmp/cc/film'/('G3A'+key)
    rows=[json.loads(line) for line in (root/'index.jsonl').read_text('utf8').splitlines()]
    steps=[x for x in read('live117')['steps'] if x['op'] not in ('run','until')]
    table={s['id']:e for s,e in zip(steps[:56],P['events'])}
    table.update(mag3=P['events'][57],edge204=P['events'][58])
    if key=='124':
        table['third_drone']=dict(table['third_drone'],pos=[6,0])
        table['right_drone']=dict(table['right_drone'],pos=[7,1])
    seq=[]; points={};fix=[]
    for n,x in enumerate(rows):
        if x.get('error'):break
        t=x['game_t']
        if x['op'] not in ('run','until'):
            if x['id'] not in table:break
            e=table[x['id']]
            if x['id']=='mantra_s3' and x.get('observed',{}).get('skill_ready'):
                deployed=next(q['t'] for q in seq if q.get('name')=='マントラ')
                if t<deployed+9:
                    fix.append([t,round(deployed+9,3)])
                    t=fix[-1][1]
            seq.append(dict(e,t=t))
        points[t]=x
    p=dict(P,events=seq)
    b=Sim(p,False)
    b.run(max(points)+.01,points,30)
    values=[[points[f['t']]['id'],f['t'],points[f['t']]['cost'],f['dp'],points[f['t']]['enemies'][0],f['kills']] for f in b.frames if f['t'] in points and points[f['t']].get('enemies') and (not b.errors or f['t']<b.t)]
    out=dict(seed=p['seed'],recording=key,mantra_minimum=fix,result=result(b),errors=b.errors,leaks=b.leaks,hud=values)
    save('observed119_'+key,out)
    print(key,fix,result(b),len(values),[x for x in values if x[2]!=x[3] or x[4]!=x[5]][-5:])
if __name__=='__main__':
    for k in sys.argv[1:]:observe(k)

