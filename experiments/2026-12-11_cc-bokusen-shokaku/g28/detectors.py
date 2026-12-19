"""Post-seal addendum. Reusable with either historic stage class."""
def detectors(base):
    from battle_stage import WRITER, THIEF, cell, EPS
    class Detectors(base):
        write_windup=0.
        write_recovery=0.

        def __init__(self, options=None):
            super().__init__(options)
            # Stage initial condition, not a transition. D02 f350, right-hand barred Camp.
            if not any(tuple(g['pos'])==(9,2) for g in (options or {}).get('glyphs',())):
                self.glyphs[9,2]='Camp'

        def _enter(self,e,p,now):
            if e['name']!=WRITER:
                super()._enter(e,p,now)

        def move(self,e,t,dt,factor):
            if e['name'] not in (WRITER,THIEF):
                return super().move(e,t,dt,factor)
            now=t-dt
            while now < t-EPS:
                if '_write_end' in e:
                    end=min(t,e['_write_end'])
                    if end>now:
                        self._advance(e,end,now,0.)
                        now=end
                    if now+EPS<e['_write_end']:
                        return False
                    del e['_write_end']
                    self._log(now,'write_end',id=e['id'],pos=e['pos'])
                    continue
                if e.get('_writing'):
                    p,due=e['_writing']
                    if e.get('stun',0)>now+EPS or e['hidden']:
                        del e['_writing']
                        self._log(now,'write_cancel',id=e['id'],pos=p)
                        continue
                    # Movement is locked during the cast. A checkpoint timer
                    # that was already running still counts down.
                    end=min(t,due)
                    self._advance(e,end,now,0.)
                    now=end
                    if now+EPS<due:
                        return False
                    del e['_writing']
                    if self.glyphs.get(p)=='Empty' and p not in self.walls and cell(e['pos'])==p:
                        self.glyphs[p]='Camp'
                        e['_written']=True
                        self._log(now,'write',pos=p,id=e['id'],glyph='Camp')
                        if self.write_recovery:
                            e['_write_end']=due+self.write_recovery
                    else:
                        self._log(now,'write_cancel',id=e['id'],pos=p)
                    continue
                if e['stealing']:
                    due=e['_theft']+self.cfg['thief_delay']
                    end=e['_theft']+self.cfg['thief_duration']
                    if now+EPS<due<=t+EPS:
                        self._advance(e,due,now,factor)
                        now=due
                        continue
                    at=min(t,end)
                    self._advance(e,at,now,factor)
                    now=at
                    if now+EPS>=end:
                        self._log(end,'theft_end',id=e['id'],success=e['stolen'],
                                  multiplier=self.cfg['thief_speed'] if e['stolen'] else 1)
                        e['_scan']=end
                    continue
                if e.get('_written') or e['stolen']:
                    return self._advance(e,t,now,factor)
                at=max(now,e['_scan'])
                if at>t+EPS:
                    return self._advance(e,t,now,factor)
                if at>now+EPS and self._advance(e,at,now,factor):
                    return True
                now=at
                p=cell(e['pos'])
                if e['name']==WRITER:
                    if not e['hidden'] and self.glyphs.get(p)=='Empty' and p not in self.walls:
                        if self.write_windup and e.get('stun',0)<=now+EPS:
                            due=now+self.write_windup
                            e['_writing']=(p,due)
                            self._log(now,'write_start',pos=p,id=e['id'],due=due)
                        elif not self.write_windup:
                            self.glyphs[p]='Camp'
                            e['_written']=True
                            self._log(now,'write',pos=p,id=e['id'],glyph='Camp')
                    e['_scan']=at+1
                elif self.glyphs.get(p)=='Occupied':
                    e['_scan']=at+1
                else:
                    self._scan(e,at)
                    if e['stealing']:
                        self._log(now,'theft_start',pos=p,id=e['id'],glyph=self.glyphs[p])
            return False
    return Detectors
