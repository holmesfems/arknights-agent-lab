"""Q / F. Compare finite path penalty against P's hard exclusions. No position exceptions."""
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import prts_model as p
from battle_stage import TILES,ground_path,cell,EPS
spec=spec_from_file_location('shoal_engine',Path(__file__).with_name('battle.py'))
engine=module_from_spec(spec)
spec.loader.exec_module(engine)
engine.dist=p.engine.dist
engine.MODEL.update(p.engine.MODEL)

class Shoal(p.engine.Stage):
    def __init__(self,options=None):
        opts=dict(options or {})
        self.emergency=opts.pop('fortune_exit',False)
        self.max_cost=opts.pop('max_swim_cost',1999)
        if type(self.emergency)!=bool or type(self.max_cost)!=int or self.max_cost<1:
            raise ValueError('swim policy')
        super().__init__(opts)

    def _advance(self,e,t,now,factor):
        if not e.get('stealing'):
            return super()._advance(e,t,now,factor)
        # detectors.move splits the interval at both boundaries. Test the
        # glyph once, even when the attempt fails and a writer returns later.
        due=e['_theft']+self.cfg['thief_delay']
        if now+EPS < due <= t+EPS:
            q=cell(e['pos'])
            if self.glyphs.get(q) not in (None,'Empty','Occupied','Fish'):
                self._erase(q,due)
                e['_taken']=True
                self._log(due,'steal',pos=q,id=e['id'])
        if t+EPS >= e['_theft']+self.cfg['thief_duration']:
            e.update(stealing=False,stolen=e['_taken'])
        return False

    def _hop(self,e):
        now,origin=e['_hop'],e['pos']
        # Complete arrived MOVE nodes only. Preserve intervening waits.
        while e['_steps'] and e['_steps'][0][0]=='MOVE' and tuple(e['_steps'][0][1])==origin:
            e['_steps'].pop(0)
        goal=next((tuple(q) for k,q in e['_steps'] if k=='MOVE'),None)
        if goal is None:
            self._surface(e,origin,now,False)
            return
        high=self.walls|{q for q,g in self.glyphs.items() if g not in ('Empty','Fish')}
        ranked,forced,occupied,rejected=[],[],[],[]
        x,y=origin
        for order,q in enumerate(((x-1,y),(x+1,y),(x,y+1),(x,y-1))):
            tile=TILES.get(q,{})
            glyph=self.glyphs.get(q)
            if q in self.walls or q in self.sealed or tile.get('passableMask')!='ALL' or tile.get('heightType')!='LOWLAND' or tile.get('tileKey') in ('tile_fence','tile_fence_bound','tile_hole','tile_forbidden'):
                rejected.append((q,'terrain'))
                continue
            if glyph=='Fish':
                occupied.append(q)
                continue
            if glyph not in (None,'Empty','Fortune'):
                rejected.append((q,glyph))
                continue
            route=ground_path(q,goal,high)
            weight=sum(1000 if v in high else 1 for v in route[1:])
            if not route or weight>self.max_cost:
                rejected.append((q,'path',weight))
                continue
            (forced if glyph=='Fortune' else ranked).append((weight,glyph is None,order,q))
        # Speculative branch only. Also show the ordinary road(s) it would displace.
        rescue=self.emergency and occupied and forced and not any(not a[1] for a in ranked)
        choices=sorted(forced if rescue else ranked)
        self.choices.append(dict(t=now,id=e['id'],origin=origin,goal=goal,
            occupied=occupied,ranked=choices,ordinary=sorted(ranked),fortune=forced,
            rejected=rejected,rule='F' if rescue else 'Q'))
        e['_hop']+=self.cfg['swim_seconds']
        if not choices:
            self._log(now,'swim_wait',id=e['id'],pos=origin)
            return
        q=choices[0][-1]
        if self.glyphs.get(q)!='Empty':
            self._surface(e,q,now,False)
            return
        self.glyphs[origin]='Empty'
        self.swimmers.pop(origin)
        self.glyphs[q]='Fish'
        self.swimmers[q]=e
        e.update(pos=q,_last=q)
        self._reroute(e)
        self._log(now,'swim',id=e['id'],pos=q)

engine.Stage=Shoal
def __getattr__(name):return getattr(engine,name)
simulate,Battle,load=engine.simulate,engine.Battle,engine.load
if __name__=='__main__':raise SystemExit(engine.main())
