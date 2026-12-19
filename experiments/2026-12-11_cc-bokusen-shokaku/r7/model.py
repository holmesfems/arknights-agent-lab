"""CC870 R7. Offline replay and frame searches using the 1-7 scheduler hypothesis."""
import argparse
import json
import sys
from pathlib import Path
from functools import lru_cache

ENEMY_BODY_RADIUS=0.1  # PRTS 单位碰撞面积, normal enemies on this stage
SHADOW_RADIUS=1.4
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'r6'))
import engine as r6
from battle import MANTRA, INES, ASH
from math import hypot, sqrt
from itertools import groupby
from random import Random
from block_rules import BlockRules
from ash_line import SilverAsh
from contract_stats import stats as contract_stats
from search import sweep as r6_sweep
from seven_stage import GROUPS

def extract(level):
    wave,=level['waves']
    start=wave['preDelay']
    groups=[]
    for frag in wave['fragments']:
        start+=frag['preDelay']
        end=start
        rows=[]
        for a in frag['actions']:
            if a['hiddenGroup'] and a['hiddenGroup'] not in GROUPS:
                continue
            if a['actionType']!='SPAWN' or a['blockFragment'] or a['randomSpawnGroupKey']:
                raise ValueError('Unsupported wave action')
            first=start+a['preDelay']
            times=[first+i*a['interval'] for i in range(a['count'])]
            end=max([end,*times])
            rows.append(dict(route=a['routeIndex'],times=times,preview=a['autoPreviewRoute']))
        groups.append(rows)
        start=end
    return dict(source=r6.DATA['source_sha256'],groups=groups)

def compile_schedule(rows,groups):
    previews=[]
    fragments={}
    for g,actions in enumerate(groups):
        for a in actions:
            if a['preview']:
                previews.append(a['times'][0]-3)
            for t in a['times']:
                key=(t,a['route'])
                if key in fragments:
                    raise ValueError('Ambiguous spawn metadata')
                fragments[key]=g
    result=[]
    count=0
    for s in rows:
        t=s['t']
        g=fragments.pop((t,s['route']))
        preview=sum(2 if p<t else 1 if p==t else 0 for p in previews)
        delay=count+g+preview
        result.append(dict(s,t=round(t+delay/30,7),delay_F=delay))
        # Contract-added fish inherit the offset without advancing the clock.
        count+=int(s['origin']!='fish')
    if fragments:
        raise ValueError('Unexpected stage actions')
    return result

@lru_cache(maxsize=1)
def schedule():
    meta=r6.read(OUT/'stage.json')
    if meta['source']!=r6.DATA['source_sha256']:
        raise ValueError('Stage version mismatch')
    return tuple(compile_schedule(r6.DATA['spawns'],meta['groups']))

def talent_target(q,taken,occupied):
    """PRTS S2. Enemy presence, terrain, then stable U/R/D/L order."""
    x,y=q
    options=[(x,y-1),(x+1,y),(x,y+1),(x-1,y)]
    def rank(p):
        tile=r6.TILES[p]
        forbidden=p in r6.BANNED or tile['buildableType']=='NONE'
        terrain=0 if forbidden else 1 if tile['heightType']=='LOWLAND' else 2
        return p not in occupied,terrain
    return min((p for p in options if p in r6.TILES and 0<=p[0]<=9 and p[1]>=0
                and p not in taken),key=rank,default=None)

TALENT_DECISION_F=7  # First visible airborne stone, see shadow.json.

def recall_order(start,end,enemies,radius,rng):
    """Distances along the path. All enemies in the initial disk tie at zero."""
    dx,dy=end[0]-start[0],end[1]-start[1]
    length=hypot(dx,dy)
    hits=[]
    for e in enemies:
        x,y=e['pos'][0]-start[0],e['pos'][1]-start[1]
        if hypot(x,y)<=radius+1e-9:
            contact=0.
        elif length:
            along=(x*dx+y*dy)/length
            across=abs(x*dy-y*dx)/length
            if along<0 or across>radius+1e-9:
                continue
            contact=along-sqrt(max(0,radius**2-across**2))
            if contact>length+1e-9:
                continue
        else:
            continue
        hits.append((round(contact,9),e))
    key=lambda pair:pair[0]
    ordered=[]
    for _,group in groupby(sorted(hits,key=key),key):
        tied=list(group)
        if len(tied)>1:
            rng.shuffle(tied)
        ordered.extend(tied)
        if len(ordered)>=6:
            break
    return ordered[:6]

def before_accuracy(plan):
    """Explicit baseline prior to the Dec 14 combat-accuracy fixes."""
    return dict(plan,model=dict(dict(
        enemy_stack='add',enemy_contact='regular',air_margin=0,
        solo_jump=False,keep_mantra=False,nerve_first_tick_f=30,
        windup_reaim=False,jump_on_gain=False,release_on_exit=False,fly_gate=0),
                                **plan.get('model',{})))

def before_joint(plan):
    """Explicit baseline for archived pre-flight experiments."""
    return dict(plan,model=dict(dict(
        soldier_wait_f=0,ash_line=False,defense_order='percent_first',enemy_stack='add',
        ines_wait_f=0,ash_defer=False,recall_flight=False,enemy_contact='base',air_margin=0,
        air_windup_f=None,solo_jump=False,keep_mantra=False,nerve_first_tick_f=30,
        windup_reaim=False,jump_on_gain=False,release_on_exit=False,fly_gate=0),
                                **plan.get('model',{})))

def fish_deadline(t):
    """Match the seven-decimal scheduler grid only within one clock quantum."""
    frame=round(30*t)/30
    return round(frame,7) if abs(t-frame)<1e-7 else t

class Model(SilverAsh,BlockRules,r6.Model):
    align_fish_clock=False  # Opt in until same-frame contention is verified.
    default_cancel_f={'浪裏玄跳':15,'抜山':15}  # g3/PAUSE.md, provisional movement lock
    measured_coins=True  # WANG_WINDUP.md and WANG_INTERRUPT.md
    coin_recovery_f=45  # Independent of cadence and windup. None replays old sweeps.
    def __init__(self,plan,diagnostic=False,*,ordered_stones=True,delay=None,enemy_windup_f=None,enemy_cancel_f=None,heal_on_burst=True,release_on_death=True,legacy_jumps=False,legacy_coins=False,measured_coins=None,**opts):
        if delay is None:
            delay=TALENT_DECISION_F if ordered_stones else 0
        cfg=dict(plan.get('model',{}))
        self.stamp_drones=cfg.pop('stamp_drones',True)
        if type(self.stamp_drones) is not bool:
            raise ValueError('stamp_drones must be boolean')
        trago_s3_impact_f=cfg.pop('trago_s3_impact_f',None)
        if trago_s3_impact_f is not None and (type(trago_s3_impact_f) is not int or trago_s3_impact_f<0):
            raise ValueError('trago_s3_impact_f must be nonnegative integer frames')
        self.ines_s2_dp=cfg.pop('ines_s2_dp','start')
        self.ines_s2_windup_f=cfg.pop('ines_s2_windup_f',None)
        if self.ines_s2_windup_f is not None and (type(self.ines_s2_windup_f) is not int or self.ines_s2_windup_f<0):
            raise ValueError('ines_s2_windup_f must be nonnegative integer frames')
        if self.ines_s2_dp not in ('start','launch','impact'):
            raise ValueError('invalid Ines S2 payment time')
        self.align_fish_clock=cfg.pop('align_fish_clock',self.align_fish_clock)
        if type(self.align_fish_clock) is not bool:
            raise ValueError('align_fish_clock must be boolean')
        # G3A37: 109.58 deployment, 7.1 s still on the card at 120.56.
        # The card is shared by all S1 drones, even on different tiles.
        self.drone_cd_f=cfg.pop('drone_cd_f',540)
        if type(self.drone_cd_f) is not int or self.drone_cd_f<0:
            raise ValueError('drone_cd_f must be nonnegative integer frames')
        self.drone_ready=0.0
        keep_mountain_glyph=cfg.pop('keep_mountain_glyph',True)
        if type(keep_mountain_glyph) is not bool:
            raise ValueError('keep_mountain_glyph must be boolean')
        self.recall_flight=cfg.pop('recall_flight',cfg.get('recall_chain',True))
        self.soldier_wait_f=cfg.pop('soldier_wait_f',42)
        if type(self.soldier_wait_f) is not int or self.soldier_wait_f<0:
            raise ValueError('soldier_wait_f must be nonnegative integer frames')
        self.ines_wait_f=cfg.pop('ines_wait_f',38)
        self.ash_defer=cfg.pop('ash_defer',True)
        if type(self.ines_wait_f) is not int or self.ines_wait_f<0 or type(self.ash_defer) is not bool:
            raise ValueError('invalid ines_wait_f or ash_defer')
        self.ash_pending=None
        self.ash_line=cfg.pop('ash_line',True)
        self.ash_track=cfg.pop('ash_track',False)
        self.ash_windup_f=cfg.pop('ash_windup_f',12)
        self.ash_body=cfg.pop('ash_body',ENEMY_BODY_RADIUS)
        self.enemy_stack=cfg.pop('enemy_stack','hp_multiply')
        if self.enemy_stack not in ('add','hp_multiply','grouped','multiply'):
            raise ValueError('invalid enemy_stack')
        self.defense_order=cfg.pop('defense_order','flat_first')
        if (type(self.ash_line) is not bool or type(self.ash_track) is not bool or type(self.ash_windup_f) is not int or
                self.ash_windup_f<0 or type(self.ash_body) not in (float,int) or
                not 0<=self.ash_body<=1 or self.defense_order not in ('percent_first','flat_first','global_first')):
            raise ValueError('invalid ash or defense configuration')
        self.solo_jump=cfg.pop('solo_jump',True)
        self.keep_mantra=cfg.pop('keep_mantra',True)
        self.nerve_first_tick_f=cfg.pop('nerve_first_tick_f',2)
        self.windup_reaim=cfg.pop('windup_reaim',True)
        self.jump_on_gain=cfg.pop('jump_on_gain',True)
        self.release_on_exit=cfg.pop('release_on_exit',True)
        if (any(type(v) is not bool for v in (self.solo_jump,self.keep_mantra,self.windup_reaim,
                                              self.jump_on_gain,self.release_on_exit))
                or type(self.nerve_first_tick_f) is not int or not 1<=self.nerve_first_tick_f<=30):
            raise ValueError('invalid combat accuracy configuration')
        self.ash_shots,self.ash_aims,self.ash_casts=[],[],0
        self.flying_shadows=[]
        self.shadow_local=cfg.pop('shadow_local',False)
        self.enemy_contact=cfg.pop('enemy_contact','air' if opts.get('variant','field')=='field' else 'base')
        if type(self.shadow_local) is not bool or self.enemy_contact not in ('base','air','regular','coins','both'):
            raise ValueError('invalid shadow_local or enemy_contact')
        if type(self.recall_flight) is not bool:
            raise ValueError('recall_flight must be boolean')
        self.recall_chain=cfg.pop('recall_chain',True)
        if self.recall_flight and not self.recall_chain:
            raise ValueError('recall_flight requires recall_chain')
        if type(self.recall_chain) is not bool:
            raise ValueError('recall_chain must be boolean')
        self.recall_rng=Random('recall:'+str(plan.get('seed',0)))
        self.air_margin=cfg.pop('air_margin',0.25 if self.enemy_contact=='air' else 0)
        self.air_windup_f=cfg.pop('air_windup_f',39)  # provisional, AIR_OPENING.md
        if self.air_windup_f is not None and (type(self.air_windup_f) is not int or self.air_windup_f<0):
            raise ValueError('air_windup_f must be nonnegative integer frames')
        super().__init__(dict(plan,model=cfg) if cfg!=plan.get('model',{}) else plan,diagnostic,delay=delay,**opts)
        self.plan=plan
        # Opt-in S3 impact timing. Preserve the inactive profile and other battles.
        if trago_s3_impact_f is not None and self.load.get('トラゴーディア')==3:
            if self.cfg['shot_travel']:
                raise ValueError('fixed Tragoedia S3 timing conflicts with shot_travel')
            normal,active=self.spec['トラゴーディア']
            self.spec={**self.spec,'トラゴーディア':(normal,dict(active,delay=trago_s3_impact_f/30))}
        self.stage.keep_mountain_glyph=keep_mountain_glyph
        if self.enemy_contact not in ('base','air'):
            self.regular=self.enemy_contact in ('regular','both')
            self.coins=self.enemy_contact in ('coins','both')
        self.spawn_schedule=schedule()
        self.heal_on_burst=heal_on_burst
        self.release_on_death=release_on_death and not legacy_jumps
        if legacy_jumps:
            self.solo_jump=self.jump_on_gain=self.release_on_exit=False
        # Nearest other enemy within the jump radius, including outside S3.
        overrides=plan.get('model',{})
        # Initial Ines S3 beacon occupies a slot for 30 logical frames (Run50 HUD).
        self.cfg['shadow_seconds']=overrides.get('shadow_seconds',1.0)
        self.cfg['jump_priority']=overrides.get('jump_priority',int(legacy_jumps))
        self.cfg['jump_in_area']=overrides.get('jump_in_area',legacy_jumps)
        # Explicit plan timings take precedence. Keep older studies reproducible.
        self.legacy_coins=legacy_coins
        if measured_coins is not None:
            self.measured_coins=measured_coins
        if not legacy_coins:
            self.cfg['coin_windup']=overrides.get('coin_windup',18/30 if self.measured_coins else .5)
            if self.measured_coins:
                self.cfg['coin_interval']=overrides.get('coin_interval',51/30)
        self.coin_cancel_f=None if 'cancel_pause' in overrides else 19
        defaults={} if 'cancel_pause' in overrides else self.default_cancel_f
        self.enemy_cancel_f=dict(defaults if enemy_cancel_f is None else enemy_cancel_f)
        if any(type(f) is not int or f<0 for f in self.enemy_cancel_f.values()):
            raise ValueError('enemy cancel pause must be nonnegative integer frames')
        # Optional airborne ranged contact study. Do not double-count R6 regular.
        if type(self.air_margin) not in (int,float) or not 0<=self.air_margin<=.25:
            raise ValueError('air_margin must be between 0 and .25')
        self.enemy_windup_f=dict(enemy_windup_f or {})
        if any(type(f) is not int or f<0 for f in self.enemy_windup_f.values()):
            raise ValueError('enemy windup must be nonnegative integer frames')
        # JP squad observation: unenhanced talent, displayed deployment cost 15.
        # Never mutate the shared cached operator templates.
        if r6.TRAG in self.spec and r6.TRAG not in self.extra:
            potential=plan.get('model',{}).get('trago_potential',2)
            self.cfg['trago_potential']=potential
            self.spec[r6.TRAG]=tuple(dict(s,potential=potential) for s in self.spec[r6.TRAG])
        self.cfg['stone_nearest']=not ordered_stones
        self.cfg.update(gate_delay=0,spawn_interval=0,fly_interval=0)
        self.cfg['fly_gate']=overrides.get('fly_gate',6/30)

    def recall(self,u):
        """Order by first contact, optionally stepping the disk at 30 Hz."""
        self._recall_shadow(u)
        # S3 normal attacks only. Shadow flight still starts on the first frame.
        u['next']=max(u['next'],self.t+self.ines_wait_f/30)

    def _recall_shadow(self,u):
        if not self.recall_chain:
            return super().recall(u)
        start,end=self.beacon,u['pos']
        self.shadow=set()
        self.beacon=None
        self.cast(u)
        if self.recall_flight:
            dx,dy=end[0]-start[0],end[1]-start[1]
            length=hypot(dx,dy)
            self.flying_shadows.append(dict(u=u,start=start,delta=(dx,dy),length=length,
                origin=self.t,step=0,seen=set(),prev=start))
            return
        self._shadow_segment(u,start,end,set(),0)

    def advance(self,dt):
        # Sub-frame contacts use the last completed enemy movement, without
        # invoking unrelated attacks, scans, or movement between world ticks.
        if self.shadow_local and self.flying_shadows:
            now=self.t
            try:
                while self.flying_shadows:
                    due=min(round(s['origin']+(s['step']+1)/30,7) for s in self.flying_shadows)
                    if due>=now-1e-8:
                        break
                    self.t=due
                    self._shadow_tick()
            finally:
                self.t=now
        if self.ash_defer:
            self._ash_payout()
        res=super().advance(dt)
        if self.release_on_exit:
            self._release_exited_jumps()
        return res

    def _release_exited_jumps(self):
        m=self.units.get(MANTRA)
        active=bool(m and m['active'] and m['p'].get('chain'))
        for e in list(self.enemies.values()):
            if not e.get('jumps'):
                continue
            if not active or e['hidden'] or not self.affected(e,m):
                if active and not e['hidden']:
                    rem=e['jumps']
                    for _ in range(rem):
                        e.pop('jump_at',None)
                        before=e['jumps']
                        self.jump(e,m)
                        if e['jumps']==before:
                            break
                e['jumps']=0

    def cast(self,u):
        saved_next=u['next']
        super().cast(u)
        if self.keep_mantra and u['name']==MANTRA:
            u['next']=saved_next

    def paralyze(self,e,count):
        if not self.jump_on_gain:
            return super().paralyze(e,count)
        if e['hidden']:
            return
        m=self.units.get(MANTRA)
        chain=m and m['p'].get('chain') and self.affected(e,m)
        limit=2 if chain else 3
        excess=max(0,e['para']+count-limit)
        e['para']=min(limit,e['para']+count)
        self.record('paralyze',id=e['id'],count=count,left=e['para'],excess=excess)
        if chain and excess:
            e['jumps']=e.get('jumps',0)+excess
            e.pop('jump_at',None)
            self.jump(e,m)
            if self.cfg['no_jump_queue']:
                e.pop('jumps',None)

    def jump(self,e,m):
        if not self.solo_jump:
            return super().jump(e,m)
        if self.t<e.get('jump_at',0) or not e.get('jumps'):
            return
        others=[x for x in self.visible() if x is not e
                and r6.dist(x['pos'],e['pos'])<=self.cfg['jump_range']+1e-9
                and (not self.cfg['jump_in_area'] or self.affected(x,m))]
        if others:
            other=min(others,key=lambda x:x['remaining'] if self.cfg['jump_priority'] else r6.dist(e['pos'],x['pos']))
            targets=(e,other)
        else:
            targets=(e,)
        e['jumps']-=1
        e['jump_at']=self.t+m['p']['chain_interval']
        for index,target in enumerate(targets,1):
            if self.cfg['jump_flight']:
                self.pending.append((self.t+index*self.cfg['jump_flight'],m,dict(type='element'),
                                     m['atk']*m['p']['chain'],[target]))
            else:
                self.hit(MANTRA,target,m['atk']*m['p']['chain'],'element')

    def land(self):
        if self.windup_reaim and self.windups:
            kept=[]
            for launch,shot in self.windups:
                _,unit,profile_at_start,_,targets=shot
                if (self.units.get(unit['name']) is unit and unit['stun']<=self.t
                        and not (unit['p'] is not profile_at_start and unit['active']
                                 and self.cfg['reset_on_skill'])):
                    live=[e for e in targets if e['id'] in self.enemies and not e['hidden']]
                    if not live:
                        unit['next']=min(unit['next'],self.t)
                        self.record('windup_cancel',name=unit['name'])
                        continue
                kept.append((launch,shot))
            self.windups=kept
        return super().land()

    def _ash_payout(self):
        # Reserve accrued periodic DP before the parent processes paid amounts.
        # Pay on the next update >= 1F later, even if the operator has left.
        if self.ash_pending and self.t+1e-8>=self.ash_pending[0]:
            self.dp=min(99,self.dp+self.ash_pending[1])
            self.ash_pending=None
        u=self.units.get(ASH)
        if not u or not u['active'] or not u['p'].get('dp_total'):
            return
        total=u['p']['dp_total']
        paid=min(total,int((self.t-u['start']+1e-7)*total/u['p']['duration']))
        if paid>u['paid']:
            self.ash_pending=(self.t+1/30,paid-u['paid'])
            u['paid']=paid

    def _stamp_drones(self):
        # A101: the drone on (6,0) vanishes under the 180 s stamp.
        # Drones aren't included in stage.tick's ordinary allies collection.
        stage = self.stage
        amount = stage.cfg["ally_damage"]
        for pos in tuple(self.drones):
            if pos not in stage.glyphs or pos in stage.walls:
                continue
            u = self.drone_targets.get(pos)
            hp = (u["hp"] if u else 1000) - amount
            if u:
                u["hp"] = hp
            name = "ドローン@%d,%d" % pos
            self.record("stamp_drone", name=name, pos=pos, amount=amount)
            if hp <= 0:
                del self.drones[pos]
                self.drone_targets.pop(pos, None)
                self.record("death", name=name, pos=pos)

    def engagement(self):
        if getattr(self, 'cost_watch', None) is not None:
            self.cost_watch.sample(self)
        if self.ash_aims or self.ash_shots:
            self._advance_lines()
        if self.flying_shadows:
            self._shadow_tick()
        if self.stamp_drones and self.drones and self.t + 1e-8 >= self.stage.next_stamp:
            self._stamp_drones()
        result=super().engagement()
        if self.align_fish_clock:
            # Apply before run() puts the next hop on its event queue.
            for fish in self.stage.swimmers.values():
                fish['_hop']=fish_deadline(fish['_hop'])
        return result

    def _shadow_tick(self):
        for shot in self.flying_shadows[:]:
            step=shot['step']
            if self.t+1e-7 < shot['origin']+(step+1)/30:
                continue
            length=shot['length']
            # Include the launch disk separately before the first movement.
            for i in ((0,1) if step==0 else (step+1,)):
                fraction=min(1,i*10/30/length) if length else 1
                pos=tuple(x+d*fraction for x,d in zip(shot['start'],shot['delta']))
                self._shadow_segment(shot['u'],shot['prev'],pos,shot['seen'],max(0,i-1)*10/30)
                shot['prev']=pos
                if fraction==1 or len(shot['seen'])>=6:
                    self.flying_shadows.remove(shot)
                    break
            shot['step']+=1

    def _shadow_segment(self,u,start,end,seen,offset):
        targets=(e for e in self.visible() if e['id'] not in seen)
        for contact,e in recall_order(start,end,targets,SHADOW_RADIUS+ENEMY_BODY_RADIUS,self.recall_rng):
            if len(seen)>=6:
                break
            contact+=offset
            seen.add(e['id'])
            if e['id'] not in self.enemies or e['hidden']:
                continue
            count=len(u['stolen'] & self.enemies.keys())
            power=2*u['atk']+count*u['p']['steal']
            self.record('recall_hit',target=e['id'],distance=contact,stacks=count,power=power)
            self.hit(INES,e,power,'physical')
            if e['id'] not in u['stolen'] and self.units.get(INES) is u:
                u['stolen'].add(e['id'])
                e.update(weaken=u['p']['steal'],bind=max(e['bind'],self.t+u['p']['bind']))
            self.dp+=u['p']['dp_hit']

    def hit(self,n,e,atk,kind,ignore=0):
        live=self.enemies.get(e['id']) is e
        super().hit(n,e,atk,kind,ignore)
        if not (self.release_on_death and live and e['id'] not in self.enemies
                and e.get('jumps') and not e['hidden']):
            return
        m=self.units.get(MANTRA)
        if not (m and m['active'] and m['p'].get('chain') and self.affected(e,m)):
            return
        # Drain the dying source's queue once. The usual jump resolver ignores
        # its dead first target at impact and preserves normal second-hit timing.
        remaining=e['jumps']
        for _ in range(remaining):
            e.pop('jump_at',None)
            before=e['jumps']
            self.jump(e,m)
            if e['jumps']==before:
                break
        self.record('death_jumps',id=e['id'],sent=remaining-e['jumps'],lost=e['jumps'])
        e['jumps']=0

    def nerve(self,e,value,u):
        # Only a fresh burst can heal an unchanged cage. Catching a new
        # prisoner already refreshes it in the inherited implementation.
        before=e['mark']
        if not self.heal_on_burst or not u['p'].get('cage') or e['burst']>0:
            super().nerve(e,value,u)
        else:
            pos=r6.cell(e['pos'])
            name=self.cage_name(pos)
            old=self.units.get(name)
            super().nerve(e,value,u)
            if (old is not None and e['burst']>0 and self.units.get(name) is old
                    and old['hp']<old['max_hp']):
                hp=old['hp']
                old['hp']=old['max_hp']
                self.record('cage_heal',pos=pos,id=e['id'],before=hp,hp=old['hp'])
        if self.nerve_first_tick_f!=30 and not before and e['mark']>0:
            e['mark']=self.t+self.nerve_first_tick_f/30

    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        # Movement only. Keep the unit available for targeting and absorption.
        if e['name']=='操戈':
            e['_wait']+=self.soldier_wait_f/30
        if self.defense_order!='percent_first' or self.enemy_stack!='add':
            values=contract_stats(key,self.defense_order,self.enemy_stack)
            e.update(values,max_hp=values['hp'])
        if not self.legacy_coins and e['coins']:
            e['next']=self.t

    def hostile(self,e):
        if self.air_margin and not self.regular and e['air'] and e['radius']>0:
            radius=e['radius']
            try:
                e['radius']+=self.air_margin
                return self._hostile_clock(e)
            finally:
                e['radius']=radius
        return self._hostile_clock(e)

    def _hostile_clock(self,e):
        pause=self.enemy_cancel_f.get(e['name'])
        if (pause is None and e['coins'] and self.measured_coins and not self.legacy_coins):
            pause=self.coin_cancel_f
        # Trago retaliation can apply paralysis during this very attack.
        if pause is None:
            return self._r7_attack(e)
        old=self.cfg['cancel_pause']
        try:
            self.cfg['cancel_pause']=pause/30
            return self._r7_attack(e)
        finally:
            self.cfg['cancel_pause']=old

    def _r7_attack(self,e):
        if e['coins'] and not self.legacy_coins:
            before=e['coins']
            start=len(self.log)
            result=super().hostile(e)
            # A canceled throw retries on the normal attack clock (90F at
            # base speed), anchored at aim. Losing a target is not paralysis.
            if self.measured_coins and any(x['event']=='cancel' and x['id']==e['id']
                                           for x in self.log[start:]):
                period=self.cfg['coin_interval'] or e['interval']
                e['next']+=(e['interval']-period)*100/e['last_speed']
            # Only an actual launch consumes a coin. Hold through the recovery
            # even after the last coin; never shorten a longer movement lock.
            if e['coins']<before:
                period=self.cfg['coin_interval'] or e['interval']
                recovery=(self.coin_recovery_f/30 if self.coin_recovery_f is not None
                          else max(0,period-self.cfg['coin_windup']))
                e['stop']=max(e.get('stop',0),self.t+recovery)
            return result
        # Per-species sensitivity. Preserve the separate coin attack clock.
        f=self.enemy_windup_f.get(e['name'],self.air_windup_f if e['air'] else None)
        if f is None or e['coins'] or 'swing' in e:
            return super().hostile(e)
        old=self.cfg['windup']
        try:
            self.cfg['windup']=f/30
            result=super().hostile(e)
            if 'swing' in e:
                # Match the 7-decimal event queue even when t was rounded up.
                if not self.cfg['swing_scaled'] and abs(self.t*30-round(self.t*30))<2e-6:
                    e['stop']=round((round(self.t*30)+f)/30,7)
                else:
                    e['stop']=round(e['stop'],7)
            return result
        finally:
            self.cfg['windup']=old

    @property
    def cast_deadlines(self):
        # Placement-relative ticks even when input timestamps are off the 30 Hz grid.
        return [item[0] for item in self.talents]+[
            shot['origin']+(shot['step']+1)/30 for shot in self.flying_shadows if not self.shadow_local]

    def choose_talent(self,q,check):
        return talent_target(q,self.reserved(),{r6.cell(e['pos']) for e in self.visible()})

    def watch_stones(self):
        from stone_cost import CostWatch
        if self.diagnostic or self.cfg['stone_nearest'] or self.t or self.done:
            raise ValueError('start stone observation before a normal ordered replay')
        self.cost_watch = CostWatch(r6.battle.PRICES['Stone'])
        return self

    def pay(self, price, a):
        new = super().pay(price, a)
        if getattr(self, 'cost_watch', None) is not None and a.get('value') != 'Stone':
            self.cost_watch.paid(self, a, price, new)
        return new

    def stone_terms(self, a, *, record=False):
        q=r6.battle.position(a['pos'])
        land=sorted((r6.dist(e['pos'],q),e['id'],e['pos']) for e in self.visible() if not e['air'])
        same=any(r6.cell(p)==q for _,_,p in land)
        free=q not in self.reserved()
        if record:
            self.checks.append(dict(t=self.t,q=q,ground=land[:3],same=same,stock=self.stock,dp=self.dp,
                               cd=round(max(0,self.last_stone+4-self.t),4),free=free,ok=False))
        if self.shape=='tile' and same or self.shape=='radius' and land and land[0][0]<=.4:
            raise ValueError('enemy on stone tile')
        new=self.pay(r6.battle.PRICES['Stone'],a)
        r6.require(self.load.get(r6.WANG)==2 and r6.WANG in self.units and self.stock>0
                   and self.t-self.last_stone>=3.9999,'stone unavailable')
        r6.require(free and q not in r6.BANNED and r6.TILES[q]['buildableType']!='NONE','stone tile')
        r6.require(not land or land[0][0]>self.cfg['stone_occupancy'],'enemy on stone tile')
        return q,new

    def device(self,a):
        if a['value']=='Drone':
            r6.require(self.t+1e-7>=self.drone_ready,'drone redeploy cooldown')
            super().device(a)
            self.drone_ready=self.t+self.drone_cd_f/30
            return
        if a['value']!='Stone' or self.cfg['stone_nearest']:
            return super().device(a)
        # Keep R6's delayed placement and polling clocks even at delay=0.
        q,new=self.stone_terms(a,record=True)
        check=self.checks[-1]
        if getattr(self, 'cost_watch', None) is not None:
            self.cost_watch.paid(self,a,r6.battle.PRICES['Stone'],new)
        self.dp=new
        self.last_stone=self.t
        self.stock-=1
        self.stones[q]={}
        self.placed[q]=(self.t,True)
        check['ok']=True
        self.connect(self.t,{q})
        self.talents.append((self.t+self.delay/30,q,self.t,check))
        self.generate()

    def generate(self):
        if self.cfg['stone_nearest']:
            return super().generate()
        while self.talents and self.talents[0][0]<=self.t+1e-7:
            due,q,start,check=self.talents.pop(0)
            if self.placed.get(q)!=(start,True):
                continue
            p=self.choose_talent(q,check)
            if p is not None:
                check.update(auto=p,generated=self.t,due=due)
                self.stones[p]={}
                self.placed[p]=(self.t,False)
                self.connect(start,{p})

def snapshot(plan,cut,end,**opts):
    return r6.snapshot(plan,cut,end,model_cls=Model,**opts)

def sweep(plan,ids,width,end,gate,grid=False,**opts):
    return r6_sweep(plan,ids,width,end,gate,grid,model_cls=Model,**opts)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('plan',type=Path)
    cli.add_argument('--until',type=float,default=210)
    cli.add_argument('--indices',type=int,nargs='+')
    cli.add_argument('--width',type=int,default=15)
    cli.add_argument('--gate',type=float,default=120)
    cli.add_argument('--grid',action='store_true')
    cli.add_argument('--warn-stone-cost',action='store_true',help='Warn on stderr about cheaper earlier Stone placements')
    group=cli.add_mutually_exclusive_group()
    group.add_argument('--ordered-stones',action='store_true',default=True,help='Enemy, terrain, then U/R/D/L (default)')
    group.add_argument('--nearest-stones',dest='ordered_stones',action='store_false',help='Historical R7 comparison')
    cli.add_argument('--talent-delay',type=int,help='Override talent decision delay in 30 Hz frames')
    cli.add_argument('--block-offset',choices=('off','inner','multi'))
    cli.add_argument('--aggro-bins',action=argparse.BooleanOptionalAction,default=None)
    cli.add_argument('--project-route',action=argparse.BooleanOptionalAction,default=None)
    args=cli.parse_args()
    if args.warn_stone_cost and (args.indices or not args.ordered_stones):
        cli.error('--warn-stone-cost requires a single ordered replay')
    rules=dict(block_offset=args.block_offset,aggro_bins=args.aggro_bins,project_route=args.project_route)
    if args.talent_delay is not None and args.talent_delay<0:cli.error('negative talent delay')
    p=r6.read(args.plan)
    if args.indices:
        output=sweep(p,args.indices,args.width,args.until,args.gate,args.grid,ordered_stones=args.ordered_stones,delay=args.talent_delay,**rules)
    else:
        b=Model(p,ordered_stones=args.ordered_stones,delay=args.talent_delay,**rules)
        if args.warn_stone_cost:b.watch_stones()
        output=r6.battle.brief(b.run(args.until))
        if args.warn_stone_cost:b.cost_watch.emit()
    print(json.dumps(dict(model='R7' if args.ordered_stones else 'R7-nearest',result=output),ensure_ascii=False))

