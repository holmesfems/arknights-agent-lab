"""Scenario-specific approximation from enemy data. No deployment positions."""
from math import dist
from types import SimpleNamespace as Record
from routes import HZ


def accelerate(path,factor):
    # Preserve scripted waiting/warp delays while changing speed on the road.
    distance=0
    shortened=[]
    for x in path:
        if x[3]:
            if distance < 1:
                shortened.append(x)
            distance=(distance+1)%factor
        else:
            shortened.append(x)
            distance=0
    return shortened or path[-1:]


def assist(t, helpers, enemies, allies, hit, conf):
    """Patrolling miners. Alternate scenario without their support bounds optimism."""
    if not conf.get('escort_help',True):
        return
    for e in enemies:
        e.engaged=0
    for h in helpers:
        if h.hp<=0 or h.idx>=len(h.path):
            continue
        tile=h.path[h.idx]
        h.xy=tile[4:]
        if t%HZ==0:
            for a in allies:
                if a.s['kind']=='heal' and tile[:2] in a.area:
                    h.hp=min(h.spec.hp,h.hp+.5*a.s['atk']/a.s['interval'])
        choices=[]
        for e in enemies:
            if e.hp<=0 or e.hidden or e.block:
                continue
            mp=e.spec.talents
            if e.engaged<mp.get('BlockMcreep.block_mcreep_cnt',0) and dist(e.xy,h.xy)<=mp['BlockMcreep.range_radius']:
                choices.append(e)
        if not choices:
            h.idx+=1
            continue
        e=min(choices,key=lambda e:dist(e.xy,h.xy))
        e.engaged+=1
        if h.ready<=t:
            h.ready=t+round(h.spec.interval*HZ)
            e.hits_by_npc+=1
            hit(e,h.spec.atk,'physical',None)
        if e.ready<=t:
            e.ready=t+round(e.spec.interval*HZ)
            h.hp-=max(e.spec.atk*.05,e.spec.atk-h.spec.defense)


def face(e,source):
    """Positive if the shooter is ahead of the enemy. Unknown orientation defaults to right."""
    for i in range(e.idx+1,min(e.idx+6,len(e.path))):
        dx=e.path[i][4]-e.xy[0]
        dy=e.path[i][5]-e.xy[1]
        if dx or dy:
            return dx*(source.pos[0]-e.xy[0])+dy*(source.pos[1]-e.xy[1])
    return source.pos[0]-e.xy[0]


def resist(e,u,conf):
    if u is None:
        return 1.
    talent=e.spec.talents
    if 'Shield.value' in talent and e.hits_by_npc<conf.get('npc_break',3):
        return 1.-talent.get('Shield.damage_resistance',0.)
    if 'Weakness.damage_resistance' in talent and conf.get('directional',True):
        if (face(e,u)<conf.get('back_threshold',0))==('QuillSpray.hp_ratio' in talent):
            return 1.-talent['Weakness.damage_resistance']
    return 1.


def response(e,old_hp,u,allies,hurt,conf):
    if u is None:
        return
    talent=e.spec.talents
    if 'Shield.value' in talent and e.hits_by_npc<conf.get('npc_break',3):
        if u.hp>0:
            hurt(u,talent['Shield.value']*conf.get('reflect',1.),'arts',e)
    if 'QuillSpray.hp_ratio' in talent:
        step=max(1,e.spec.hp*talent['QuillSpray.hp_ratio'])
        times=int(old_hp/step)-int(max(0,e.hp)/step)
        if times>0:
            for a in list(allies):
                if dist(a.pos,e.xy)<=talent['QuillSpray.range_radius'] and face(e,a)<conf.get('back_threshold',0):
                    hurt(a,times*e.spec.atk*talent['QuillSpray.atk_scale']*conf.get('quills',1),'physical',e)
