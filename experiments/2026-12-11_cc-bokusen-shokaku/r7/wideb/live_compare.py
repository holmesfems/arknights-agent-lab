"""Compare paused HUD observations with launch-mode replay at recorded action times."""
from dp_panel import T,start,HERE,json
FILM=HERE.parents[3]/'tmp/cc/film'
def rows(k):
    data=[]
    offsets={58:89.45,63:89.08}
    for suffix in ('','b') if k in offsets else ('',):
        path=FILM/f'G3A{k}{suffix}'/'index.jsonl'
        for line in path.read_text('utf8').splitlines():
            r=json.loads(line)
            if r.get('error') and r['op'] not in ('run','until'):break
            if r['id'] in ('wave3','drone','bend_stone') and r['op']=='device':
                plan=json.loads((path.parent/'plan.json').read_text('utf8'))
                step=next(x for x in plan['steps'] if x['id']==r['id'])
                r['board_pos']={(1420,638):[9,5],(1360,425):[9,3],(1040,352):[6,2],
                    (927,205):[5,0],(1033,209):[6,0],(1145,425):[7,3],(1145,401):[7,2]}[step['tx'],step['ty']]
            if suffix and r['game_t']<80:r['game_t']=round(r['game_t']+offsets[k],2)
            data.append(r)
    return data
def align_ready(obs):
    """Estimate the skill interval from adjacent gauge readings, retaining the raw log."""
    obs=[dict(x) for x in obs]
    changes=[]
    for i,x in enumerate(obs):
        if x['id']!='mantra_s3' or not x.get('observed',{}).get('skill_ready'):continue
        deploy=next((r for r in reversed(obs[:i]) if r['id']=='mantra'),None)
        if not deploy or x['game_t']-deploy['game_t']>=9:continue
        reads=[(obs[j-1],r) for j,r in enumerate(obs) if j and 'gauge_s' in r]
        left=next((r for a,r in reads if a is deploy),None)
        right=next(((a,r) for a,r in reads if a['game_t']>=x['game_t']),None)
        if not left or not right or right[0]['id']!='check95':continue
        delta=right[1]['gauge_s']-right[0]['game_t']-(left['gauge_s']-deploy['game_t'])
        if delta<=0 or delta>.2:continue
        t=round(x['game_t']+delta,3)
        if t>=obs[i+1]['game_t']:continue
        changes.append([x['id'],x['game_t'],t])
        x['game_t']=t
    return obs,changes
def recorded_actions(obs):
    template=json.loads((HERE/'live64.json').read_text('utf8'))
    ids=[x['id'] for x in template['steps'] if x['op'] not in ('run','until')]
    lookup=dict(zip(ids,T['events']))
    lookup['bend_stone']=dict(lookup['wave0'],pos=[6,2])
    lookup.update(zip(('decoy','retreat_decoy','ines_return','ines5'),T['events'][41:45]))
    lookup.update(zip(('third_drone','gate_first','gate_second'),T['events'][45:48]))
    a=[]
    for x in obs:
        if x['op'] in ('run','until'):continue
        e=lookup[x['id']]
        if not (x['op']==e['op'] or x['op']=='withdraw_token' and e.get('value')=='ResetCenter'):
            raise ValueError(x['id'])
        a.append(dict(e,t=x['game_t']))
        if 'board_pos' in x:a[-1]['pos']=x['board_pos']
    return a
def compare(k,seed=1791,aligned=False):
    obs,changes=align_ready(rows(k)) if aligned else (rows(k),[])
    a=recorded_actions(obs)
    b=start(dict(T,events=a),seed,'launch')
    last={x['game_t']:x for x in obs}
    b.run(obs[-1]['game_t']+.05,samples=sorted(last))
    out=[]
    for f in b.frames:
        if f['t'] not in last:continue
        x=last[f['t']]
        out.append([x['id'],f['t'],x['cost'],f['dp'],x['enemies'][0],f['kills']])
    return dict(run=k,seed=seed,end=b.t,errors=b.errors,leaks=b.leaks,samples=out,
                adjustments=changes,deaths=b.deaths)
if __name__=='__main__':
    import sys
    for k in map(int,sys.argv[1:]):
        data=compare(k)
        (HERE/f'live_compare_{k}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
        print(k,data['end'],data['errors'][:1],[r for r in data['samples'] if r[2]!=r[3] or r[4]!=r[5]][-10:])
