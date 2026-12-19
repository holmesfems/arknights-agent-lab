"""R7 SilverAsh S3. Ground-only is the roster's existing targeting rule."""
from math import hypot
from battle import ASH,near,position,require

DIRECTIONS={'right':(1,0),'left':(-1,0),'down':(0,1),'up':(0,-1)}

def segment_hits(a,b,p,radius):
    dx,dy=b[0]-a[0],b[1]-a[1]
    x,y=p[0]-a[0],p[1]-a[1]
    length2=dx*dx+dy*dy
    t=min(1,max(0,(dx*x+dy*y)/length2)) if length2 else 0
    return (x-t*dx)**2+(y-t*dy)**2<=radius**2+1e-9

class SilverAsh:
    def _ash_active(self):
        u=self.units.get(ASH)
        return u if self.ash_line and u and u['active'] and self.load[ASH]==3 else None

    def cast(self,u):
        super().cast(u)
        if self._ash_active() is u:
            # Save the skill's actual vulnerability, then suppress the inherited area aura.
            self.ash_casts+=1
            u.update(line_fragile=u['p']['fragile'],p=dict(u['p'],fragile=0),
                     partner=None,partner_used=False,eye_used=False)

    def create(self,n,pos,facing,base,price=0,token=False):
        u=super().create(n,pos,facing,base,price,token)
        ash=self._ash_active()
        if ash and not token and u is not ash and (not ash['partner_used'] or
                self.ash_casts>1 and not self._partner(ash)):
            self._link_ash(ash,u)
        return u

    def _partner(self,ash):
        pair=ash['partner']
        if pair:
            u=self.units.get(pair[0])
            if u and u['order']==pair[1]:
                return u

    def _link_ash(self,ash,u):
        ash.update(partner=(u['name'],u['order']),partner_used=True,partner_next=self.t)
        self.record('ash_link',name=u['name'],pos=u['pos'])

    def action(self,a):
        if a.get('op')!='device' or a.get('value')!='SnowEye':
            return super().action(a)
        ash=self._ash_active()
        require(ash and not ash['eye_used'],'eye unavailable')
        q=position(a['pos'])
        target=next((u for u in self.units.values() if u['pos']==q and not u['token']),None)
        require(target and target is not ash and target is not self._partner(ash),'eye target')
        require(a.get('cost',19)==19,'eye cost')
        self.dp=min(99,self.pay(19,a)+19)
        ash['eye_used']=True
        self._link_ash(ash,target)
        self.record('device',value='SnowEye',pos=q,dp=self.dp)

    def attack(self,u):
        if u['name']!=ASH or not self._ash_active():
            return super().attack(u)
        if self.t>=u['stun']:
            self._aim_line(u,u,'next')
        partner=self._partner(u)
        if partner:
            self._aim_line(u,partner,'partner_next')

    def _aim_line(self,ash,origin,key):
        if self.t+1e-8<ash[key]:
            return
        targets=[e for e in self.visible() if (not e['air'] or ash['p']['air'])
                 and (e['block']==origin['name'] or self.in_range(e,origin))]
        if not targets:
            return
        target=min(targets,key=lambda e:(e['block']!=origin['name'],e['remaining'],e['id']))
        interval=ash['p']['interval']*ash['p']['speed']/(ash['p']['speed']+ash['speed'])
        if origin is ash:
            # Run50's outer attack wrapper applies the flag bonus to 'next'.
            self.stats[ASH]['attacks']+=1
        else:
            flag=self.units.get('サイラッハ')
            if flag and near(flag['pos'],ash['pos']):
                interval*=100/115
        launch=self.t+self.ash_windup_f/30
        ash[key]=self.t+interval
        self.ash_aims.append((launch,ash['order'],ash['start'],origin['name'],origin['order'],
                              target['id'],target['pos']))
        self.record('ash_aim',name=origin['name'],target=target['id'],launch=launch)

    def _advance_lines(self):
        ash=self._ash_active()
        queue,self.ash_aims=self.ash_aims,[]
        for item in queue:
            due,order,start,name,source,target,last=item
            if due>self.t+1e-8:
                self.ash_aims.append(item)
                continue
            if not ash or (ash['order'],ash['start'])!=(order,start):
                continue
            u=ash if name==ASH else self._partner(ash)
            if not u or u['order']!=source or (u is ash and self.t<ash['stun']):
                continue
            enemy=self.enemies.get(target)
            dest=enemy['pos'] if self.ash_track and enemy and not enemy['hidden'] and enemy['pos'] is not None else last
            pos=u['pos']
            dx,dy=dest[0]-pos[0],dest[1]-pos[1]
            length=hypot(dx,dy)
            direction=(dx/length,dy/length) if length>.1 else DIRECTIONS[u['facing']]
            self.ash_shots.append(dict(source=name,start=self.t,pos=pos,unit=direction,
                previous=pos,power=ash['atk'],fragile=ash['line_fragile'],air=ash['p']['air'],seen=set()))
            self.record('ash_launch',name=name,target=target,pos=pos,direction=direction)
        for shot in self.ash_shots[:]:
            distance=min(3.,10*(self.t-shot['start']))
            end=tuple(x+distance*d for x,d in zip(shot['pos'],shot['unit']))
            for e in self.visible():
                i=e['id']
                if i in shot['seen'] or (e['air'] and not shot['air']):
                    continue
                if not segment_hits(shot['previous'],end,e['pos'],.8+self.ash_body):
                    continue
                shot['seen'].add(i)
                e.update(ash_until=self.t+2,ash_fragile=shot['fragile'])
                self.record('ash_contact',name=shot['source'],target=i,pos=e['pos'],until=e['ash_until'])
                self.hit(ASH,e,shot['power'],'physical')
            shot['previous']=end
            if distance>=3-1e-7:
                self.ash_shots.remove(shot)

    def hit(self,n,e,atk,kind,ignore=0):
        old=e['fragile']
        if self.t<e.get('ash_until',0):
            e['fragile']=max(old,e['ash_fragile'])
            if kind=='true':
                atk*=1+e['fragile']
        try:
            return super().hit(n,e,atk,kind,ignore)
        finally:
            e['fragile']=old

