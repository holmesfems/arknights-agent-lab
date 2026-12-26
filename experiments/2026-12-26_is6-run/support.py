"""Use only observed run buffs. Optional pessimistic branches suppress active skills."""
from math import dist
from routes import HZ
from climate import offsets
from field import footprint

RAI='レイディアン'
KAL='ケルシー・エスペランタ'
PT='フィリオプシス'


def prepare(u,t,face):
    if u.name in (RAI,KAL):
        u.trigger=t+HZ*u.s['skill']['delay']
        u.ammo=0
        u.extended=footprint(u.pos,face,offsets('y-11')) if u.name==KAL else u.area


def empowered(u,visible,t,activate,note,conf):
    if t<u.trigger or u.dot or t<getattr(u,'ice',0) or not conf.get('support_skills',True):
        return
    if t<HZ*conf.get('wait_skill',{}).get(u.name,0):
        return
    foes=[e for e in visible if e.hp>0 and e.pos in u.extended
          and (e.block or e.spec.key not in conf.get('stealth',()))]
    fixed=t in (round(x*HZ) for x in conf.get('forced',{}).get(u.name,[]))
    if not foes and not fixed:
        return
    if not fixed and len(foes)<2 and not any(e.hp>=4500 or e.block for e in foes):
        return
    note('skill',u.name,[e.i for e in foes])
    activate(u)
    skill=u.s['skill']
    if u.name==KAL:
        u.ammo=skill['ammo']
        u.trigger=10**9
        u.ready=t+1
    else:
        u.active=t+HZ*skill['duration']
        u.trigger=u.active+HZ*skill['need']


def shot(u,nearby,t,hit,allies,cap,buff,power,conf):
    foes=[e for e in nearby if e.hp>0 and e.pos in u.extended and
          (e.block or e.spec.key not in conf.get('stealth',()))]
    if not foes:
        return False
    skill=u.s['skill']
    target=min(foes,key=lambda e:len(e.path)-e.idx)
    atk=u.s['atk']*((skill['power']+buff-1) if 'ritual' in conf else skill['power']*buff)
    for v in nearby:
        if v.hp>0 and dist(v.xy,target.xy)<=conf.get('shot_radius',1.02):
            hit(v,atk*power*skill['shot'],'true',u.name)
            v.slow_to=t+5*HZ
    for a in allies:
        if not (a.s.get('npc') or a.s.get('summon')) and dist(a.pos,target.xy)<=conf.get('shot_radius',1.02):
            a.hp=min(a.s['hp']*(cap+getattr(a,'bonus_health',0)),a.hp+atk*skill['heal']*conf.get('heal',1))
    u.ammo-=1
    if not u.ammo:
        u.trigger=t+HZ*skill['need']
    return True


def mask(u,e,t,hurt,power,buff,additive=False):
    if t>=getattr(e,'mask_tick',10**9):
        e.mask_tick=t+HZ
        amp=u.s['skill']['power'] if hasattr(u,'wide') and t<u.active else 1.
        mult=buff+u.buff-1 if hasattr(u,'mode') else buff*u.buff
        if additive:
            mult,amp=mult+amp-1,1
        hurt(e,u.s['atk']*1.5*power*mult*amp,'arts',u.name,False)
