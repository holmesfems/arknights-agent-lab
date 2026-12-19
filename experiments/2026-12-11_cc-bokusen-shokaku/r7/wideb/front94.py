"""Test the observed central diagonal and slow overlap after Ines returns in A85."""
from upper_corner import state, dist, HERE, json
from itertools import product

def diagonal(e,enter=.45,exit_x=3.6):
    p=e['_path']
    if len(p)<3 or p[0][1]!=(4,-1) or p[1:3]!=[('MOVE',(4,0),None),('MOVE',(3,0),None)]:return
    def length():
        z=[x[1] for x in p[:4]]+[e['pos']]
        return sum(dist(u,v) for u,v in zip(z,z[1:]))
    before=length()
    p[2]=('MOVE',(3,enter),None)
    p[1]=('MOVE',(exit_x,0),None)
    e['remaining']+=length()-before

def compare():
    b=state(3106)
    b.run(500,pause=160.9)
    out=[]
    for bend,overlap,manual in product((False,True),(True,False),(True,False)):
        c=b.fork(b.plan)
        if bend:
            for e in c.enemies.values():diagonal(e)
        if not overlap:
            c.shadow=c.shadow-c.units['イネス']['area']
        if not manual:c.ready_at[3,0]=200
        trace=[]
        for t in (163.8,165,166,168,170,172,176,180):
            r=c.run(500,pause=t)
            if r!=c:break
            lead=min((e for e in c.enemies.values() if e['id'] in (18,19,26,30,32)),key=lambda e:e['remaining'])
            trace.append([t,lead['id'],*[round(v,3) for v in lead['pos']]])
        out.append(dict(bend=bend,overlap=overlap,manual=manual,trace=trace,
                        stones=[[round(x['t'],2),x['pos']] for x in c.log if x['event']=='stone' and x['t']>160],
                        end=round(c.t,2),leaks=c.leaks))
    return out

if __name__=='__main__':
    data=compare()
    (HERE/'front94.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    for r in data:
        print(r['bend'],r['overlap'],r['manual'],r['trace'][:2],r['stones'],r['end'],[x['id'] for x in r['leaks']])
