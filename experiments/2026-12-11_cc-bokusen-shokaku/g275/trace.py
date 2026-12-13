"""Offline replay. Run from experiment root. Each version runs in a fresh interpreter."""
from pathlib import Path
import csv, json, os, sys, subprocess
OUT=Path(__file__).resolve().parent
if len(sys.argv)==1:
    for v in ['G2','A','B','C','plus','P','Q','F']:
        subprocess.run([sys.executable,'-B','-X','utf8',__file__,v],check=True)
    sys.exit()
v=sys.argv[1]
os.environ['G275_MODEL']=v
sys.path.insert(0,str(OUT.parent/({'G2':'g25_old','A':'g25_next'}.get(v,'g275'))))
sys.path.append(str(OUT.parent))
from battle import simulate, load, DATA
if v=='plus':
    from inscription import simulate
if v=='P':
    from prts_model import simulate
if v in ('Q','F'):
    from shoal import simulate
def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding='utf8')
def rows(lab):
    p=load(lab)
    if lab=='D02' and v in ('B','C','plus','P','Q','F'):
        for a in p['events']:
            if a.get('value')=='ReleaseCage':
                a['pos']=[6,3]
        save('D02_right.json',p)
    if v=="F":p["stage"]={"fortune_exit":True}
    return p
def ids(f,pos):
    return [int(i) for i,e in f['enemies'].items() if e.get('block')==pos]
def run(lab,label,plan,hz=10,full=False):
    samples=[x/5 for x in range(901)] if full else []
    samples+=[42.4,99.7,115,119.5,121,122,133,135.9,140,145.8,154,160.6]
    r=simulate(plan,180,True,sorted(set(samples)),hz)
    if not r.get('metrics'):raise ValueError(r.get('errors'))
    frames={f['t']:f for f in r['frames']}
    leak=r['metrics']['cause']
    if full:
        print(v,lab,leak,flush=True)
        if v in ('C','plus','P','Q','F'):
            save(lab+('' if v=='C' else '-'+v)+'-trace.json',r)
        compact=[]
        for t,f in frames.items():
            if round(t*5,5)%1:continue
            compact.append([t,f['kills'],round(f['dp'],1),f['slots'],
                [[i,e['name'],*[round(x,2) for x in e['pos']],e.get('hidden'),e.get('block'),round(e['hp']),e.get('nerve'),e.get('paralysis')] for i,e in f['enemies'].items() if e.get('pos')],
                [[n,*u['pos'],round(u['hp'])] for n,u in f['units'].items()],f.get('stage',{}).get('glyphs',[])])
        save(lab+'-'+v+'.js.json',compact)
        save(lab+'-'+v+'-events.json',dict(actions=r['errors'],log=r['log'],stage=r['stage_events']))
    def fish(t):
        return {i:[*[round(x,1) for x in e['pos']],e.get('block'),e.get('hidden')] for i,e in frames[t]['enemies'].items() if e['name']=='浪裏玄跳'}
    def short(t):
        return [frames[t]['kills'],frames[t]['slots']]
    return dict(lab=lab,condition=label,first_error=r['errors'][:1],leak=leak,
        early=short(42.4),mid=short(99.7),late=short(140),
        right119=ids(frames[119.5],'彷徨の檻@6,3'),right122=ids(frames[122],'彷徨の檻@6,3'),
        fish={t:fish(t) for t in (115,119.5,121,133,135.9,145.8,154,160.6)},
        surfaces=[a for a in r['stage_events'] if a['op']=='surface' and a['t']>=110],
        kills=[(e['t'],e['id']) for e in r['log'] if e['event']=='kill' and e['id']<len(DATA['spawns'])])
out=[]
for lab in ['D02','water8']:
    p=rows(lab)
    out.append(run(lab,v,p,full=True))
    if v not in ('A','C'):continue
    for hz in (5,15,20,30,60):
        out.append(run(lab,str(hz)+'Hz',p,hz))
    for name,m in dict(stone1=dict(stone_layers=1,paired_slow=1),ground2=dict(ground_layers=2),
                 cageSeal=dict(stage=dict(cage_seals=True)),noWarp=dict(stage=dict(adjacent_vacancy=False)),
                 noRetaliate=dict(retaliate_cancel=False),small=dict(nerve_splash=1.3),
                 big=dict(nerve_splash=1.7),surface=dict(stage=dict(swim_rule='surface')),
                 wait=dict(stage=dict(swim_rule='reachable')),lateEntry=dict(cage_entry=True),
                 wall2=dict(stage=dict(wall_hits=2)),coin=dict(coin_targets=1),
                 aim=dict(retaliate_aim=True),slowWind=dict(windup=.5),
                 launch=dict(ally_windup=.3),order=dict(lock_target=False),
                 **(dict(noPull=dict(radial=False),noTrait=dict(ash_trait=False),
                 noShadow=dict(shadow_seconds=0),noBase=dict(base_transfer=False),
                 noInterval=dict(interval_slow=False),airOnly=dict(interval_slow=False,base_transfer=False,shadow_seconds=0),
                 oldCage=dict(unlimited=False,radial=False),printCage=dict(cage_print=True)) if v=='C' else {})).items():
        out.append(run(lab,name,dict(p,stage=m.pop('stage',{}),model=m)))
    if lab=='D02':
        q=load(lab)
        for a in q['events']:
            if a.get('value')=='ReleaseCage':a['pos']=[6 if v=='A' else 5,3]
        out.append(run(lab,'otherSide',q))
        out.append(run(lab,'noRelease',dict(q,events=[a for a in q['events'] if a.get('value')!='ReleaseCage'])))
save('probe-'+v+'.json',out)


