"""Enemy summons with an independent movement clock. Cart exits are a stress case."""
from math import dist
from routes import table, stats, HZ

def register(units, cfg, analyze):
    toys = {}
    for k,sp in tuple(units.items()):
        raw=table('enemy_database')[k][0]['enemyData']
        for a in raw['skills'] or ():
            if a['prefabKey']=='BornCar':
                token='enemy_1218_bomscr'
                count=raw['spData']['maxSp']
            elif a['prefabKey']=='summon' and 'act38side_scale.damage_resistance' in sp.talents:
                token=next(t['valueStr'] for t in a['blackboard'] if t['key']=='enemy_key')
                count=999
            else:
                continue
            card=stats(dict(id=token,level=0))
            card={**card,'loss':cfg.get('cart_loss',1)}
            units[token]=analyze(card,cfg)
            toys[k]=(token,count,round(a['initCooldown']*HZ),round(a['cooldown']*HZ))
    return toys

def send(e,t,rule,added,note):
    child,stock,delay,interval=rule
    born=getattr(e,'birth',t)
    e.birth=born
    if t-born>=delay and not (t-born-delay)%interval and (t-born-delay)//interval<stock:
        # Keep remaining checkpoints, remove the summoner's waits.
        track=[n for n in e.path[e.idx:] if n[3]]
        if track:
            note('send',e.i,child)
            added.append((child,track,0,e.spec.speed))

def explode(e,allies,hurt,note,conf):
    a=e.spec.talents
    val=a.get('boom.attack@s2mode_boom_atk',e.spec.atk)
    fire=a.get('boom.attack@s2mode_ep_fire_damage',val*a.get('killed.ep_damage_ratio',.2))
    e.hp=0
    e.block.n-=e.spec.weight
    e.block=None
    note('explode',e.i,e.pos)
    for v in list(allies):
        if dist(v.pos,e.xy)<=conf.get('boom_radius',1.1):
            hurt(v,val*conf.get('atk',1),'arts',e)
            v.heat=getattr(v,'heat',0)+fire
            if v.hp>0 and v.heat>=1000:
                v.heat=0
                hurt(v,conf.get('burn',1200),'arts',e)
                note('burn',v.name)
