"""Approximate cold, status stacking, and low-altitude hover. All ticks are simulation ticks."""
from math import dist
from routes import HZ, table


def offsets(key):
    return [(a["col"], -a["row"]) for a in table("range_table")[key]["grids"]]


def zone(pos, pattern):
    return {(pos[0]+dx, pos[1]+dy) for dx,dy in offsets(pattern)}


class Cold:
    def __init__(self, m):
        self.zones=[]
        for p,k in m.fixed.items():
            if k=='trap_010_frosts':
                sk=table('skill_table')['sktok_frosts']['levels'][0]
                self.zones.append(zone(p,sk['rangeId']))
                self.period=sk['spData']['spCost']*HZ
                self.duration=sk['blackboard'][0]['value']

    @staticmethod
    def chill(t,u,sec,note):
        if getattr(u,'chilled',0)>t:
            u.ice=t+round(sec*HZ)
            note('frozen',u.name,sec)
        u.chilled=t+round(sec*HZ)

    def pulse(self,t,allies,note):
        if t and self.zones and t%self.period==0:
            for cells in self.zones:
                for a in allies:
                    if a.pos in cells:
                        self.chill(t,a,self.duration,note)

    def splash(self,t,e,allies,hurt,note,factor):
        talent=e.spec.talents
        if 'boom.cold' in talent:
            for a in list(allies):
                if dist(a.pos,e.xy)<=1.55:
                    self.chill(t,a,talent['boom.cold'],note)
                    hurt(a,e.spec.atk*factor*talent['boom.atk_scale'],'arts',e)


def absorb(t,e,hp,note):
    # Sensitivity case with regular absorption. Exact seal positions not known.
    sp=e.spec
    e.hp=min(sp.hp*hp,e.hp+sp.hp*hp*sp.talents['MeetDyspl.hp_ratio'])
    if e.block:
        e.block.n-=sp.weight
        e.block=None
    e.airborne=True
    note('absorb',e.i,round(e.hp))


def ability(u,t,visible,note,activate,conf):
    """Use an available S3 for a wave or a dangerous target, never during seal or freeze."""
    if u.dot or t<getattr(u,'ice',0):
        return
    s=u.s['skill']
    if t<u.trigger or t<conf.get('wait_skill',{}).get(u.name,0)*HZ:
        return
    targets=[e for e in visible if e.hp>0 and e.pos in u.wide and
             (u.s['position']=='RANGED' or not (e.spec.air or getattr(e,'airborne',False)))]
    fixed=t in (round(x*HZ) for x in conf.get('forced',{}).get(u.name,[]))
    if fixed or len(targets)>=conf.get('burst_size',2) or any(e.hp>conf.get('burst_hp',9000) for e in targets):
        u.active=t+s['duration']*HZ
        u.trigger=u.active+s['need']*HZ
        note('skill',u.name,[e.i for e in targets])
        activate(u)
