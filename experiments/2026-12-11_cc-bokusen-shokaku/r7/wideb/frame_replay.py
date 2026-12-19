"""Sensitivity of winning traces to a shared 30 Hz input grid."""
from wait_stone import Model, HERE, json, ProcessPoolExecutor
FILES=['first_clear_136','second_clear_459','adaptive_policy_729','adaptive_policy_853','adaptive_policy_874','hp_fast_935','hp_fast_939','hp_fast_980','two_routes_474','two_routes_1146']
def rounded(p,cut=0):
    return dict(p,events=[dict(e,t=round(round(e['t']*30)/30,7)) if e['t']>=cut else e for e in p['events']])
def run(name):
    p=json.loads((HERE/(name+'.json')).read_text('utf8'))
    rows=[]
    for cut in (0,176):
        q=rounded(p,cut)
        b=Model(q)
        r=b.run(500)
        if b.kills==57:
            q=dict(q,events=q['events'][:b.done])
            b=Model(q)
            r=b.run(500)
            assert r['outcome']=='VICTORY'
            if not cut:(HERE/(name+'_frames.json')).write_text(json.dumps(q,ensure_ascii=False,indent=2),'utf8')
        rows.append((cut,b.t,b.kills,r['outcome'],b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else None))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        data=dict(zip(FILES,pool.map(run,FILES)))
    print(data)
    (HERE/'frame_replay.json').write_text(json.dumps(data,indent=2),'utf8')
