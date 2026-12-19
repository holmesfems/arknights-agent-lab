"""Factorial R7 Run 50 replays and archived plans. No device access."""
from run50_block import Trial,squad,DEST,r6,ProcessPoolExecutor,product
from run50 import Model,OUT,SEEDS
from collections import Counter
from block_rules import route_score,bucket

OPTIONS=list(product(('off','inner','multi'),(False,True),(False,True)))
def config(opt):
    return dict(zip(('block_offset','aggro_bins','project_route'),opt))

def run(task):
    opt,mode,seed=task
    b=Trial(dict(squad.inputs(),seed=seed,model=config(opt)))
    b.mode,b.fish_cost=mode,2
    sample={}
    if seed==0:
        b.run(330,pause=105.9)
        for i in (14,15):
            if i in b.enemies:
                e=b.enemies[i]
                score=route_score(e,b.stage.walls) if b.project_route else e['remaining']
                sample[i]=[e['pos'],score,bucket(score) if b.aggro_bins else score,e['hp'],e['nerve']]
    result=b.run(330)
    win=result['outcome']=='VICTORY' and (b.done,b.life,b.kills)==(71,1,57) and not b.errors and not b.leaks
    row=dict(opt=opt,mode=mode,seed=seed,outcome=result['outcome'],win=win,stop=b.t,
             done=b.done,kills=b.kills,life=b.life,leak=b.leaks[:1],errors=b.errors[:1],
             pair=[(x['id'],x['t'],x['source']) for x in b.log if x['event']=='kill' and x['id'] in (14,15)],
             caught=next((x['t'] for x in b.log if x['event']=='block' and x['id']==19),None))
    if seed==0:
        row.update(sample=sample,offsets=[x for x in b.log if x['event']=='block_offset'],
                   aims=[x for x in b.log if x['event']=='attack' and 104<x['t']<109])
    return row

def archived(task):
    name,plan,opt=task
    b=Model(plan,**config(opt))
    r=b.run(210)
    return dict(name=name,opt=opt,outcome=r['outcome'],stop=b.t,done=b.done,kills=b.kills,
                leak=b.leaks[:1],errors=b.errors[:1])

if __name__=='__main__':
    plans={p.stem:r6.read(p) for folder in (r6.HERE/'inputs',OUT/'inputs') for p in sorted(folder.glob('*.json'))}
    plans['bridge']=r6.read(r6.HERE/'plans/bridge.json')
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows=list(pool.map(run,product(OPTIONS,('deployment','floor'),(50002,*SEEDS))))
        r6.save(DEST/'block_eval.json',rows,True)
        old=list(pool.map(archived,((k,p,opt) for opt in OPTIONS for k,p in plans.items())))
        r6.save(DEST/'block_archive.json',old,True)
    for opt in OPTIONS:
        print(opt,[(sum(bool(x['caught']) for x in group),sum(x['win'] for x in group),
                    dict(Counter(x['outcome'] for x in group)))
                    for group in ([x for x in rows if x['opt']==opt and x['mode']==m] for m in ('deployment','floor'))])
