"""Replay the measured first two S3 windows. Compare central diversion and ridge HP."""
from ridge8_bends import Bends, recorded_actions, align_ready, rows, T, HERE, ProcessPoolExecutor, json

def compare(case):
    k,early=case
    a=recorded_actions([r for r in align_ready(rows(k))[0] if r['game_t']<100])
    for i,e in enumerate(a):
        if e.get('name')=='マントラ' and e['op']=='skill':
            e['t']=max(e['t'],round(a[23]['t']+9,3))
    cfg=dict(ines_s2_dp='launch',ines_s2_windup_f=9,nerve_splash=1.3,trago_s3_impact_f=1)
    b=Bends(dict(T,events=a,seed=3106,model=cfg))
    b.early=early
    b.run(500,pause=100)
    hits=[(round(r['t'],2),r['target']) for r in b.log if r['event']=='hit' and r.get('source')=='トラゴーディア'
          and r['kind']=='arts' and r['t']>87]
    bursts=[round(r['t'],2) for r in b.log if r['event']=='burst' and r.get('id')==8]
    return dict(k=k,early=early,end=round(b.t,2),errors=b.errors,bursts=bursts,hits=hits,ridge=8 in b.enemies)

if __name__=='__main__':
    ks=(85,87,91,92)
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(compare,[(k,i/40) for i in range(21) for k in ks]))
    (HERE/'ridge92.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    for i in range(0,len(data),len(ks)):
        print(data[i]['early'],['err' if r['errors'] else 'alive' if r['ridge'] else r['bursts'][-1] for r in data[i:i+len(ks)]])
