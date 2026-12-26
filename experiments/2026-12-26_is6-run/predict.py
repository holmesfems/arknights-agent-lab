"""Fast battle approximation for choosing a node, squad and opening. No device access."""
from collections import Counter
from math import dist
from types import SimpleNamespace as Record
from stages import HERE, FIRST, load
from routes import Map, HZ, stats, table, remaining_distance
import variants
import climate
import support
import carts
from ritual import Ritual
import ambusher
from reuse import Rotation
from support import RAI, KAL
from guards import ZIMA
from field import footprint, DIRECTIONS, damage

TEX = "血掟テキサス"
HOS = "斬業ホシグマ"
GUM = "グム"
EY = "エイヤフィヤトラ"
MED = "予備隊員-支援"
VER = "ヴァーミル"
DEF = "予備隊員-重装"
CAST = "予備隊員-術師"
BOW = "予備隊員-狙撃"
GUARD = "予備隊員-近距離"
INITIAL = [EY, GUM, VER, DEF, MED, CAST, BOW, TEX]


def roster(conf):
    everyone = load(FIRST/'case.json')['units']
    everyone.update(load(HERE/'additions.json'))
    if conf.get('ambusher'):
        everyone[ambusher.ASC]=ambusher.card()
    for n in range(1,conf.get('towers',0)+1):
        everyone['サントラ'+str(n)]=dict(everyone['サントラ'],summon=True)
    for name, change in conf.get('patch',{}).items():
        everyone[name] = {**everyone[name], **change}
    return {k:everyone[k] for k in conf.get('squad',INITIAL)}


def analyze(spec, conf):
    weight = max([n for n in (2,3,4) if any('必要ブロック数'+str(n) in x for x in spec['abilities'])] or [1])
    return Record(**spec, weight=weight,
                  unblock=spec['air'] or spec['key'] in conf.get('unblock',[]) or
                          any('ブロック不可' in x for x in spec['abilities']),
                  hit_count=any('回ダメージを受けると撃破' in x or
                                (conf.get('hit_tokens',True) and '回数ダメージを受けると撃破' in x)
                                for x in spec['abilities']),
                  dtype='arts' if spec['key'] in conf.get('arts',[]) else 'physical')


class Trial:
    def __init__(self,m,conf):
        self.m, self.conf = m, conf
        self.units = roster(conf)
        self.es = {k:analyze(e,conf) for k,e in m.spec.items()}
        self.senders = carts.register(self.es,conf,analyze) if conf.get('carts') else {}
        self.carts = {x[0] for x in self.senders.values()}
        for sp in list(self.es.values()):
            if sub:=sp.talents.get('DeadSpawn.enemy_key'):
                self.es[sub]=analyze(stats(dict(id=sub,level=0)),conf)
        self.atk_speed = {tuple(p):v for p,v in conf.get('aspd',[])}
        if conf.get('right_column'):
            tiles=[p for p,k in m.terrain.items() if k.startswith('tile_dygmny_')]
            right=max((p[0] for p in tiles), default=-1)
            self.atk_speed.update({p:conf['right_column'] for p in tiles if p[0]==right})
        self.hp = m.hp*conf.get('hp',1)
        self.atk = m.atk*conf.get('atk',1)
        self.life = conf['life']+conf['shield']
        self.slots = conf.get('slots', m.opt['characterLimit']+2)
        self.dp0 = conf.get('dp',m.opt['initialCost'])
        self.rate = conf.get('rate',1/m.opt['costIncreaseTime'])
        self.chariot = conf.get('chariot',False)
        self.soil = {p for p,k in m.terrain.items() if k.startswith('tile_dygmny_')} if conf.get('soil') else set()
        self.stun = conf.get('stun',1.)
        self.special=conf.get('special',False)
        self.cold=climate.Cold(m) if conf.get('cold') else None
        self.hover=conf.get('hover',False)
        self.wide={}
        self.escorts=set(conf.get('escort',[]))
        self.garrison=[]
        for p,key in m.fixed.items():
            if key in conf.get('garrison',[]):
                card=table('character_table')[key]
                base=card['phases'][0]['attributesKeyFrames'][0]['data']
                self.garrison.append((p,dict(id=key,position='MELEE',armor=base['def'],res=base['magicResistance'],
                                hp=base['maxHp'],atk=base['atk'],block=base['blockCnt'],interval=base['baseAttackTime'],
                                kind='physical',npc=True)))
        self.tracks={(k,r):variants.accelerate(path,conf['rush']) if 'Crash.atk_scale' in self.es[k].talents
                     and conf.get('rush',1)>1 else path for (k,r),path in m.tracks.items()}
        self.cap = conf.get('dp_cap',m.opt['maxCost'] + (30 if self.chariot else 0))
        self.ritual = Ritual(m,self.es,conf,analyze) if 'ritual' in conf else None
        self.reserved = set(m.fixed) | set(map(tuple, conf.get('off',[])))
        self.dps = conf.get('power',1.)
        self.areas = {}
        self.heal_area = {}
        self.options = {}
        for k, u in self.units.items():
            options = []
            radius = u.get('skill',{}).get('wide')
            for p in m.legal[u['position']]:
                if p in self.reserved:
                    continue
                if radius:
                    self.wide[k,p]=climate.zone(p,radius)
                seen = []
                for direction in DIRECTIONS:
                    area = footprint(p,direction,u['range'])
                    if area in seen:
                        continue
                    self.areas[k,p,direction] = area
                    self.heal_area[k,p,direction] = (footprint(p,direction,u['skill']['range'])
                                                      if k==GUM else area)
                    seen.append(area)
                    options.append((p,direction))
            self.options[k] = options

    def run(self,steps,detail=False):
        log, leaks, deaths, allies, living = [], [], [], [], []
        priority = self.conf.get('summon_priority', 'time')
        if priority not in ('time', 'distance'):
            raise ValueError('unknown summon priority')

        def distance_left(enemy):
            if not hasattr(enemy, 'distances'):
                enemy.distances = remaining_distance(enemy.path)
            return enemy.distances[enemy.idx]

        ritual=self.ritual
        if ritual and ritual.options.get('swap'):
            from copy import copy
            ritual=copy(ritual)  # the per-trial cycle replaces its own tile mapping
        cycle=ritual.session() if ritual else None
        redeploy=self.conf.get('after_death',{})
        released={}
        visits=Counter()
        rotation=Rotation(self.units[TEX],self.conf['rotation']) if 'rotation' in self.conf and TEX in self.units else None
        swallowed=set()
        casts=Counter()
        samples={round(x*HZ) for x in self.conf.get('samples',())}
        def allowed(u):
            times=self.conf.get('cast_after',{}).get(u.name,[])
            return casts[u.name]>=len(times) or t>=times[casts[u.name]]*HZ
        added=[]
        helpers=[]
        fire=[]
        sync={round(d['sec']*HZ):d for d in self.conf.get('observe',[])}
        serial=0
        lowest, peak, used = {}, Counter(), set()
        for p,u in self.garrison:
            name=u['id']+'_'+str(p)
            allies.append(Record(s=u,name=name,pos=p,area={p},heal=set(),hp=u['hp'],n=0,
                                 sp=0,charges=0,ready=0,start=0,dot=0,buff=1.,active=0))
            lowest[name]=u['hp']
        boost_until = 0
        def activate(u):
            nonlocal boost_until
            casts[u.name]+=1
            if u.pos in self.soil:
                if t>=boost_until:
                    note('soil',u.name)
                boost_until=t+30*HZ

        def buff():
            return 1.4 if t<boost_until else 1.
        def limit(u):
            return u.s['hp']*(hp_cap+getattr(u,'bonus_health',0))
        def note(what,*data):
            if detail:
                log.append([t/HZ,what,*data])

        def hit(e,atk,kind,source,react=True):
            if e.hp <= 0:
                return
            sp = e.spec
            if e.block and self.conf.get('duel') and 'duel.cchmpn_t_buff_self.def' in sp.talents and e.block.name!=source:
                return
            shooter=next((a for a in allies if a.name==source),None) if self.special or ritual else None
            ratio=variants.resist(e,shooter,self.conf) if self.special else 1.
            if ritual and shooter and kind!='true':
                ratio*=ritual.scale(e,shooter.pos)
            old_hp=e.hp
            if self.hover and getattr(e,'airborne',False) and kind!='true':
                ratio*=1-sp.talents.get('FlyEvade.prob',0.)
            if kind=='arts' and t<getattr(e,'fragile',0):
                ratio*=1.35
            if self.senders and kind!='true' and 'act38side_scale.damage_resistance' in sp.talents:
                ratio*=self.conf.get('vendor_ratio',1-sp.talents['act38side_scale.damage_resistance'])
            armor=sp.defense
            if e.block and self.conf.get('duel'):
                armor*=1+sp.talents.get('duel.cchmpn_t_buff_self.def',0)
            dealt=atk if kind=='true' else damage(atk,kind,armor,sp.res*(getattr(e,'res_scale',.8) if t<e.weak else 1))
            if cycle and e is cycle.boss:
                cycle.apply(e,t,ratio*dealt,source)
            else:
                e.hp -= 1 if sp.hit_count else ratio*dealt
            if getattr(e,'standby',0)>t and e.hp<=sp.hp*self.hp*sp.talents['revive.hp_ratio']:
                e.standby=0
                e.ready=t+round(HZ*self.conf.get('wake_delay',.4))
                note('awaken',e.i,source)
            if ('Eat.hp_ratio' in sp.talents and not e.ate and 0<e.hp<sp.hp*self.hp*sp.talents['Eat.hp_ratio']
                and self.conf.get('feed')):
                e.ate=True
                e.hp+=sp.hp*self.hp*.6
            if 'SpeedUp.move_speed' in sp.talents and t>=e.next_speed:
                e.fast = t + HZ*sp.talents['SpeedUp.duration']
                e.next_speed = t + HZ*sp.talents['SpeedUp.cooldown']
            if e.hp<=0:
                if cycle and e is cycle.boss and cycle.lethal(e,t,note,self.hp):
                    return
                note('kill',e.i,e.pos,source)
                if cycle and getattr(e,'beam',False):
                    cycle.explosion(e,t,allies,hurt,note,self.atk)
                if rotation and source==TEX and rotation.live:
                    owner=next((q for q in allies if q.name==TEX),None)
                    if owner and rotation.first_kill(owner,t,hp_cap):
                        note('reset',TEX,e.i)
                if sub:=sp.talents.get('DeadSpawn.enemy_key'):
                    count=int(sp.talents.get('DeadSpawn.cnt',1))
                    if ritual:
                        count+=int(getattr(e,'shots',0)*sp.talents.get('DeadSpawn.cnt_add',0))
                    for _ in range(max(count,1)):
                        added.append((sub,e.path,e.idx,sp.speed))
                if e.block:
                    e.block.n -= sp.weight
                    e.block = None
                if self.cold:
                    self.cold.splash(t,e,allies,hurt,note,self.atk)
            if self.special and react:
                variants.response(e,old_hp,shooter,allies,hurt,self.conf)

        def hurt(u,atk,kind,e):
            if u.hp<=0:
                return
            armor=u.s['armor']*u.buff
            if u.name==ZIMA:
                armor=u.s['armor']*(1+u.mode*u.s['skill']['armor'])
            if self.conf.get('duel') and u.n and any(v.block is u and 'duel.cchmpn_t_buff_blocker.def' in v.spec.talents for v in living):
                armor*=.3
            guard=1.
            if rotation and u.name==TEX and rotation.first and kind!='true':
                guard-=rotation.config.get('guard',.25)
            res=u.s['res']
            if ritual and u.name==HOS:
                # Do not assume survival below zero or bonus health on activation.
                res+=min(1,max(0,1-u.hp/limit(u))/.7)*ritual.options.get('tenacity',45)
            if ritual and getattr(u,'ward',False):
                u.ward=False
                note('ward',u.name,e.i)
                return
            u.hp -= atk if kind=='true' else damage(atk,kind,armor,res)*guard
            lowest[u.name] = min(lowest[u.name], round(u.hp))
            if u.hp>0 and u.name==HOS and u.s['skill']['slot']==1 and not u.dot and hasattr(e,'spec'):
                skill=u.s['skill']
                if u.buff>1:
                    hit(e,u.s['atk']*self.dps*u.buff*buff()*skill['counter'],'arts',u.name,False)
                elif not self.conf.get('no_counter'):
                    u.sp+=1
                    if u.sp>=skill['need']:
                        u.buff=1+skill['buff']
                        activate(u)
                        note('counter',u.name)
            if u.hp <= 0 and u in allies:
                deaths.append([t/HZ,u.name,e.i])
                note('death',u.name,e.i)
                if rotation and u.name==TEX:
                    rotation.release(t,death=True)
                    if u.name not in swallowed:
                        note('available',TEX,rotation.ready/HZ,rotation.price())
                elif u.name in redeploy:
                    released[u.name]=t+round(HZ*redeploy[u.name]['cooldown'])
                    note('available',u.name,released[u.name]/HZ,redeploy[u.name]['cost'])
                allies.remove(u)
                if u.name==RAI and self.conf.get('despawn_tokens'):
                    for a in allies[:]:
                        if a.s.get('summon'):
                            allies.remove(a)
                            note('expire_token',a.name)
                for v in living:
                    if v.block==u:
                        v.block=None

        def heal(u,scale=1):
            zone=u.bigger if hasattr(u,'bigger') and t<u.active else u.heal
            targets = [x for x in allies if not (x.s.get('npc') or x.s.get('summon')) and x.pos in zone and x.hp<limit(x)]
            if not targets:
                return False
            for a in sorted(targets,key=lambda x:x.hp/x.s['hp'])[:u.s.get('targets',1)]:
                a.hp = min(limit(a),a.hp+buff()*scale*u.s['atk']*self.conf.get('heal',1.))
            return True

        def attack(u, nearby):
            name,spec = u.name,u.s
            if name==KAL and u.ammo:
                return support.shot(u,nearby,t,hit,allies,hp_cap,buff(),self.dps,self.conf)
            if spec['kind']=='heal':
                return heal(u)
            if spec['position']=='RANGED':
                stuck=[a for a in allies if a.dot>0 and a.pos in u.area]
                if stuck and (spec.get('id') in ('char_190_clour','char_507_rsnipe')
                              or not any(e.pos in u.area for e in nearby)):
                    stuck[0].dot-=1
                    return True
            if name==GUM and not u.dot and u.charges and heal(u,spec['skill']['params']['heal_scale']):
                activate(u)
                u.charges -= 1
                u.sp -= 4
                return True
            burst=t<u.active and hasattr(u,'wide')
            area=u.wide if burst else u.area
            targets = [e for e in nearby if e.hp>0 and (e.block or e.spec.key not in self.conf.get('stealth',())) and (e.block is u or
                       (e.pos in area and (not (e.spec.air or (self.hover and getattr(e,'airborne',False)))
                                          or (name==HOS and burst and ritual and ritual.options.get('slash_beam')
                                              and getattr(e,'beam',False))
                                          or spec['position']=='RANGED' or spec.get('anti_air'))))]
            if spec.get('summon'):
                leader=next((q for q in allies if q.name==RAI),None)
                if not leader:
                    return False
                if not targets and self.conf.get('relay',False):
                    network=set().union(*(q.area for q in allies if q.s.get('summon') and q.pos in area))
                    targets=[e for e in nearby if e.hp>0 and e.pos in network and
                             (e.block or e.spec.key not in self.conf.get('stealth',()))]
                u.active=leader.active
            if not targets:
                return False
            by_distance = spec.get('summon') and priority == 'distance'
            targets.sort(key=lambda e:(e.block is not u, -e.spec.taunt if ritual else 0, not e.spec.air if spec.get('id') in
                         ('char_190_clour','char_507_rsnipe') else False,
                         distance_left(e) if by_distance else len(e.path)-e.idx))
            e = targets[0]
            if detail and spec.get('summon') and self.conf.get('trace_focus'):
                note('focus', name, e.i, [[v.i, v.spec.name, (len(v.path)-v.idx)/HZ,
                                            distance_left(v)] for v in targets])
            atk = spec['atk'] * self.dps * spec.get('multiplier',1)*u.buff*buff()
            if rotation and name==TEX and t-u.start<8*HZ:
                atk=spec['atk']*self.dps*(buff()+.2)
            if name==ZIMA:
                atk=spec['atk']*self.dps*(u.buff+buff()-1)
            if name in (EY,CAST) and any(a.name==EY for a in allies):
                atk *= 1+self.units[EY].get('talent',{}).get('atk',.09)
            inspire=0.
            if spec.get('summon') and self.conf.get('inspire',0):
                # Add the summoner's current ATK share after the token's own
                # percentage bonuses, including during S3.
                gain=leader.s['skill']['power']-1 if t<leader.active else 0
                inspire=leader.s['atk']*(buff()+gain)*self.conf['inspire']*self.dps
            if burst:
                sk=spec['skill']
                if ritual:
                    amp=sk['power']+buff()-1
                    if name==EY:
                        amp+=spec.get('talent',{}).get('atk',0)
                    atk=spec['atk']*self.dps*amp/sk['power']
                for v in targets[:sk['targets']]:
                    for _ in range(sk.get('hits',1)):
                        hit(v,atk*sk['power'],sk.get('kind','arts'),name)
            elif name==EY and not u.dot and spec['skill'].get('slot')==2 and u.charges:
                activate(u)
                u.charges -= 1
                u.sp -= 4
                hit(e,atk*spec['skill']['params']['fk'],'arts',name)
                e.weak = t+6*HZ
                e.res_scale=1+spec['skill']['params'].get('magic_resistance',-.2)
                for v in nearby:
                    if v is not e and dist(v.xy,e.xy)<=1.02:
                        hit(v,atk*spec['skill']['params']['atk_scale_2'],'arts',name)
            elif (name==RAI or spec.get('summon')) and t<u.active:
                power=self.units[RAI]['skill']['power']
                if ritual:
                    atk=spec['atk']*self.dps*(power+buff()-1)/power
                hit(e,atk*power+inspire,'arts',name)
                e.fragile=t+HZ*2
                e.slow_to=t+HZ*2
            elif name==TEX and t-u.start<10*HZ and spec['skill']['slot']==2:
                for _ in range(2):
                    hit(e,atk*1.5,'arts',name)
            else:
                multiple=spec.get('targets',1)
                if name==VER and t<u.active:
                    multiple=2
                    atk*=1.3
                if name==ambusher.ASC and t<u.active:
                    atk=spec['atk']*self.dps*(buff()+spec['skill']['atk'])
                for v in targets[:multiple]:
                    hit(v,atk+inspire,'arts' if name==HOS and u.buff>1 else spec['kind'],name)
                    if name==ambusher.ASC:
                        ambusher.stack(u,t,v)
                if spec.get('splash'):
                    for v in nearby:
                        if v is not e and dist(v.xy,e.xy)<=spec['splash'] and not (ritual and v.spec.air):
                            hit(v,atk*spec.get('splash_scale',1),spec['kind'],name)
                    if ritual and name==ZIMA and ritual.options.get('highland',True):
                        for p in self.m.legal['RANGED']:
                            if dist(p,e.xy)<=spec['splash']:
                                for v in nearby:
                                    if not v.spec.air and dist(v.xy,p)<=1.05:
                                        hit(v,atk*.24,spec['kind'],name)
            return True

        def rain(u,initial=False):
            victims=[e for e in living if not e.hidden and e.hp>0 and dist(e.xy,u.pos)<1.55 and
                     (e.block or e.spec.key not in self.conf.get("stealth",()))]
            victims.sort(key=lambda e:len(e.path)-e.idx)
            power=u.s['atk']*self.dps*buff()*1.2
            if rotation:
                power=u.s['atk']*self.dps*(buff()+.2)
                if initial:
                    note('s3',TEX,rotation.count,u.pos,[e.i for e in victims])
            for e in victims[:None if initial else 4]:
                if e.spec.key not in self.conf.get('immune',()):
                    e.stopped=max(e.stopped,t+round(self.stun*(2*HZ if initial else 1)))
                if self.hover and self.stun and getattr(e,'airborne',False) and 'FlyEvade.prob' in e.spec.talents:
                    e.airborne=False
                    note('ground',e.i)
                for _ in range(2 if initial else 1):
                    hit(e,power*(1.65 if initial else 1.3),'arts',TEX)

        def deploy(step):
            nonlocal paid,waste
            at,k,p,face = step
            if face=='retreat':
                a=next((x for x in allies if x.name==k),None)
                if not rotation or k!=TEX or not a or (p is not None and tuple(p)!=a.pos):
                    return False
                allies.remove(a)
                for v in living:
                    if v.block is a:
                        v.block=None
                refund=rotation.release(t)
                paid-=refund
                waste=max(waste,self.dp0+t/HZ*self.rate-paid-self.cap)
                note('retreat',k,a.pos,refund,rotation.ready/HZ,rotation.price())
                return True
            p = tuple(p)
            if k in swallowed:
                return False
            u = self.units[k]
            if u.get('summon') and (not any(a.name==RAI for a in allies) or
                                   sum(bool(a.s.get('summon')) for a in allies)>=self.conf.get('summon_limit',3) or
                                   any(a.s.get('summon') and t-a.start<5*HZ for a in allies) and not restoring):
                return False
            full=sum(not (a.s.get('npc') or a.s.get('summon')) for a in allies)>=self.slots
            repeat=rotation if k==TEX else None
            if repeat and (repeat.live or t<repeat.ready):
                return False
            cost=repeat.price() if repeat else u['cost']
            again=k in released and t>=released[k] and visits[k]==1
            if again:
                cost=redeploy[k]['cost']
            if restoring:
                cost=0
            if ((k in used and not (repeat or again)) or (full and not u.get('summon')) or any(v.pos==p for v in allies)
                or (k,p,face) not in self.areas or self.dp0+t/HZ*self.rate-waste<paid+cost-1e-6):
                return False
            if repeat:
                repeat.deploy(t)
                note('spend',k,cost,round(self.dp0+t/HZ*self.rate-waste-paid-cost,2))
            paid += cost
            visits[k]+=1
            if again:
                del released[k]
                note('rejoin',k,cost)
            used.add(k)
            ally = Record(s=u,name=k,pos=p,area=self.areas[k,p,face],heal=self.heal_area[k,p,face],
                          hp=u['hp']*(hp_cap if ritual and ritual.options.get('cap_spawn') else 1),
                          n=0,sp=0,charges=0,ready=t+2,start=t,dot=0,buff=1.,
                          active=0,trigger=t+16*HZ)
            lowest[k] = min(lowest.get(k,u['hp']),u['hp'])
            support.prepare(ally,t,face)
            if k==ambusher.ASC:
                ally.trigger=t+HZ*u['skill']['delay']
            if ritual and not u.get('summon') and ritual.options.get('wards',True):
                ally.ward=any(a.name==KAL and p in a.area for a in allies)
            if k==ZIMA:
                ally.mode=0
                ally.plain=ally.area
                ally.long=footprint(p,face,climate.offsets(u['skill']['range']))
                ally.trigger=t+HZ*u['skill']['delay']
            if (k,p) in self.wide:
                ally.wide=self.wide[k,p]
                ally.trigger=t+u['skill']['delay']*HZ
            if k=='フィリオプシス' and self.conf.get('intensive'):
                ally.bigger=footprint(p,face,climate.offsets('y-7'))
                ally.trigger=t+u['skill'].get('delay',25)*HZ
            allies.append(ally)
            if restoring:
                ally.start=round(at*HZ)
                ally.hp=limit(ally)*snapshot.get('health',{}).get(k,1.)
                ally.ward=False
                ally.charges=snapshot.get('charges',{}).get(k,0)
                # Set the remaining SP clock, before applying the live aura.
                if k in snapshot.get('ready_at',{}):
                    until=snapshot.get('active_until',{}).get(k,0)*HZ
                    ally.active=round(until)
                    first=max(t,until)
                    ally.trigger=first+max(0,snapshot['ready_at'][k]*HZ-first)*snapshot['sp_rate']
                note('on_field',k,p,face)
                return True
            note('deploy',k,p,face)
            if k==TEX and u['skill']['slot']==3:
                if self.conf.get('soil_passive'):
                    activate(ally)
                rain(ally,True)
            if k==TEX and u['skill']['slot']==2:
                for e in living:
                    if not e.hidden and not e.spec.air and dist(e.xy,p)<=1.5:
                        hit(e,1.8*u['atk']*self.dps,'arts',k)
                        e.weak=t+10*HZ
            return True

        start=wave=cursor=next_action=spawned=loss=paid=0
        waste=0
        chariot=False
        hp_cap=1.
        close=None
        reason='timeout'
        begin=0
        restoring=False
        snapshot=self.conf.get('resume')
        if snapshot:
            # A verified intermission, no living/hidden enemies or pending effects.
            # Never silently count unspawned enemies as resolved.
            begin=t=round(snapshot['now']*HZ)
            wave=snapshot['wave']
            start=round(snapshot['wave_start']*HZ)
            items=self.m.waves[wave][0]
            cursor=sum(at+start<t for at,_,_ in items)
            serial=spawned=cursor+sum(len(w[0]) for w in self.m.waves[:wave])
            if (snapshot['resolved']!=spawned or not snapshot.get('empty') or
                    snapshot['total']!=sum(len(w[0]) for w in self.m.waves) or
                    spawned>=snapshot['total'] or any(a[0]*HZ<begin for a in steps)):
                raise ValueError('cannot reconcile checkpoint with remaining wave')
            chariot=self.chariot and snapshot['dp']>=99
            hp_cap=1.5 if chariot else 1.
            paid=self.dp0+t/HZ*self.rate-snapshot['dp']
            if rotation:
                rotation.count=snapshot['tex_deployments']
                rotation.ready=round(snapshot['tex_ready']*HZ)
            if ritual and snapshot.get('swapped'):
                if ritual is self.ritual:
                    raise ValueError('require per-trial color mapping')
                ritual.mark={p:1-v for p,v in ritual.mark.items()}
            note('checkpoint',spawned,snapshot['total'],snapshot['evidence'])
            restoring=True
            for v in snapshot['field']:
                if v[0]>snapshot['now'] or v[1]==TEX or not deploy(v):
                    raise ValueError('cannot restore live deployment')
            restoring=False
        for t in range(begin,self.conf.get('seconds',350)*HZ+1):
            living = [e for e in living if e.hp>0]
            for sub,path,idx,original in added:
                sp=self.es[sub]
                factor=original/max(.05,sp.speed)
                x,y,h,_,xx,yy=path[idx]
                track=[path[idx+min(len(path)-idx-1,int(i/factor))]
                       for i in range(max(1,round((len(path)-idx)*factor)))]
                living.append(Record(spec=sp,path=track,idx=0,block=None,i=serial,
                           hp=sp.hp if sp.hit_count else sp.hp*self.hp,ate=False,global_at=10**9,stopped=0,
                           fast=0,next_speed=0,weak=0,ready=t+2,pos=(x,y),xy=(xx,yy),hidden=h))
                note('derived',serial,sp.name,(x,y))
                serial+=1
            added.clear()
            while wave<len(self.m.waves):
                items,cap,post = self.m.waves[wave]
                while cursor<len(items) and items[cursor][0]<=t-start:
                    _,key,route = items[cursor]
                    sp = self.es[key]
                    path = self.tracks[key,route]
                    x,y,h,_,xx,yy = path[0]
                    target_list=helpers if key in self.escorts else living
                    target_list.append(Record(spec=sp,path=path,idx=0,block=None,i=serial,ate=False,stopped=0,
                                         engaged=0,hits_by_npc=0,crashed=False,
                                         guide_at=t+10*HZ,haste_to=0,
                                         hp=sp.hp if sp.hit_count else sp.hp*self.hp,
                                         global_at=t+20*HZ if key in self.conf.get('seal',[]) else 10**9,
                                         fast=0,next_speed=0,weak=0,ready=t+2,pos=(x,y),xy=(xx,yy),hidden=h))
                    note('spawn',serial,sp.name,route)
                    if cycle:
                        cycle.start(target_list[-1],t,note)
                    if self.conf.get('inspection') and 'revive.unmove_duration' in sp.talents:
                        v=target_list[-1]
                        v.standby=t+HZ*self.conf.get('wait_s',sp.talents['revive.unmove_duration'])
                        v.stride=self.conf.get('awake_speed',int(sp.talents['revive.move_speed']))
                    if self.hover and 'FlyEvade.prob' in sp.talents:
                        target_list[-1].airborne=True
                        target_list[-1].absorb_at=t+10*HZ
                    serial+=1
                    spawned+=1
                    cursor+=1
                if cursor<len(items):
                    break
                if close is None:
                    waiting=living
                    if cycle and wave==0:
                        waiting=any(not getattr(v,'beam',False) and
                                    (v is not cycle.boss or not cycle.ready_wave) for v in living)
                    if waiting and (cap<0 or t-start < (items[-1][0] if items else 0)+cap):
                        break
                    close=t+post
                if t<close:
                    break
                wave+=1
                close=None
                cursor,start=0,t
            if wave==len(self.m.waves) and not living:
                reason='resolved'
                break
            if cycle:
                serial=cycle.update(t,living,serial,self.es,note)
            if t in sync:
                patch=sync[t]
                for a in list(allies):
                    if a.name in patch.get('ready',[]):
                        # Only for an observed READY at or before the live prefix.
                        a.trigger=t
                        a.active=0
                        if hasattr(a,'ammo'):
                            a.ammo=0
                    if a.name in patch.get('ammo',{}):
                        a.ammo=patch['ammo'][a.name]
                        if a.ammo:
                            a.trigger=10**9
                    if a.name in patch.get('lost',[]):
                        # A verified absence supersedes modeled shields and mitigation.
                        a.ward=False
                        hurt(a,a.hp+1,'true',Record(i='observed'))
                    elif a.name in patch.get('ally_ratio',{}):
                        a.hp=a.s['hp']*patch['ally_ratio'][a.name]
                for e in living:
                    if cycle and e is cycle.boss and patch.get('break_now') and e.phase==1:
                        note('unmodeled_damage',e.i,round(e.hp))
                        cycle.lethal(e,t,note,self.hp)
                    if cycle and e is cycle.boss and 'route_time' in patch:
                        idx=round(HZ*patch['route_time'])
                        if not 0<=idx<len(e.path) or tuple(patch['seen_cell'])!=e.path[idx][:2]:
                            raise ValueError('observed position disagrees with track')
                        e.idx=idx
                        e.ready=t+round(patch.get('attack_delay',1)*HZ)
                    if str(e.i) in patch.get('ratio',{}):
                        e.hp=e.spec.hp*self.hp*patch['ratio'][str(e.i)]
                        if e.hp<=0 and e.block:
                            e.block.n-=e.spec.weight
                            e.block=None
                note('observed',patch)
            waste=max(waste,self.dp0+t/HZ*self.rate-paid-self.cap)
            while next_action<len(steps) and round(steps[next_action][0]*HZ)<=t:
                if not deploy(steps[next_action]):
                    reason='invalid'
                    break
                next_action+=1
            if reason=='invalid':
                break
            if self.chariot:
                active=self.dp0+t/HZ*self.rate-paid-waste>=99-1e-6
                if active!=chariot:
                    note('chariot',active)
                    chariot=active
                    # Increase healing limit only, no free healing on activation.
                    hp_cap=1.5 if active else 1.
                    if not active:
                        for u in allies:
                            u.hp=min(u.hp,limit(u))
            visible=[]
            if self.cold:
                self.cold.pulse(t,allies,note)
            if self.escorts:
                variants.assist(t,helpers,living,allies,hit,self.conf)
            if fire:
                fire=[a for a in fire if a[1]>=t]
                for p,end,amount in fire:
                    if (end-t)%HZ==0:
                        for a in tuple(allies):
                            if dist(p,a.pos)<=1.05:
                                hurt(a,amount,'arts',Record(i='fire'))
            if t%HZ==0:
                for u in tuple(allies):
                    if u.dot:
                        hurt(u,self.atk*40,'arts',Record(i='seal'))
            for e in living:
                if e.hp<=0:
                    continue
                x,y,h,mv,xx,yy = e.path[e.idx]
                sp=e.spec
                e.pos,e.xy,e.hidden=(x,y),(xx,yy),h
                if self.conf.get('inspection') and 'civilianTalent.max_cost' in sp.talents:
                    continue
                if h:
                    continue
                if not (cycle and e is cycle.boss and t<e.invulnerable):
                    visible.append(e)
                if sp.key in self.senders:
                    carts.send(e,t,self.senders[sp.key],added,note)
                if e.block and self.conf.get('mask'):
                    support.mask(e.block,e,t,hit,self.dps,buff(),bool(ritual))
                    if e.hp<=0:
                        continue
                if self.hover and getattr(e,'absorb_at',10**9)<=t:
                    if every:=self.conf.get('absorb'):
                        climate.absorb(t,e,self.hp,note)
                        e.absorb_at+=every*HZ
                if t<e.stopped:
                    continue
                if cycle and e is cycle.boss and t<e.revive:
                    continue
                if getattr(e,'standby',0)>t:
                    continue
                if self.special and getattr(e,'engaged',0):
                    continue
                if self.special and sp.hit_count and 'スキル発動を封じる' in ''.join(sp.abilities):
                    nearby=next((a for a in allies if dist(a.pos,e.xy)<=.51),None)
                    if nearby:
                        nearby.dot+=round(e.hp)
                        note('seal',e.i,nearby.name)
                        e.hp=0
                    continue
                if t>=e.global_at and allies:
                    e.global_at=t+20*HZ
                    target=allies[-1]
                    note('seal',e.i,target.name)
                    target.dot=12
                    hurt(target,self.atk*sp.atk,'arts',e)
                if not e.block and not sp.unblock and not getattr(e,'airborne',False):
                    for a in allies:
                        if a.s['position']=='MELEE' and a.s['block']+chariot-a.n>=sp.weight and dist(a.pos,e.xy)<=.55:
                            if ritual and not ritual.can_block(a,e):
                                continue
                            if 'Fly.def' in sp.talents and self.conf.get('swallow'):
                                note('swallowed',e.i,a.name)
                                if self.conf.get('strict_swallow'):
                                    # Removal is not physical damage. Ignore the return after
                                    # the captor dies, conservatively lock this card.
                                    swallowed.add(a.name)
                                    a.ward=False
                                    hurt(a,a.hp+1,'true',Record(i=e.i))
                                else:
                                    hurt(a,a.hp+a.s['armor']*a.buff+1,'physical',Record(i=e.i))
                                e.airborne=True
                                e.spec=Record(**{**vars(sp),'defense':max(0,sp.defense+sp.talents['Fly.def']),'air':True})
                                break
                            e.block=a
                            e.mask_tick=t+HZ
                            e.ready=t+2
                            a.n+=sp.weight
                            peak[a.name]=max(peak[a.name],a.n)
                            note('block',a.name,e.i)
                            if sp.key in self.carts:
                                carts.explode(e,allies,hurt,note,self.conf)
                                break
                            if self.special and 'Crash.atk_scale' in sp.talents and not e.crashed:
                                e.crashed=True
                                hurt(a,self.conf.get('crash',1500),'physical',e)
                            break
                if e.hp>0 and t>=e.ready and not sp.harmless:
                    target = e.block
                    if not target and sp.ranged:
                        target = next((u for u in reversed(allies) if dist(u.pos,e.xy)<=sp.radius+.1),None)
                    if ritual and sp.coins and not getattr(e,'shots',0):
                        target = next((u for u in reversed(allies) if dist(u.pos,e.xy)<=sp.radius+.1),target)
                    if ritual and sp.coins and getattr(e,'shots',0):
                        target=e.block
                    if ritual and sp.burn:
                        target=next((u for u in allies if dist(u.pos,e.xy)<=sp.radius+.1),None)
                    if target:
                        if sp.key in self.conf.get('guides',[]) and t>=e.guide_at:
                            e.guide_at=t+35*HZ
                            e.haste_to=t+20*HZ
                            hurt(target,self.atk*2*sp.atk,'arts',e)
                            note('guide',e.i,target.name)
                            e.ready=t+HZ*round(self.conf.get('aim',5))
                            continue
                        victims=[target]
                        if cycle and e is cycle.boss:
                            selected=[a for a in reversed(allies) if dist(a.pos,e.xy)<=sp.radius+.1]
                            selected.sort(key=lambda a:(ritual.mark.get(a.pos)!=1-e.color,a is not e.block,a.name==ambusher.ASC))
                            victims=selected[:int(ritual.t['YinYang.attack@max_target'])]
                            note('double',e.i,round(e.hp),[a.name for a in victims])
                        if ritual and sp.burn:
                            victims=[a for a in allies if dist(a.pos,e.xy)<=sp.radius+.1]
                        if (self.cold or self.conf.get('inspection')) and any('最大2体' in text for text in sp.abilities):
                            victims.extend([a for a in reversed(allies) if a is not target and dist(a.pos,e.xy)<=sp.radius+.1][:1])
                        if self.conf.get('inspection') and 'AOEAttack.atk_scale' in sp.talents and not getattr(e,'shots',0):
                            victims.extend(a for a in allies if a is not target and dist(a.pos,target.pos)<=1.5)
                        e.shots=getattr(e,'shots',0)+1
                        for victim in victims:
                            if self.cold and e.shots%3==0 and any('2回攻撃後' in text for text in sp.abilities):
                                self.cold.chill(t,victim,self.conf.get('cold_hit',5),note)
                            amp=sp.talents.get('atkup.atk_scale',1.) if t<getattr(victim,'ice',0) else 1.
                            if ritual:
                                amp=ritual.scale(e,victim.pos,True)
                                if sp.coins and e.shots==1:
                                    amp*=sp.talents['Attack.attack@atk_scale']
                                if 'AtkUp.atk' in sp.talents and e.shots<=sp.talents.get('DeadSpawn.cnt',0):
                                    amp*=1+sp.talents['AtkUp.atk']
                                if sp.adhesive and e.shots<=3:
                                    victim.dot+=12
                                    note('seal',e.i,victim.name)
                            if sp.key in self.conf.get('first_blow',[]) and e.shots==1:
                                amp*=2.
                            if self.conf.get('inspection') and e.shots==1:
                                amp*=sp.talents.get('AOEAttack.atk_scale',1.)
                            if self.senders:
                                if e.block:
                                    amp*=sp.talents.get('shotbuff.attack@combat_atk_scale',1.)
                                if e.shots==1 and 'shotbuff.attack@headshot_disarmed_duration' in sp.talents:
                                    amp*=sp.talents['shotbuff.attack@headshot_atk_scale']
                                    victim.ready=max(victim.ready,t+round(HZ*sp.talents['shotbuff.attack@headshot_disarmed_duration']))
                                    note('disarm',e.i,victim.name)
                            hurt(victim,self.atk*sp.atk*amp,sp.dtype,e)
                        if self.special and 'ProjectileBoomRange.attack@value' in sp.talents:
                            fire.append((target.pos,t+3*HZ,sp.talents['ProjectileBoomRange.attack@value']*self.conf.get('fire',1.)))
                        e.ready=t+max(1,round(HZ*sp.interval*(.5 if t<getattr(e,'haste_to',0) else 1.)))
            if cycle:
                cycle.collisions_now(t,visible,allies,hurt,note,self.atk)
            if t in samples:
                note('sample',[[e.i,e.pos,round(e.hp)] for e in visible if e.hp>0],
                     {a.name:round(a.hp) for a in allies},round(self.dp0+t/HZ*self.rate-waste-paid,2))
            aura=max((a.s.get('aura_sp',0) for a in allies),default=0) if self.conf.get('sp_aura') else 0
            if cycle and ritual.options.get('skip_warp') and cycle.boss and t<cycle.boss.invulnerable:
                visible=[e for e in visible if e is not cycle.boss]
            threats=([e for e in visible if not getattr(e,'beam',False)]
                     if ritual and ritual.options.get('hold_beams',True) else visible)
            for u in tuple(allies):
                if u.hp<=0:
                    continue
                if aura and t>=u.active and getattr(u,'trigger',0)>t and not getattr(u,'ammo',0):
                    u.trigger-=aura
                if u.name==ZIMA:
                    if t>=u.trigger and not u.dot and t>=getattr(u,'ice',0):
                        u.mode=1 if u.trigger<10**8 and not u.active else 2
                        u.area=u.long
                        u.buff=1+u.s['skill']['atk']*u.mode
                        u.active=t+u.s['skill']['duration']*HZ if u.mode==1 else 10**9
                        u.trigger=u.active+u.s['skill']['need']*HZ
                        note('auto',u.name,u.mode)
                        activate(u)
                    elif u.mode==1 and t>=u.active:
                        u.area=u.plain
                        u.buff=1
                        u.mode=0
                if hasattr(u,'wide') and allowed(u):
                    climate.ability(u,t,threats,note,activate,self.conf)
                if ritual and u.name==HOS and ritual.options.get('s3_health'):
                    bonus=float(t<u.active)
                    if bonus!=getattr(u,'bonus_health',0):
                        fraction=u.hp/limit(u)
                        u.bonus_health=bonus
                        u.hp=limit(u)*fraction
                        note('max_hp',u.name,round(limit(u)))
                if u.name==ambusher.ASC and allowed(u):
                    ambusher.use(u,t,threats,note,activate)
                if u.name in (KAL,RAI) and allowed(u):
                    if u.name==RAI and self.conf.get('towers'):
                        u.extended=u.area.union(*(a.area for a in allies if a.s.get('summon')))
                    support.empowered(u,threats,t,activate,note,self.conf)
                if hasattr(u,'bigger') and t>=u.trigger and t>=getattr(u,'ice',0) and not u.dot and allowed(u):
                    recorded=self.conf.get('sync_medic') and t in (round(x*HZ) for x in self.conf.get('forced',{}).get(u.name,[]))
                    if recorded or self.conf.get('force_medic') or any(a.pos in u.bigger and a.hp<a.s['hp']*.72 for a in allies):
                        note('skill',u.name)
                        u.active=t+u.s['skill'].get('duration',36)*HZ
                        u.trigger=u.active+100*HZ
                        activate(u)
                        u.ready=t
                if u.name==TEX and t==getattr(u,'refresh_at',None):
                    u.start=t
                    rain(u,True)
                if u.name==TEX and u.s['skill']['slot']==3 and 0<t-u.start<=8*HZ and (t-u.start)%HZ==0:
                    rain(u)
                if u.name==VER and self.conf.get('auto_ver') and t>=u.trigger and not u.dot and t>=getattr(u,'ice',0):
                    if any(e.hp>0 and e.pos in u.area for e in visible):
                        activate(u)
                        note('ver',u.name)
                        u.active=t+17*HZ
                        u.trigger=u.active+21*HZ
                if u.name in (GUM,EY) and not hasattr(u,'wide') and u.s['skill'].get('need') and u.charges<u.s['skill'].get('charges',2):
                    u.sp+=1+max((x.s.get('aura_sp',0.) for x in allies),default=0.)
                    if u.sp>=u.s['skill']['need']*HZ:
                        u.charges+=1
                        u.sp=0
                if u.ready<=t and t>=getattr(u,'ice',0) and attack(u,visible):
                    interval=u.s['interval']
                    if hasattr(u,'wide') and t<u.active:
                        interval=u.s['skill'].get('interval',interval)
                    if hasattr(u,'bigger') and t<u.active:
                        interval-=u.s['skill'].get('reduce',1.9)
                    speed=100+self.conf.get('global_aspd',0)+self.atk_speed.get(u.pos,0)-(30 if t<getattr(u,'chilled',0) else 0)
                    if u.s.get('summon'):
                        speed+=self.conf.get('summon_aspd',0)
                    if rotation and u.name==TEX and rotation.first:
                        speed+=rotation.config.get('aspd',8)
                    delay=interval*HZ*100/max(10,speed)
                    if ritual:
                        delay+=getattr(u,'carry',0)
                        u.carry=delay-round(delay)
                    u.ready=t+max(1,round(delay))
            if self.conf.get('ambusher'):
                asc=next((a for a in allies if a.name==ambusher.ASC),None)
                for e in visible:
                    if e.hp>0:
                        ambusher.pulse(asc,t,e,hit,self.dps,buff(),self.conf.get('dot_credit',True))
            for e in living:
                if e.block or e.hp<=0 or t<e.stopped or (self.escorts and getattr(e,'engaged',0)):
                    continue
                if t<getattr(e,'slow_to',0) and t%5 and e.path[e.idx][3] and self.conf.get('allow_slow',True):
                    continue
                if getattr(e,'standby',0)>t:
                    continue
                if self.conf.get('ambusher') and e.path[e.idx][3] and ambusher.skip_step(e):
                    continue
                e.idx+=getattr(e,'stride',1)+(round(e.spec.talents.get('SpeedUp.move_speed',0))
                          if t<e.fast and e.path[e.idx][3] else 0)
                if e.idx>=len(e.path):
                    if getattr(e,'beam',False):
                        e.hp=0
                        note('exit',e.i)
                        continue
                    if self.m.terrain.get(e.pos)=='tile_hole':
                        note('hole',e.i,e.pos)
                        e.hp=0
                        continue
                    loss+=e.spec.loss
                    if cycle and e is cycle.boss:
                        e.escaped_hp=e.hp
                    leaks.append([t/HZ,e.i,e.spec.name,e.pos,round(e.hp),e.spec.loss])
                    note('leak',e.i,e.pos)
                    e.hp=0
            if loss>=self.life:
                reason='life'
                break
        return dict(reason=reason,sec=t/HZ,spawned=spawned,extra=serial-spawned,loss=loss,hp_loss=max(0,loss-self.conf['shield']),
                    leaks=leaks,deaths=deaths,min_hp=lowest,peak=dict(peak),used=next_action,
                    pending=sum(len(p[0]) for p in self.m.waves)-spawned,alive=sum(e.hp>0 for e in living),
                    events=log,**({'boss':cycle.report()} if cycle else {}))
