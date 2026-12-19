"""One-factor perturbations, no trial-specific model rules."""
from engine import *
CONDITIONS={'reference':{},'no_shortcuts':{'ground_shortcuts':False},
 'first_ready':{'first_interval':0},'first_half':{'first_interval':.5},
 'narrow':{'line_radius':.6},'wide':{'line_radius':.8},'income_lag':{'income_delay':.2},
 'mag_phase':{'mag_phase':.1},'print_fast':{'stage':{'print_delay':.2}},
 'alternate_fish':{'stage':{'previous_tie':False}},'direction':{'stone_nearest':False},
 'coin_flight':{'coin_windup':1.6,'coin_projectile':.2},
 'coin_interval':{'coin_interval':3},'paired':{'line_radius':.6,'coin_windup':1.6,'coin_projectile':.2}}

def run(name):
    p=read(HERE/'inputs'/f'{name}.json')
    t=read(HERE/'logs'/f'{name}.json')['stream'][-1]['t']
    out={}
    for k,cfg in CONDITIONS.items():
        cfg=cfg.copy()
        plan=dict(p,stage=cfg.pop('stage',{}),model=cfg)
        b=Model(plan,trace=True)
        r=b.run(t,[x for x in (12.31,107.29,113.55,120,140,151.8,154.44,160) if x<t])
        out[k]=dict(end=b.t,error=b.errors[:1],leak=b.leaks[:1],kills=b.kills,
                    dp=[(x['t'],x['dp']) for x in r['frames']],nearest=round(b.nearest,4),
                    deaths=[d for d in b.deaths if d['name'] in p['loadout']],
                    aim=[x for x in b.log if x['event'] in ('writer_aim','coin','coin_miss')])
    save('factors/'+name+'.json',out)
if __name__=='__main__':
    for n in sys.argv[1:]:run(n)

