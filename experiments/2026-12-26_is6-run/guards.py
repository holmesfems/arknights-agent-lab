"""Screen-confirmed E1 recruits. A single stationary target for a budget comparison."""
from stages import HERE,write,table
from routes import Map,HZ
from field import damage
from climate import offsets

ZIMA='怒潮ズィマー'
def compare():
    m=Map('ro5_b_4',serial_fragments=True)
    arrival=min(((t+len(m.tracks[k,r]))/HZ,k) for t,k,r in m.waves[0][0])
    choices=[
        (ZIMA,711,20,1110,1.8,2.5,'physical',0,29+16+53),
        ('マウンテン',712,10,544,.78,1.5,'physical',0,8),
        ('スルト',713,19,672,1.25,1.8,'arts',12,13)]
    results=[]
    for name,img,dp,base,gcd,buff,kind,pierce,charge in choices:
        deploy=max(0,(dp-m.opt['initialCost'])*m.opt['costIncreaseTime'])
        res=dict(name=name,frame_label=img,deploy=deploy,ready=deploy+charge,
                 slack=round(arrival[0]-deploy,2),scenarios=[])
        for k in [arrival[1],'enemy_1125_spshld_2','enemy_2118_dylbhm']:
            foe=m.spec[k]
            for u in (1,buff):
                atk=round(base*1.08)*u
                direct=damage(atk*(1.5 if pierce and u>1 else 1),kind,foe['defense'],max(0,foe['res']-pierce))/gcd
                mask=damage(atk*1.5,'arts',foe['defense'],foe['res'])
                res['scenarios'].append(dict(enemy=k,scale=u,dps=round(direct),blocked_dps=round(direct+mask)))
        results.append(res)
        print(name,res['slack'],res['ready'],[x['blocked_dps'] for x in res['scenarios']])
    write(HERE/'guards.json',dict(assumption='ro5_b_4 alt0. Sustained contact with 1 stationary target, no attack-speed/soil bonuses, survival or polarity; Surtr S2 17s only. Mask scales with current attack.',arrival=arrival,results=results))

if __name__=='__main__':compare()
