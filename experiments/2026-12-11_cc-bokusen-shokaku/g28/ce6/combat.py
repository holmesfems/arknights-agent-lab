"""CE-6 30Hz replay. No frame annotations or expected outcomes are read here."""
from pathlib import Path
from math import dist,ceil,isfinite
import json,sys
from stage import load,schedule,tick,HZ
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from battle import Battle,damage
from seven_stage import cells

def read(name):return json.loads((ROOT/(name+'.json')).read_text('utf8'))
def gap(pos,center):
    return sum(max(0,abs(a-b)-.5)**2 for a,b in zip(pos,center))**.5

# CE-6 only. Contact polling, offsets and height projection are empirical.
# Keep the bare constructor for reproducibility of historical parameter sweeps.
CURRENT = dict(block_poll=True,poll_window=True,contact_wait=True,defer_block_target=True,
               policy="split_preview",horn_birth=(3,1),volley_offset=1.,ties="midpoint",
               idle_contact=True,shared_scan=True,reset_idle_scan=True,volley_lateral=.25,
               same_tick_operators=True,height_planar=1.,s2_offset=.705,pre_move_tracking=True,
               horn_offset=.737,s2_forward=True,snapshot_range=True,horn_forward_height=.64,
               overlap_contact=True)

class CE(Battle):
    @classmethod
    def current(cls, **overrides):
        return cls(**{**CURRENT, **overrides})

    # Reuse event timing, the flight queue, physical/arts damage, and rotated cells.
    trace_motion=True
    motion_3d=False
    def __init__(self,policy='fragment',cycle_extra=1,initial=None,trace=True,*,baseline=False,motion=True,
                 acquisition=None,volley_offset=1.,splash=1.1,heavy_contact=.65,
                 horn_wait=3,horn_offset=.75,ties=None,ling_wait=None,ling_cycle=None,
                 local_scale=.25,ling_on_impact=True,ground_splash=True,
                 contact_model=True,acceleration=None,stance_wait=None,
                 uniform_contact=None,reset_on_end=None,tracking=True,reset_on_empty=None,
                 scan_period=3,scan_delay=None,contact_offset=True,
                 block_poll=False,rank_poll=None,poll_window=False,contact_wait=False,
                 summon_compression=None,defer_block_target=False,
                 idle_contact=False,shared_scan=False,reset_idle_scan=False,
                 volley_lateral=None,same_tick_operators=False,
                 height_planar=0.,s2_offset=None,pre_move_tracking=False,s2_forward=False,
                 snapshot_range=False,horn_forward_height=None,
                 overlap_contact=False,wind_contact=False,
                 horn_cycle=True,horn_birth=(2,1),s2_local=True,cancel_on_loss=None,
                 summon_scan=True,summon_period=3,summon_margin=.05,retry_next_tick=True):
        self.motion=motion and not baseline
        self.contact_model=contact_model and self.motion
        self.tracking=tracking and self.contact_model
        self.pre_move_tracking=bool(pre_move_tracking and self.tracking)
        self.horn_cycle=bool(horn_cycle and self.tracking)
        self.ling_cycle=self.tracking and (self.horn_cycle if ling_cycle is None else ling_cycle)
        if ling_wait is None:ling_wait=1 if self.ling_cycle else 2
        self.s2_local=self.horn_cycle and s2_local
        self.cancel_on_loss=self.horn_cycle if cancel_on_loss is None else cancel_on_loss
        if scan_delay is None:scan_delay=0 if self.horn_cycle else 1
        if not isinstance(scan_period,int) or scan_period<1 or scan_delay<0:raise ValueError('search clock')
        if len(horn_birth)!=2 or any(type(n)!=int or n<1 for n in horn_birth):
            raise ValueError('spawn visibility')
        self.horn_birth=horn_birth
        # Melee summon hypothesis. An explicit acquisition wait selects the
        # earlier fixed-wait model to keep old experiments reproducible.
        self.summon_scan=self.tracking and summon_scan and acquisition is None
        if not isinstance(summon_period,int) or summon_period<1 or not 0<=summon_margin<=.1:
            raise ValueError('summon search')
        self.retry_next_tick=retry_next_tick and self.summon_scan
        self.summon_period=summon_period
        self.summon_compression=self.horn_cycle if summon_compression is None else summon_compression
        self.summon_margin=summon_margin
        self.scan_period=scan_period
        # Experimental movement sampling, independent of animation events.
        self.block_poll=block_poll
        if idle_contact and not block_poll:raise ValueError('idle_contact requires block_poll')
        self.idle_contact=idle_contact
        self.reset_idle_scan=reset_idle_scan and self.summon_scan
        self.shared_scan=shared_scan
        self.history_length=2*scan_period-1 if shared_scan else scan_period
        if poll_window and not block_poll:raise ValueError('poll_window requires block_poll')
        self.poll_window=poll_window
        self.contact_wait=contact_wait
        self.defer_block_target=defer_block_target
        self.rank_poll=block_poll if rank_poll is None else rank_poll
        self.scan_delay=scan_delay
        self.contact_offset=contact_offset and self.tracking
        if self.tracking and acceleration is None:acceleration=3.25
        if uniform_contact is None:uniform_contact=self.tracking
        if acquisition is None:acquisition=2 if self.tracking else 6
        self.stance_wait=(1 if self.tracking else 2) if stance_wait is None else stance_wait
        self.acceleration=acceleration
        self.uniform_contact=uniform_contact
        self.reset_on_end=self.horn_cycle if reset_on_end is None else reset_on_end
        self.reset_on_empty=self.reset_on_end if reset_on_empty is None else reset_on_empty
        if acceleration is not None and acceleration<=0:raise ValueError('acceleration')
        self.radii={k:next(round(r['radius'],6) for r in rows if 'radius' in r)
                    for k,rows in read('contacts')['actors'].items()}
        self.horn_wait=horn_wait if self.motion else 0
        self.horn_offset=horn_offset if self.motion else 0
        self.ling_wait=ling_wait if self.motion else 0
        self.ling_on_impact=ling_on_impact and self.motion
        self.ground_splash=ground_splash
        self.scale=local_scale if self.motion else 0
        self.points=read('points') if self.motion else None
        if initial is None:
            initial=1 if policy in ('indicators','split_preview','double_info') else (5 if self.motion else 4)
        if ties is None:ties='reverse' if self.motion else 'input'
        self.baseline=baseline
        self.acquisition=0 if baseline else acquisition
        self.volley_offset=0 if baseline else volley_offset
        if volley_lateral is not None and not isfinite(volley_lateral):
            raise ValueError("invalid lateral offset")
        self.volley_lateral=volley_lateral if self.motion else None
        self.same_tick_operators=same_tick_operators
        if not -1<=height_planar<=1:raise ValueError("invalid height projection")
        if s2_offset is not None and (not isfinite(s2_offset) or s2_offset<0):
            raise ValueError("invalid skill offset")
        self.height_planar=height_planar
        self.height_vertical=(1-height_planar**2)**.5
        self.s2_offset=s2_offset
        self.s2_forward=s2_forward
        if horn_forward_height is not None and (not isfinite(horn_forward_height) or horn_forward_height<0):
            raise ValueError('invalid forward muzzle height')
        self.horn_forward_height=horn_forward_height
        self.snapshot_range=snapshot_range
        self.overlap_contact=overlap_contact
        self.wind_contact=wind_contact
        self.splash=1.1 if baseline else splash
        self.heavy_contact=.5 if baseline else heavy_contact
        self.data=load()
        self.trace_motion=trace
        self.plan=read('plan')
        self.clips=read('timing')['clips']
        self.active={}
        self.extra=cycle_extra
        self.flights=[];self.pending=[];self.log=[];self.enemies={};self.units={}
        self.dead=self.leaks=self.stacks=0
        self.dp=self.data['options']['initialCost']
        self.actions={}
        self.options=self.data['options']
        self.f=0;self.t=0
        for e in schedule(self.data,policy,ties):
            self.actions.setdefault(e['frame']+initial,[]).append(('spawn',e))
        for e in self.plan['deploy']:
            self.actions.setdefault(e['frame'],[]).append(('deploy',e))
        user=read('actions')
        for e in user['events']:
            self.actions.setdefault(ceil((e['video']-480)/2),[]).append((e['op'],e))
        self.profiles={}
        self.grids={}
        self.ids={}
        for q in read('operators')['operators']+[read('bassline')]:
            p=q['profile'];id=p['operator']['id'];key=id.split('_')[-1]
            self.ids[key]=id
            self.profiles[key]=p['modules'][0]['levels'][-1]['stats_with_module'] if key!='baslin' else p['stats']['total']
            self.grids[key]=p['range']['grid'].replace('＠','◎')
            if key=='ling':
                token=p['tokens'][0]
                self.ids['soul1']=token['id']
                self.grids['soul1']=token['range']['grid']
                base=token['stats'].copy()
                for k,v in user['token'].items():base[k]+=v
                self.profiles['soul1']=base
        self.speed={r['name']:r['fields']['_speed'] for group in read('projectiles').values() for r in group if '_speed' in r['fields']}
    def record(self,event,**fields):
        if self.trace_motion or event in ('kill','leak','death','invalid'):
            self.log.append(dict(frame=self.f,event=event,**fields))
    @staticmethod
    def stun_profile(skills):
        # CE-6 stuncombat charges on ordinary hits and spends on the next one.
        for skill in skills:
            if skill['prefabKey']!='stuncombat':continue
            seconds,=[v['value'] for v in skill['blackboard'] if v['key']=='stun']
            cost=skill['spCost']
            if cost<0 or int(cost)!=cost or not isfinite(seconds) or seconds<=0:
                raise ValueError('invalid stuncombat data')
            return int(cost)+1,tick(seconds)
        return None

    def stun_hit(self,a,u):
        profile=a.get('stun_profile')
        if not profile or a['attacks']%profile[0] or u['hp']<=0:return
        if self.motion:a['recover']=self.f+a['post']
        # A stun cancels an outstanding windup without refunding its cooldown.
        if u['wind'] is not None:
            self.record('interrupted',name=u['name'],reason='stun',
                        scheduled=u['wind'][0],ready=u['next'])
            u['wind']=None
        u['stun']=max(u['stun'],self.f+profile[1])
        self.record('stun',name=u['name'],source=a['id'],until=u['stun'],
                    recover=a.get('recover',self.f))

    def spawn(self,e):
        route=self.data['routes'][e['route']]
        p=self.data['enemies'][e['enemy']]
        a=dict(id=e['index'],key=e['enemy'],p=p,hp=p['maxHp'],pos=tuple(route[0]),path=route[1:],
               remaining=sum(dist(x,y) for x,y in zip(route,route[1:])),hidden=False,
               next=0,wind=None,block=None,attacks=0)
        a.update(born=self.f,recent=(),stun_profile=self.stun_profile(p['skills']))
        self.enemies[a['id']]=a
        self.record('spawn',id=a['id'],pos=a['pos'],key=a['key'])
    def deploy(self,e):
        k=e['key'];p=self.profiles[k];pt=tuple(e['pos'])
        if self.dp<p['cost'] or any(x['pos']==pt for x in self.units.values()):
            self.record('invalid',key=k,reason='cost or occupied',dp=self.dp,pos=pt)
            return
        self.dp-=p['cost']
        name=k if k!='soul1' else k+'@'+str(pt)
        ready=self.f+30
        if self.summon_scan and k=='soul1':
            ready=self.f+tick(self.clips[self.ids[k]]['Start'][0]/HZ)+self.summon_period
        if self.tracking and k=='horn':
            ready=self.f+int(self.clips[self.ids[k]]['Start'][0])+(2 if self.horn_cycle else 1)
        self.units[name]=dict(name=name,key=k,p=p,hp=p['max_hp'],pos=pt,placed=self.f,next=ready,face=e['face'],
            area=cells(self.grids[k],pt,e['face']),wind=None,stun=0,revived=False,ammo=0)
        self.record('deploy',name=name,dp=self.dp)
    def active_skill(self,k):return self.active.get(k,-1)>self.f
    def skill(self,e,begin):
        k=e['key'];u=self.units.get(k)
        if not u:
            self.record('invalid',key=k,reason='missing')
            return
        if begin:
            self.active[k]=self.f+750 if k=='ling' else 10**8
            u['ammo']=10 if k=='horn' else 0
            if k=='horn' and not self.baseline:
                u['wind']=None
                # First muzzle flash follows activation by ~10F. The 5F
                # transition does not appear to add to the 10F loop event.
                # The orange ammo bar is filled on the following update.
                u['next']=self.f+int(self.tracking)
                u['searching']=False
            else:
                u['next']=max(u['next'],self.f+(5 if k=='horn' else 0))
        else:
            if k=='horn' and self.active_skill(k) and 0<u['ammo']<=5:
                targets=self.acquire(u)
                if targets:
                    if self.baseline:
                        for _ in range(u['ammo']):self.release(u,targets[0],True)
                    else:
                        self.release(u,targets[0],True,e.get('flight_wait',0))
                    maximum=u['p']['max_hp']*(.5 if u['revived'] and not self.baseline else 1)
                    self.hurt(u,.6*maximum,'true','stop')
            self.active[k]=self.f
            if self.reset_on_end and k=='horn':
                u['next']=self.f+int(self.clips[self.ids[k]]['Skill_2_End'][0])
        self.record('skill' if begin else 'stop',name=k,ammo=u['ammo'])
    def hurt(self,u,atk,kind,source):
        if u['hp']<=0:return
        k=u['key'];p=u['p']
        scale=1
        if u['revived']:scale+=.21
        u['hp']-=damage(atk,kind,p['def']*scale,p['magic_resistance'])
        self.record('damage',source=source,target=u['name'],hp=u['hp'])
        if u['hp']<=0:
            if k=='horn' and not u['revived']:
                u.update(revived=True,hp=p['max_hp']/2)
                self.record('revive',name=u['name'])
                return
            del self.units[u['name']]
            if k=='soul1':self.stacks=min(5,self.stacks+1)
            self.record('death',name=u['name'])
    def move(self):
        free={n:u['p']['block_cnt'] for n,u in self.units.items() if self.f>=u['stun']}
        for e in self.enemies.values():
            n=e['block']
            if n in free:free[n]-=1
            else:
                e['block']=None
                e['previous']=None
        for i,e in list(self.enemies.items()):
            if e['block'] or self.f<e.get('recover',0):continue
            for n,left in free.items():
                center=self.units[n]['pos']
                # Empirical interception distances, not the trigger collider.
                heavy='Attack_NoPre' in self.clips[e['key']] or (self.contact_model and e['p']['skills'])
                contact=self.heavy_contact if heavy or self.uniform_contact else .5
                # Test direct contact when the enemy already overlaps the
                # blocker's tile, or when the blocker is in a windup.
                direct=(self.overlap_contact and dist(e['pos'],center)<=.5) or (
                    self.wind_contact and self.units[n]['wind'] is not None)
                if self.block_poll and not direct and self.units[n]['placed']<self.f:
                    # An idle blocker may poll for contact on its own search tick.
                    # A busy actor still blocks between attacks on the world clock.
                    unit=self.units[n]
                    if self.idle_contact and unit.get('idle_poll'):
                        if self.f<unit['next']:continue
                    elif (self.f-1)%self.scan_period:continue
                    # Compare midpoint with the last tick before the next scan.
                    span=self.scan_period-1 if self.poll_window else self.scan_period/2
                    contact+=e.get('velocity',0)*span
                if left>0 and dist(e['pos'],center)<=contact+1e-8:
                    # Separate on an occupied lane as capacity becomes free.
                    # A newly deployed unit intercepts at the current position.
                    if not self.baseline and not (self.contact_model and self.units[n]['placed']==self.f):
                        dest=e['path'][0]
                        delta=tuple(b-a for a,b in zip(e['pos'],dest))
                        length=dist(dest,e['pos'])
                        if length and (center[0]==dest[0] or center[1]==dest[1]):
                            edge=tuple(c-.5*d/length for c,d in zip(center,delta))
                            diff=dist(edge,dest)-length
                            if diff>0:
                                e['remaining']+=diff
                                e['pos']=edge
                    e['block']=n;free[n]-=1
                    if self.contact_wait or self.defer_block_target:e['joined']=self.f
                    self.record('block',id=i,name=n,pos=e['pos'])
                    break
            if e['block']:continue
            d=self.options['moveMultiplier']*e['p']['moveSpeed']/HZ
            if self.acceleration:
                e['velocity']=d=min(d,e.get('velocity',0)+self.acceleration/(HZ*HZ))
            while e['path'] and d>0:
                end=e['path'][0];size=dist(end,e['pos'])
                e['remaining']-=min(size,d)
                if size<=d+1e-9:
                    d-=size;e['pos']=tuple(e['path'].pop(0))
                else:
                    e['pos']=tuple(a+(b-a)*d/size for a,b in zip(e['pos'],end));break
            if not e['path']:
                del self.enemies[i];self.leaks+=1
                self.record('leak',id=i)
    def prior_sample(self,e):
        history=e['recent']
        if not self.shared_scan:return history[0]
        # Previous completed world scan, before movement, matching rank_poll.
        # Until there is enough history, use the first position after birth.
        age=self.scan_period+(self.f-1)%self.scan_period
        return history[-min(len(history),age)]

    def acquire(self,u,stable=False):
        def own_block(e):
            # Movement can stop before the blocker sees its new target.
            # Preserve regular range checks and existing projectile locks.
            return e['block']==u['name'] and not (
                self.defer_block_target and e.get('joined')==self.f)
        def valid(e):
            if own_block(e):return True
            x,y=e['pos']
            reach=.5+self.radii[e['key']]
            if self.summon_scan and u['key']=='soul1':
                reach=.5+self.summon_margin
            def inside(x,y):
                return any(abs(x-i)<=reach and abs(y-j)<=reach for i,j in u['area'])
            if self.snapshot_range and stable and self.horn_cycle and u['key']=='horn':
                # Read one completed scan for both entry and exit. Decimal
                # motion increments can drift across an inclusive tile edge.
                age=self.f-e['born']
                if age<self.horn_birth[int(self.active_skill('horn'))] or not e['recent']:return False
                px,py=self.prior_sample(e)
                return any(max(abs(px-i),abs(py-j))<=reach+1e-9 for i,j in u['area'])
            if not inside(x,y):return False
            if self.ling_cycle and u['key']=='ling':
                # Same previous-poll position as Horn for walking targets.
                # Already in range at spawn can be selected on the first tick.
                return not e['recent'] or inside(*self.prior_sample(e))
            if not stable:return True
            if self.horn_cycle and u['key']=='horn':
                # Compare current position to a sample one scan period back.
                # Born in range has no earlier sample. The visibility lag is
                # inferred from this replay and is configurable for testing.
                age=self.f-e['born']
                if age<self.horn_birth[int(self.active_skill('horn'))]:return False
                return bool(e['recent']) and inside(*self.prior_sample(e))
            return 'previous_pos' in e and inside(*e['previous_pos'])
        rank='rank_distance' if self.rank_poll and u['key']=='horn' else 'remaining'
        return sorted((e for e in self.enemies.values() if valid(e)),
                      key=lambda e:(not own_block(e),e.get(rank,e['remaining']),e['id']))
    def power(self,u):
        k=u['key'];base=u['p']['atk']
        if k in ('horn','baslin'):return base*(1.31 if 'horn' in self.units else 1)
        return base*(1+.5*self.active_skill('ling')+(.03*self.stacks if k=='ling' else 0))
    def hit_enemy(self,e,value,source):
        e['hp']-=value
        self.record('hit',source=source,target=e['id'],amount=value,hp=e['hp'])
        if e['hp']<=0:
            del self.enemies[e['id']];self.dead+=1
            self.record('kill',id=e['id'],source=source,count=self.dead)
    def project_height(self,x,y,height):
        # Hypothesis: local up has a component toward decreasing board rows.
        # This changes endpoints only. Actor coordinates and splash stay planar.
        return x,y-height*self.height_planar,height*self.height_vertical

    def shot_point(self,actor,launch=False):
        if not self.motion:return tuple(actor['pos'])
        height=self.points['contacts'][actor['key']][1]*self.scale
        # Test guidance against the movement snapshot. Damage, splash and
        # lock selection still use the live target. Detached targets must
        # stay at their last known position rather than rewind forever.
        pos=actor['pos']
        if self.pre_move_tracking and not launch and actor.get('_guide_frame')==self.f:
            pos=actor['previous_pos']
        return self.project_height(*pos,height)

    def flight_step(self):
        # Keep the last known position in the flight queue only. A dead
        # target cannot be re-acquired or receive damage during impact.
        if not self.motion or not self.flights:
            return super().flight_step()
        active=self.enemies
        for _,_,_,(_,_,p,_,targets) in self.flights:
            e=targets[0]
            if p.get('persist') and e['id'] not in active:
                if self.enemies is active:self.enemies=active.copy()
                self.enemies[e['id']]=e
        try:super().flight_step()
        finally:self.enemies=active

    def attack_phase(self,key,full):
        # Only the source ATK is sampled again, not skill multipliers or ammo.
        if key=='horn' and full:return 'release'
        if key=='ling' and not self.ling_on_impact:return 'release'
        return 'impact'

    def impact(self,u,p,atk,target):
        if target['id'] not in self.enemies:
            if not p.get('persist'):return
            # Adjacent HP drops on explosions after the original target dies.
            self.record('ground_impact',name=u['name'],target=target['id'],pos=target['pos'])
            if not self.ground_splash:return
        else:self.record('impact',name=u['name'],target=target['id'],pos=target['pos'])
        release_atk=atk
        phase=p.get('attack_phase','release')
        if phase=='impact':
            if self.units.get(u['name']) is u:
                atk=self.power(u)
            else:
                # No live source: never borrow ATK from another deployment.
                phase='release_fallback'
        if self.trace_motion:
            self.record('power_sample',name=u['name'],target=target['id'],
                        phase=phase,release_atk=release_atk,applied_atk=atk,
                        volley=p.get('volley',False))
        victims=[target] if not p['radius'] else [e for e in self.enemies.values() if dist(e['pos'],target['pos'])<=p['radius']]
        if self.trace_motion and p.get('volley'):
            self.record('blast',name=u['name'],target=target['id'],pos=target['pos'],radius=p['radius'],
                candidates=[(e['id'],e['pos'],p['radius']-dist(e['pos'],target['pos'])) for e in self.enemies.values()])
        for e in victims:
            power=atk*(1.1 if u['key']=='horn' and e['block'] else 1)
            self.hit_enemy(e,sum(damage(power*m,kind,e['p']['def'],e['p']['magicResistance']) for kind,m in p['hits']),u['name'])
    def volley_point(self,u):
        return self.facing_point(u,self.volley_offset,self.volley_lateral)

    @staticmethod
    def facing_point(u,forward,left=0.):
        # Local forward/left coordinates in the plane of the map. Row grows down.
        dx,dy={'right':(1,0),'left':(-1,0),'up':(0,-1),'down':(0,1)}[u['face']]
        x,y=u['pos']
        return (x+dx*forward+dy*left,
                y+dy*forward-dx*left)

    def release(self,u,e,full=False,flight_wait=0):
        k=u['key'];ranged=k=='horn' and e['block']!=u['name']
        s2=k=='horn' and self.active_skill(k)
        hits=[('arts' if k=='ling' or (k=='soul1' and self.active_skill('ling')) else 'physical',2.4 if s2 else 1)]
        if s2 and u['ammo']<=5:hits.append(('arts',.60))
        # Resolve simultaneous rounds against one snapshot of the splash area.
        rounds=u['ammo'] if full and not self.baseline else 1
        profile=dict(hits=hits*rounds,radius=self.splash if ranged or s2 else 0,volley=full,
                     attack_phase=self.attack_phase(k,full))
        atk=self.power(u)
        self.record('launch',name=u['name'],target=e['id'],pos=e['pos'],full=full,rounds=rounds)
        if ranged or k=='ling':
            suffix=('_s2_full' if full else '_s2' if s2 else '')
            speed=self.speed['projectile_chr_'+k+suffix+'_logic']
            origin=u['pos']
            if ranged and full and self.volley_lateral is not None:
                profile['persist']=self.motion
                origin=self.volley_point(u)
            elif ranged:
                profile['persist']=self.motion
                length=dist(origin,e['pos'])
                if length:
                    # Effective distance for ordinary rounds. Whether the last
                    # 0.1 tile comes from collision or the muzzle is unresolved.
                    offset=self.volley_offset if full else self.horn_offset
                    if s2 and not full and self.s2_offset is not None:
                        offset=self.s2_offset
                    elif self.s2_local and s2 and not full:
                        offset=self.points['muzzles'][self.ids[k]]['Skill_2_B_Loop'][0]*self.scale
                    if self.contact_offset and not full:offset+=self.radii[e['key']]
                    if not full and (self.horn_forward_height is not None or (s2 and self.s2_forward)):
                        origin=self.facing_point(u,offset)
                    else:
                        scale=min(1,offset/length)
                        origin=tuple(x+(y-x)*scale for x,y in zip(origin,e['pos']))
            if self.motion:
                # Both ranged operators face right in this CE-6 plan. Height
                # is the third coordinate. Horn XY uses a visual estimate.
                clip='Attack' if k=='ling' else 'Skill_2_B_Loop' if s2 else 'Attack_B'
                local=self.points['muzzles'][self.ids[k]][clip]
                dx=local[0]*self.scale if k=='ling' else 0
                # Optional common effective release height for single rounds.
                # Full volleys and other operators retain their Spine point.
                height=local[1]*self.scale
                if ranged and not full and self.horn_forward_height is not None:
                    height=self.horn_forward_height
                origin=self.project_height(origin[0]+dx,origin[1],height)
            # Experimental manual input latency. Never shift damage after resolution.
            self.flights.append(((self.f+1+flight_wait)/HZ,origin,speed,(self.t,u,profile,atk,[e])))
        else:self.impact(u,profile,atk,e)
        if s2 and not full:
            u['ammo']-=1
            if not u['ammo']:
                self.active[k]=self.f
                if self.reset_on_empty:
                    # Natural expiry finishes the current loop before Skill_2_End.
                    # The last projectile retains its release-time profile.
                    finish=self.f+u['post']
                    u['next']=finish+int(self.clips[self.ids[k]]['Skill_2_End'][0])
                    self.record('empty',name=k,finish=finish,ready=u['next'])
    def defer_retry(self,key):
        # Hypothesis about actor update order. No attack interval is charged.
        if self.same_tick_operators and key!='soul1':return False
        return (self.retry_next_tick and key=='soul1') or (self.ling_cycle and key=='ling')
    def failed_lock(self,a):
        # No attack cooldown. A replacement can be selected at the first retry.
        # Experimental: if a range-only lock is lost and the retry is empty,
        # restart the idle search clock after that update.
        a['next']=self.f
        if self.reset_idle_scan and a['key']=='soul1':
            a['reset_if_empty']=a.pop('range_lock',False)
        return self.defer_retry(a['key'])

    def actor(self,a,enemy):
        key=a['key'];p=a['p']
        if not enemy and self.f<a['stun']:return
        if not enemy and a['stun'] and self.f==a['stun']:
            self.record('stun_end',name=a['name'])
        # Check locked targets every update, including the windup. Losing the
        # last one is a failed shot, not a stun. Do not touch queued flights.
        if (self.cancel_on_loss and not enemy and a['wind']
                and not any(i in self.enemies for i in a['wind'][1])):
            scheduled,targets=a['wind']
            self.record('launch_failed',name=a['name'],reason='lost_target',
                        targets=targets,scheduled=scheduled)
            a['wind']=None
            if self.failed_lock(a):return

        if a['wind'] and self.f>=a['wind'][0]:
            _,targets=a['wind'];a['wind']=None
            if enemy:
                u=self.units.get(targets[0])
                if u and a['block']==u['name']:
                    self.hurt(u,p['atk'],'physical',a['id']);a['attacks']+=1
                    if not self.baseline and u['hp']<=0:
                        clips=self.clips[key]
                        end=clips.get('Attack_End',[0])[0]
                        a['recover']=self.f+a['post']+int(end)
                        if self.contact_model and end:a['recover']=max(a['recover'],a['next'])
                    self.stun_hit(a,u)
                else:a['next']=self.f
            else:
                remaining=[self.enemies[i] for i in targets if i in self.enemies]
                if not remaining:
                    self.record('launch_failed',name=a['name'])
                    defer=self.failed_lock(a)
                    # Reset cooldown immediately. Resolve a failed attack only
                    # once per actor tick, then allow a fresh target next tick.
                    if defer:
                        return
                for e in remaining:self.release(a,e)
        if self.f<a['next'] or a['wind']:return
        if enemy:
            if a['block'] not in self.units:return
            targets=[a['block']];clip='Attack';id=key;interval=p['baseAttackTime']
            if not self.baseline and a.get('previous')==a['block'] and 'Attack_NoPre' in self.clips[id]:
                clip='Attack_NoPre'
            a['previous']=a['block']
        else:
            scan=self.tracking and key=='horn'
            melee_scan=self.summon_scan and key=='soul1'
            candidates=self.acquire(a,stable=scan or melee_scan)
            if self.idle_contact:
                a['idle_poll']=not candidates and (scan or melee_scan or (self.ling_cycle and key=='ling'))
            restart=self.reset_idle_scan and melee_scan and a.pop('reset_if_empty',False)
            if not candidates:
                if melee_scan:
                    a['next']=self.f+self.summon_period+int(restart)
                if scan or (self.ling_cycle and key=='ling'):
                    a['next']=self.f+self.scan_period
                    a['searching']=True
                return
            targets=[x['id'] for x in candidates[:p['block_cnt'] if key=='soul1' else 1]]
            if self.reset_idle_scan and melee_scan:
                a['range_lock']=all(self.enemies[i]['block']!=a['name'] for i in targets)
            id=self.ids[key];interval=p['base_attack_time']/(1.21 if a['revived'] else 1)
            clip='Attack'
            if key in ('ling','soul1') and self.active_skill('ling'):interval/=1.5
            if key=='horn':
                mode='A' if candidates[0]['block']==a['name'] else 'B'
                clip='Skill_2_'+mode+'_Loop' if self.active_skill(key) else 'Attack_'+mode
        duration,events=self.clips[id][clip]
        # Experimental delay only on first acquisition after idle. Keep
        # the Spine attack event and repeat period independent of this wait.
        wait=0
        if key=='soul1' and not self.summon_scan and a['next']<self.f and not candidates[0]['block']:
            wait=self.acquisition
        if key=='horn' and self.tracking:
            wait=self.scan_delay if a.pop('searching',False) else 0
        elif key=='horn' and a['next']<self.f:
            wait=self.horn_wait
        if key=='ling' and (a.pop('searching',False) if self.ling_cycle else a['next']<self.f):
            wait=self.ling_wait
        stance=self.contact_model and enemy and 'Attack_NoPre' in self.clips[id]
        if stance and clip=='Attack':
            wait=self.stance_wait
            # Hypothesis: a newly placed blocker becomes actionable next tick.
            if self.tracking and self.units[a['block']]['placed']==self.f:
                wait+=1
        if enemy and not stance and self.contact_wait and a.get('joined')==self.f:
            # Only delay immediate acquisition, never subsequent attacks.
            wait+=1
        at,end=self.clip_times((self.f+wait)/HZ,interval,(events[0]/HZ,duration/HZ))
        compressed=self.summon_compression and key=='soul1' and interval*HZ<duration
        if compressed:
            # Spine clip fills the entire cycle. Test nearest-frame event
            # sampling on the accelerated clip only, independently of cooldown.
            event_frame=max(1,round(events[0]*interval*HZ/duration))
            at=(self.f+wait+event_frame)/HZ
        a['post']=tick(end)-tick(at)
        a['wind']=(tick(at),targets)
        # S1 summon: 37.5 nominal frames, observed successive flashes 39F apart.
        round_up=(key=='soul1' and not self.baseline) or (key=='horn' and self.motion)
        cycle=ceil(interval*HZ-1e-6) if round_up else int(interval*HZ+1e-6)
        # Ling's clip fills the entire cycle (48F normally, 32F on S1).
        # Attack_NoPre follows the 60F stance cycle. The initial event
        # is 12F later in its clip, making the first two hits 48F apart.
        extra=0 if stance or compressed or (self.motion and key=='ling') else self.extra
        a['next']=self.f+wait+cycle+extra
        self.record('attack',source=a.get('name',a.get('id')),targets=targets,start=self.f+wait,launch=tick(at),end=tick(end),clip=clip)
    def run_frames(self,limit=7200):
        for self.f in range(limit+1):
            self.t=self.f/HZ
            if self.f and self.f%tick(self.options['costIncreaseTime'])==0:
                self.dp=min(self.dp+1,self.options['maxCost']);self.record('income',dp=self.dp)
            if self.tracking:
                for e in self.enemies.values():
                    if self.rank_poll:
                        e['rank_distance']=e.get('sample_distance',e['remaining'])
                        if (self.f-1)%self.scan_period==0:e['sample_distance']=e['remaining']
                    e['previous_pos']=e['pos']
                    if self.pre_move_tracking:e['_guide_frame']=self.f
                    if self.horn_cycle or self.ling_cycle:
                        e['recent']=(e['recent']+(e['pos'],))[-self.history_length:]
            for op,a in self.actions.get(self.f,[]):
                if op=='spawn':self.spawn(a)
                elif op=='deploy':self.deploy(a)
                elif op=='withdraw':
                    name=a['key']+'@'+str(tuple(a['pos']))
                    if name not in self.units:self.record('invalid',key=name,reason='absent')
                    else:
                        self.units.pop(name)
                        if self.motion:
                            for e in self.enemies.values():
                                if e['block']==name:
                                    end=self.clips[e['key']].get('Attack_End',[0])[0]
                                    e['recover']=self.f+int(end)
                                    if self.contact_model and end:e['recover']=max(e['recover'],e['next'])
                        self.stacks=min(5,self.stacks+1)
                        self.record('withdraw',name=name)
                else:self.skill(a,op=='start')
            self.move()
            self.flight_step()
            for _,u,p,atk,targets in self.pending:self.impact(u,p,atk,targets[0])
            self.pending.clear()
            for u in list(self.units.values()):self.actor(u,False)
            for e in list(self.enemies.values()):self.actor(e,True)
            if self.leaks>=self.options['maxLifePoint'] or self.dead+self.leaks==len(self.data['spawns']):break
        return dict(frame=self.f,kills=self.dead,leaks=self.leaks,dp=self.dp,log=self.log)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('output',nargs='?')
    parser.add_argument('--legacy',action='store_true')
    parser.add_argument('--wind-contact',action='store_true',help='diagnostic only')
    args=parser.parse_args()
    result=(CE if args.legacy else CE.current)(wind_contact=args.wind_contact).run_frames()
    print({k:v for k,v in result.items() if k!='log'})
    if args.output:Path(args.output).write_text(json.dumps(result,ensure_ascii=False),'utf8')

