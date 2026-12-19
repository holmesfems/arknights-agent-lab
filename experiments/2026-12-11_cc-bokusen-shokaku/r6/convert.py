"""Read archived pauses and gestures. No commands are sent to a device."""
import csv, re, hashlib
from bisect import bisect_left
from engine import *
FILM=ROOT.parents[1]/'tmp/cc/film'
MAPPING=read(ROOT/'g3/mapping.json')
ACTIONS={a['gesture']['id']:a['prediction'] for a in MAPPING if 'gesture' in a}
ACTIONS.update(zip(('closure3','decoy','stone7','retreat_decoy'),
                   [a['decoy_only'] for a in MAPPING if 'decoy_only' in a]))
for key,q in dict(horse_again=[7,3],stop_top=[5,0],stone5top=[5,0],stone7top=[7,0],
                  upper160=[7,0],upper164=[7,0],stone6below=[6,1],below_monkey=[6,1],
                  lower154=[3,3],replace168=[7,0],replace172=[7,0]).items():
    ACTIONS[key]=dict(ACTIONS['stone'],pos=q)
ACTIONS.update(knife2=dict(op='device',value='Knife',pos=[0,1],cost=20),
               fortune_side=dict(op='device',value='Fortune',pos=[4,2],cost=0),
               second_drone=dict(ACTIONS['drone'],pos=[3,1]),
               ines_return=dict(op='deploy',name='イネス',pos=[5,0],facing='left'),
               ines5=ACTIONS['ines4'],mantra2=ACTIONS['mantra_s3'],trago3=ACTIONS['trago_again'])
# Video annotations, never used for mechanics. Timing intervals are observation bounds.
DEATH={'G3A03':[5730,5755],'G3A04':[5773,5785],'G3A05':[5795,5978]}
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def convert(name,parts):
    plan=read(ROOT/'g28/plans/center.json')
    if name=='G3A01':
        plan['loadout']['イネス']=3
    plan['events']=[]
    stream=[]; segments=[]; origin=0; blocked=False
    for p in parts:
        source=read(p/'plan.json')['steps']
        raw=(p/'index.jsonl').read_bytes()
        rows=[json.loads(line) for line in raw.decode('utf8').splitlines()]
        if not rows: continue
        stamps=[]
        if (p/'battle.frames.csv').exists():
            with (p/'battle.frames.csv').open(encoding='utf-8-sig') as f:
                stamps=[(float(x['elapsed_sec']),int(x['frame'])) for x in csv.DictReader(f)]
        clock=origin
        idx=0
        for row in rows:
            key=row['id']
            while idx<len(source) and source[idx]['id']!=key:idx+=1
            g=source[idx] if idx<len(source) else {}
            idx+=1
            if row.get('gauge_s') is not None and row['game_t']>=origin:
                clock=0
            t=round(clock+row['game_t'],5)
            error=row.get('error')
            desired=ACTIONS.get(key)
            if g.get('expect_stone_cooldown'):
                # A retry can keep its label while changing the board location.
                where={(1214,207):(8,0),(945,207):(5,0),(1126,212):(7,0),(1030,294):(6,1),
                       (742,465):(3,3),(1145,425):(7,3),(1145,401):(7,2),
                       (1420,638):(9,5),(1360,425):(9,3),(1375,458):(9,3)}
                q=where.get((g.get('tx'),g.get('ty')))
                desired=dict(ACTIONS['stone'],pos=list(q)) if q else None
            if desired and desired.get('name')=='イネス' and desired['op']=='deploy' and plan['loadout']['イネス']==3:
                desired=dict(desired,cost=0)
            effect=row['op'] not in ('run','until')
            status='failed' if error else 'sample'
            if effect and not error:
                status='logged'
                if not g or not desired or g.get('op')!=row['op']:
                    blocked=True
                if blocked:status='unmapped'
                else:
                    a=dict(desired,t=t)
                    if g.get('lab_pos'):a['pos']=g['lab_pos']
                    if name=='G3A05' and key=='wave2b':
                        a=dict(ACTIONS['drone'],pos=desired['pos'],t=t)
                        status='misplaced_drone'
                    if plan['events'] and t<plan['events'][-1]['t']:
                        raise ValueError((p,key,'nonmonotonic'))
                    plan['events'].append(a)
            obs=dict(part=p.name,id=key,t=t,local=row['game_t'],status=status,
                     frame=stamps[min(len(stamps)-1,bisect_left(stamps,(row['wall_s'],)))][1]
                     if stamps and 'wall_s' in row else None,
                     dp=row.get('cost'),slots=row.get('deploy_left'),life=row.get('life'),
                     kills=(row.get('enemies') or [None])[0],sp=row.get('observed',{}).get('skill_ready'),
                     error=error,anchor=row.get('gauge_s'),checkpoint=row.get('checkpoint'))
            card=re.search(r'card_count expected (\d+), got (\d+)',error or '')
            obs.update(condition=row.get('condition'),observed=row.get('observed'),card_count=int(card[2]) if card else row.get('card_count'),
                       expected_cards=g.get('expect',{}).get('card_count'),stock=row.get('stone_stock'),
                       hand=row.get('hand'),selected_ms=row.get('selected_ms'),
                       original_step=idx-1 if g else None)
            if effect:
                obs['gesture']={k:g[k] for k in ('tx','ty','x','y','dir','card_x') if k in g}
                obs['intended']=dict(desired,t=t) if desired else None
                if status in ('logged','misplaced_drone'):obs['event']=len(plan['events'])-1
            stream.append(obs)
        segments.append(dict(part=p.name,offset=origin,input_hash=digest(p/'plan.json'),
                             log_hash=hashlib.sha256(raw).hexdigest(),planned=len(source),logged=len(rows),
                             unexecuted=[g['id'] for g in source[idx:]]))
        origin=stream[-1]['t']
    if not stream:return
    save('inputs/'+name+'.json',plan,True)
    save('logs/'+name+'.json',dict(parts=segments,stream=stream,death_frames=DEATH.get(name)))
    print(name,len(stream),len(plan['events']),origin,[o['id'] for o in stream if o['status']=='unmapped'])

if __name__=='__main__':
    groups=defaultdict(list)
    for p in sorted(FILM.glob('G3A*')):
        if (p/'index.jsonl').exists() and (p/'plan.json').exists():
            groups[re.match('G3A[0-9]+',p.name)[0]].append(p)
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--through',type=int)
    args=parser.parse_args()
    for n,parts in groups.items():
        if args.through is None or int(n[3:])<=args.through:convert(n,parts)

