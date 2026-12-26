"""Two lives, alternating attributes, timed barrier and destructible crossing summons.

All identifiers and trajectories are read from the chosen map. The branch row RNG,
blast shape, second wave gate and exact rebirth timing are hypotheses, not guides.
"""
from math import dist
from random import Random
from types import SimpleNamespace as Record
from routes import HZ, stats, table, values


def clock(sec):
    return round(HZ * sec)


class Ritual:
    def __init__(self, m, enemies, conf, analyze):
        self.options = conf['ritual']
        self.keys = [k for k, sp in enemies.items() if 'Reborn.duration' in sp.talents]
        if len(self.keys) != 1:
            raise ValueError('missing or ambiguous two-form enemy')
        self.key = self.keys[0]
        self.spec = enemies[self.key]
        self.t = self.spec.talents
        self.skills = {s['prefabKey']: s for s in table('enemy_database')[self.key][0]['enemyData']['skills']}
        self.change = self.skills['ChangeYinYang']
        self.barrier = values(self.change['blackboard'])
        self.call = self.skills['SummonEnemy']
        self.batch = values(self.call['blackboard'])
        self.sides = {}
        self.mark = {}
        for y, row in enumerate(m.z['mapData']['map']):
            for x, index in enumerate(row):
                tile = m.z['mapData']['tiles'][index]
                if 'yinyang' in tile['tileKey']:
                    self.mark[x,y] = values(tile['blackboard']).get('dynamic',0)
        refs = {a['id']:a for a in m.z['enemyDbRefs']}
        for branch in m.z['branches'].values():
            for a in branch['phases'][0]['actions']:
                k = a['key']
                if k not in enemies:
                    sp = enemies[k] = analyze(stats(refs[k]),conf)
                    sp.hit_count = sp.unblock = True
                    sp.hp = self.options.get('beam_hits',sp.hp)
                track = m.track(m.z['extraRoutes'][a['routeIndex']],vars(enemies[k]))
                self.sides.setdefault(k, {})[track[0][1]] = track
        self.rows = sorted(set.intersection(*[set(rows) for rows in self.sides.values()]))
        if not self.rows or len(self.sides)!=2:
            raise ValueError('crossing routes must form pairs')
        for sp in enemies.values():
            sp.color = sp.talents.get('YinYang.dynamic',sp.talents.get('yinyang.dynamic'))
            sp.must_match = any('同属性のユニットにのみ' in v for v in sp.abilities)
            sp.taunt = int(any('狙われやすい' in v for v in sp.abilities))
            sp.coins = 'Attack.attack@atk_scale' in sp.talents
            sp.burn = 'aoe.ep_damage_ratio' in sp.talents
            sp.adhesive = any('3枚所持' in v for v in sp.abilities)
            if sp.key == self.key or sp.burn:
                sp.dtype = 'arts'

    def scale(self, e, p, incoming=False):
        color = getattr(e,'color',e.spec.color)
        mark = self.mark.get(p)
        if color is None or mark is None:
            return 1.
        diff = mark != color
        if not incoming:
            return 1.4 if diff else .6
        if e.spec.key == self.key:
            typ = 'diff' if diff else 'same'
            rank = 'high_' if e.phase==2 and self.options.get('high',True) else ''
            return self.t[f'YinYang.enemy_dylbhm_buff_yinyang[{typ}].{rank}atk_scale']
        return 1.4 * e.spec.talents.get('atkup.atk_scale',1) if diff else .6

    def can_block(self, a, e):
        if e.spec.key==self.key and self.options.get('unblock'):
            return False
        return not e.spec.must_match or self.mark.get(a.pos)==e.spec.color

    def session(self):
        return Cycle(self)


class Cycle:
    def __init__(self,r):
        self.r = r
        self.opts = r.options
        self.rng = Random(self.opts.get('rows_seed', 0))
        self.boss = None
        self.transitions = []
        self.blasts = self.collisions = self.summons = 0
        self.damage = [{},{}]
        self.wasted = [0,0]
        self.ready_wave = False
        self.contact = self.opts.get('contact_radius',0)
        self.groups = 0

    def arm(self,t):
        e = self.boss
        e.change_at = t + clock(self.r.change['initCooldown'])
        e.summon_at = t + clock(self.r.call['initCooldown'])
        if self.contact:
            e.summon_at += clock(self.opts.get('first_offset',.6))
        e.end = e.pulse = -1

    def start(self,e,t,note):
        if e.spec.key!=self.r.key:
            return
        self.boss = e
        e.phase = 1
        e.color = self.r.spec.color
        e.invulnerable = e.revive = 0
        e.barrier = e.expires = 0
        self.arm(t)
        self.transitions.append(t/HZ)
        note('form',1,e.i,round(e.hp),int(e.color))

    def apply(self,e,t,damage,source):
        if t<e.invulnerable:
            return
        if t<e.expires:
            prevented = min(damage,e.barrier)
            self.wasted[1] += prevented
            damage -= prevented
            e.barrier -= prevented
        dmg = self.damage[e.phase-1]
        dmg[source] = dmg.get(source,0)+min(e.hp,damage)
        e.hp -= damage

    def lethal(self,e,t,note,hp):
        self.transitions.append(t/HZ)
        if e.phase == 2:
            note('final',e.i,e.pos)
            return False
        e.phase = 2
        e.hp = hp * e.spec.hp
        e.revive = t+clock(self.r.t['Reborn.duration'])
        e.stopped = e.revive
        origin = e.revive if self.opts.get('post_invulnerable') else t
        e.invulnerable = origin+clock(self.r.t['Reborn.invincible_duration'])
        e.ready = e.revive+2
        e.fragile = e.slow_to = e.weak = 0
        if self.opts.get('release') and e.block:
            e.block.n -= e.spec.weight
            e.block = None
        self.arm(e.revive)
        self.ready_wave = self.opts.get('wave_on_break',False)
        note('rebirth',e.i,e.pos,e.revive/HZ,e.invulnerable/HZ)
        return True

    def update(self,t,living,serial,es,note):
        e = self.boss
        if not e or e.hp<=0 or t<e.revive:
            return serial
        if self.opts.get('skip_warp') and e.path[e.idx][2]:
            # No new casts from off-board. Let an already active volley finish.
            e.summon_at=max(e.summon_at,t+1)
            e.change_at=max(e.change_at,t+1)
        if t and t==e.revive:
            note('form',2,e.i,round(e.hp),int(e.color))
            if self.opts.get('swap'):
                self.r.mark={p:1-v for p,v in self.r.mark.items()}
                note('flip','revive')
        if t==e.expires and e.expires:
            note('expire',round(e.barrier),round(e.hp))
            e.barrier = 0
        if t>=e.change_at and (not self.contact or t>=e.end):
            e.color = 1-e.color
            if e.phase==2 and self.opts.get('swap')=='change':
                self.r.mark={p:1-v for p,v in self.r.mark.items()}
                note('flip','change')
            e.change_at = t+clock(self.r.change['cooldown']+self.opts.get('chant',0))
            if self.contact:
                e.stopped=max(e.stopped,t+clock(self.opts.get('chant',0)))
            if e.phase==2:
                e.barrier = e.spec.hp*self.r.barrier['hp_ratio']*self.opts.get('barrier',1.)
                e.expires = t+clock(self.r.barrier['shield_duration'])
            note('change',int(e.color),round(e.barrier),round(e.hp),e.pos)
        if t>=e.summon_at and self.opts.get('summon',True):
            e.summon_at = t+clock(self.r.call['cooldown']+self.opts.get('extra_cycle',0))
            known=self.opts.get('pulse_times',[])
            if self.contact and len(known)>self.groups+1:
                e.summon_at=clock(known[self.groups+1]-self.r.batch['interval'])
            e.pulse = t
            e.end = t+clock(self.r.batch['duration'])
            if self.contact:
                self.groups+=1
                # First two live volleys at ~71.6/115.6, three lanes per side,
                # then +6, +12. While the skill is running the boss hardly moves.
                e.pulse+=clock(self.r.batch['interval'])
                e.end+=1
                e.stopped=max(e.stopped,e.end)
                self.group_center=max(min(self.r.rows)+2,min(max(self.r.rows)-2,e.pos[1]))
                observed=self.opts.get('centers',[])
                if len(observed)>=self.groups:
                    self.group_center=observed[self.groups-1]
                if self.opts.get('lock_group') is not None and self.groups>len(observed):
                    self.group_center=self.opts['lock_group']
                note('ritual',self.groups,e.pos,self.group_center,e.pulse/HZ)
        if e.pulse!=t or e.end<=t:
            return serial
        e.pulse += clock(self.r.batch['interval'])
        n = int(self.r.batch['high_row_cnt' if e.phase==2 else 'row_cnt'])
        common = self.rng.sample(self.r.rows,n)
        if self.opts.get('rows') is not None:
            common = self.opts['rows'][:n]
        if self.contact:
            common=[y for y in self.r.rows if abs(y-self.group_center)<=n]
        for j,(k,paths) in enumerate(self.r.sides.items()):
            rows = self.rng.sample(self.r.rows,len(common)) if j and self.opts.get('independent') else common
            sp = es[k]
            for row in rows:
                path = paths[row]
                x,y = path[0][:2]
                living.append(Record(spec=sp,path=path,idx=0,block=None,i=serial,hp=sp.hp,ate=False,
                              global_at=10**9,stopped=0,fast=0,next_speed=0,weak=0,ready=t+2,
                              pos=(x,y),xy=(x,y),hidden=False,beam=True))
                note('crossing',serial,int(sp.color),row)
                self.summons += 1
                serial += 1
        return serial

    def explosion(self,e,t,allies,hurt,note,factor,double=False):
        self.blasts += 1
        radius = self.opts.get('blast_radius',1.05)
        mult = e.spec.talents['Boom.atk_scale_2' if double else 'Boom.atk_scale']
        targets = [a for a in allies if dist(a.pos,e.xy)<=radius]
        note('blast',e.i,e.pos,double,[a.name for a in targets])
        for a in targets:
            if double:
                a.ice = t+clock(self.opts.get('stun',3))
            hurt(a,factor*mult*e.spec.atk*self.r.scale(e,a.pos,True),'arts',e)

    def collisions_now(self,t,visible,allies,hurt,note,factor):
        by_row = {}
        for e in visible:
            if e.hp>0 and getattr(e,'beam',False):
                if self.contact:
                    touches=next((u for u in allies if dist(u.pos,e.xy)<=self.contact and
                                  (self.opts.get('touch_high',True) or u.s['position']=='MELEE')),None)
                    if touches:
                        note('contact',e.i,touches.name,e.xy)
                        e.hp=0
                        self.explosion(e,t,allies,hurt,note,factor)
                        continue
                group = by_row.setdefault(e.pos[1],[])
                for other in group:
                    if other.hp>0 and other.spec.color!=e.spec.color and (
                            abs(other.xy[0]-e.xy[0])<=e.spec.talents['BoomAura.range_radius']):
                        e.hp = other.hp = 0
                        self.collisions += 1
                        self.explosion(e,t,allies,hurt,note,factor,True)
                        break
                group.append(e)

    def report(self):
        e = self.boss
        return dict(times=self.transitions,phase=e.phase if e else 0,
                    remaining=round(max(0,getattr(e,'escaped_hp',e.hp))) if e else None,
                    phases=[{n:round(v) for n,v in r.items()} for r in self.damage],
                    shield_damage=round(sum(self.wasted)),summons=self.summons,
                    blasts=self.blasts,collisions=self.collisions)
