"""Strict replay of the recorded JP Run 50. No device or control imports."""
from model import Model, OUT, r6, sys
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from statistics import mean
import argparse
sys.path.insert(0,str(OUT.parent/'g28'/'r50'))
import squad

SOURCE=OUT.parent/'g25_run50'
DEST=OUT/'run50_results'
class Run50(squad.Run50,Model):
    """Cooperative roster overrides followed by the R7 engine."""

class Contact(squad.CoinContact,Model):
    """Sensitivity only. Coin carrier waiting and recovery from the older experiment."""

CHAIN=dict(jump_in_area=False,jump_priority=0,jump_range=2.3)
PROFILES={'default':{},'wind':{},'chain':CHAIN,'reach':dict(reach=.2),
          'wide_chain':dict(CHAIN,reach=.2),'contact':dict(CHAIN,base_transfer=True,reach=.2,jump_flight=.1)}
SEEDS=[0,16,2038,2094,2162,2174,2241,27597,*range(2000,2016)]

def historical(b):
    # Retain the pre-adoption control for previously published comparisons.
    # Retain old shadow slot behavior.
    b.cfg['shadow_seconds']=b.plan.get('model',{}).get('shadow_seconds',0)
    b.soldier_wait_f=b.plan.get('model',{}).get('soldier_wait_f',0)
    b.ines_wait_f=0
    b.ash_defer=False
    b.ash_line=False
    b.defense_order='percent_first'
    b.enemy_stack='add'
    b.solo_jump=False
    b.keep_mantra=False
    b.nerve_first_tick_f=30
    b.windup_reaim=False
    b.jump_on_gain=False
    b.release_on_exit=False
    b.air_margin=0
    b.cfg['fly_gate']=b.plan.get('model',{}).get('fly_gate',0)
    b.enemy_cancel_f={}
    b.cfg['coin_interval']=b.plan.get('model',{}).get('coin_interval',r6.battle.MODEL['coin_interval'])
    b.release_on_death=False
    b.recall_chain=False  # Historical swept segment used the profile's reach.
    b.recall_flight=False
    b.regular=b.coins=False
    b.air_windup_f=None
    b.legacy_coins=True
    b.cfg['coin_windup']=b.plan.get('model',{}).get('coin_windup',r6.battle.MODEL['coin_windup'])
    overrides=b.plan.get('model',{})
    b.cfg.update(jump_priority=overrides.get('jump_priority',1),
                 jump_in_area=overrides.get('jump_in_area',True))
    return b

def make(key='default',seed=0,*,legacy=False):
    plan=dict(squad.inputs(),seed=seed,model=PROFILES[key].copy())
    cls=Contact if key=='contact' else Run50
    b=cls(plan)
    if key=='contact':
        b.enemy_cancel_f={}
        b.legacy_coins=True
        b.cfg['coin_windup']=r6.battle.MODEL['coin_windup']
        b.cfg['coin_interval']=r6.battle.MODEL['coin_interval']
    if key=='wind':b.enemy_windup_f={'抜山':18,'浪裏玄跳':14}
    assert cls.run is Model.run and b.limit==5 and b.dp==10 and len(b.load)==13
    assert b.heal_on_burst and len(plan['events'])==71
    return historical(b) if legacy else b

def replay(task):
    key,seed,*options=task
    b=make(key,seed,legacy=bool(options and options[0]))
    r=b.run(330)
    win=r['outcome']=='VICTORY' and b.done==71 and not b.errors and b.kills==57 and b.life==1
    return dict(profile=key,seed=seed,outcome=r['outcome'],strict=win,t=b.t,kills=b.kills,
                done=b.done,life=b.life,leak=b.leaks[:1],error=b.errors[:1])

def audit(key='default',seed=0,*,legacy=False):
    obs={x[0]:x[1:] for x in r6.read(SOURCE/'observed.json')['observations']}
    b=make(key,seed,legacy=legacy)
    r=b.run(330,list(obs))
    states=[]
    for f in r['frames']:
        t=f['t']
        if t not in obs:continue
        label,*truth=obs[t]
        pred=[f['kills'],int(f['dp']),f['slots']]
        states.append(dict(t=t,id=label,observed=truth,model=pred))
    leak=b.leaks[0]['id'] if b.leaks else None
    names={e['id']:e['name'] for e in b.log if e['event']=='spawn'}
    return dict(profile=key,seed=seed,states=states,mae=[round(mean(abs(x['observed'][i]-x['model'][i]) for x in states),3) for i in range(3)],
                actions=b.actions,events=[x for x in b.log if x['event'] in ('spawn','block','unblock','capture','burst','death','leak','kill','cage_heal') or x.get('name')==squad.HOS and x['event']=='attack'],
                stage=b.stage.events,leak=b.leaks[:1],damage=dict(b.credit.get(leak,{})),names=names)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--legacy',action='store_true',help='Reproduce pre-adoption jump controls')
    args=parser.parse_args()
    output=DEST if args.legacy else DEST/'adopted'
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows=list(pool.map(replay,[(k,s,args.legacy) for k in PROFILES for s in SEEDS]))
    r6.save(output/'runs.json',rows,True)
    for k in PROFILES:
        group=[r for r in rows if r['profile']==k]
        print(k,Counter((x['outcome'],round(x['t'],2),x['kills']) for x in group).most_common(5),sum(x['strict'] for x in group))
    r6.save(output/'baseline.json',audit(legacy=args.legacy),True)
    longest=max((r for r in rows if r['outcome']!='INVALID'),key=lambda r:r['t'])
    r6.save(output/'longest.json',audit(longest['profile'],longest['seed'],legacy=args.legacy),True)
