"""Deterministic single-wave stage compiler. Coordinates are (column, row from top)."""
from pathlib import Path
from hashlib import sha256
import json,sys

HZ=30
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from seven_stage import scheduler
def tick(t):
    n=round(t*HZ)
    if abs(t*HZ-n)>1e-5:raise ValueError("non-integral game frame")
    return n

def expand(waves):
    if len(waves)!=1:raise ValueError("inter-wave gating not implemented")
    wave=waves[0]
    fragments=[]
    for j,fragment in enumerate(wave['fragments']):
        actions=[]
        for action in fragment['actions']:
            if action['blockFragment'] or action['randomType']!='ALWAYS' or action['hiddenGroup']:
                raise ValueError("conditional fragment")
            if action['actionType']=='DISPLAY_ENEMY_INFO':continue
            if action['actionType']!='SPAWN':raise ValueError(action['actionType'])
            actions.append(action)
        fragments.append(dict(fragment,actions=actions))
    # Reuse the original one-wave scheduler, retaining the fragment index
    # separately for experiments on the cost of crossing a fragment boundary.
    seq=scheduler(dict(waves=[dict(wave,fragments=fragments)]))
    events=[]
    for j,frag in enumerate(fragments):
        for _ in range(sum(a['count'] for a in frag['actions'])):
            e=next(seq)
            events.append(dict(frame=tick(e.t),fragment=j,enemy=e.enemy,route=e.route))
    return sorted(events,key=lambda x:x['frame'])

def indicators(level):
    """Retain source actions discarded by the spawn-only projection."""
    wave,=level['waves']
    cursor=tick(wave['preDelay'])
    marks=[]
    for j,frag in enumerate(wave['fragments']):
        cursor+=tick(frag['preDelay'])
        duration=0
        for a in frag['actions']:
            delay=tick(a['preDelay'])
            if a['actionType']=='DISPLAY_ENEMY_INFO':
                kind='info'
            elif a['actionType']=='SPAWN':
                duration=max(duration,delay+tick(a['interval'])*(a['count']-1))
                if not a['autoPreviewRoute']:continue
                kind='preview'
            else:raise ValueError(a['actionType'])
            marks.append(dict(kind=kind,fragment=j,route=a['routeIndex'],
                              nominal=cursor+delay,fragment_start=cursor))
        cursor+=duration
    return marks

def write_indicators(raw,path):
    payload=dict(level_sha256=sha256(raw).hexdigest(),
                 marks=indicators(level:=json.loads(raw.decode('utf-8-sig'))),
                 actions=[[[tick(a['preDelay']),a['routeIndex'],a['actionType']=='SPAWN']
                           for a in f['actions']] for f in level['waves'][0]['fragments']])
    Path(path).write_text(json.dumps(payload,indent=1)+'\n','utf8')

def midpoint_order(actions):
    """Experimental unstable sort by delay, preserving the source list for other runs."""
    seq=list(actions)
    def partition(left,right):
        i,j=left,right
        pivot=seq[(left+right)//2][0]
        while i<=j:
            while seq[i][0]<pivot:i+=1
            while seq[j][0]>pivot:j-=1
            if i<=j:
                seq[i],seq[j]=seq[j],seq[i]
                i+=1
                j-=1
        if left<j:partition(left,j)
        if i<right:partition(i,right)
    if seq:partition(0,len(seq)-1)
    return seq

def schedule(data,policy="nominal",ties="input"):
    marked=policy in ('indicators','split_preview','double_info')
    if not marked and policy not in ("nominal","group","unit","fragment"):raise ValueError(policy)
    if marked or ties=='midpoint':
        meta=json.loads((HERE/'indicators.json').read_text('utf8'))
        if data['source_sha256'][0]!=meta['level_sha256']:raise ValueError('stage source mismatch')
    if marked:
        # Experimental: one tick each for preview dispatch and presentation.
        # Popups have one dispatch tick. Test equal-time ordering separately.
        extra=[]
        for mark in meta['marks']:
            preview=mark['kind']=='preview'
            frame=max(mark['fragment_start'],mark['nominal']-(3*HZ if preview else 0))
            # Hypothesis: preview dispatch precedes tied spawns, presentation follows.
            before=int(preview and policy!='indicators')
            cost=2 if preview or policy=='double_info' else 1
            extra.append(((mark['fragment'],frame),before,cost))
    if ties not in ("input","reverse","midpoint"):raise ValueError(ties)
    order={}
    if ties=='midpoint':
        for j,actions in enumerate(meta['actions']):
            for rank,(_,route,spawn) in enumerate(midpoint_order(actions)):
                if not spawn:continue
                if (j,route) in order:raise ValueError('ambiguous repeated route action')
                order[j,route]=rank
    sign=1 if ties=="input" else -1
    def priority(item):
        index,e=item
        if ties=='midpoint':return e['frame'],e['fragment'],order[e['fragment'],e['route']]
        return e['frame'],sign*index
    seq=sorted(enumerate(data["spawns"]),key=priority)
    previous=None
    group=-1
    for i,(index,e) in enumerate(seq):
        if previous!=e["frame"]:group+=1
        previous=e["frame"]
        if marked:
            when=(e['fragment'],e['frame'])
            wait=i+e['fragment']+sum(cost if slot<when else before
                                     for slot,before,cost in extra if slot<=when)
        else:
            wait={"nominal":0,"group":group,"unit":i,"fragment":i+2*e["fragment"]}[policy]
        yield dict(e,frame=e["frame"]+wait,index=index)

def compile_stage(level,db):
    opts=level['options']
    terrain=level['mapData']
    def xy(p):return [p['col'],len(terrain['map'])-1-p['row']]
    routes=[]
    spawns=expand(level['waves'])
    used={e['route'] for e in spawns}
    for j,r in enumerate(level['routes']):
        if j not in used:
            routes.append(None)
            continue
        if any(r['spawnOffset'].values()) or any(r['spawnRandomRange'].values()) or r['motionMode']!='WALK':
            raise ValueError("unsupported spawn")
        if any(c['type']!='MOVE' or c['randomizeReachOffset'] or any(c['reachOffset'].values()) for c in r['checkpoints']):
            raise ValueError("unsupported checkpoint")
        routes.append([xy(r['startPosition']),*[xy(c['position']) for c in r['checkpoints']],xy(r['endPosition'])])
    enemies={}
    for ref in level['enemyDbRefs']:
        if not ref['useDb'] or ref['overwrittenData'] or ref['level']!=0:raise ValueError(ref)
        e=next(e for e in db['enemies'] if e['Key']==ref['id'])['Value'][0]['enemyData']
        attr=e['attributes']
        stats={}
        for key in ('maxHp','atk','def','magicResistance','moveSpeed','attackSpeed','baseAttackTime'):
            if not attr[key]['m_defined']:raise ValueError(key)
            stats[key]=attr[key]['m_value']
        enemies[ref['id']]=dict(stats,name=e['name']['m_value'],skills=e['skills'] or [])
    return dict(options=opts,tiles=[[terrain['tiles'][n]['tileKey'] for n in row] for row in terrain['map']],
                routes=routes,enemies=enemies,spawns=spawns)

def load():
    return json.loads((HERE/'stage.json').read_text('utf8'))

if __name__=='__main__':
    sources=[Path(x).read_bytes() for x in sys.argv[1:3]]
    data=compile_stage(*(json.loads(x.decode('utf-8-sig')) for x in sources))
    data['source_sha256']=[sha256(x).hexdigest() for x in sources]
    (HERE/'stage.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n','utf8')
    write_indicators(sources[0],HERE/'indicators.json')
    print(len(data['spawns']),data['spawns'][-1])
