"""Shared in-process patch (simulator files untouched). shoal/prts_model/inscription each load their
own copy of g275/battle.py via importlib, so the patch must go on every copy's Battle.hostile."""
import sys
HITS={'n':0}
def patch(post, who='all'):
    mods=[m for m in list(sys.modules.values()) if getattr(m,'Battle',None) is not None and hasattr(m.Battle,'hostile')]
    for name in ('shoal','prts_model','inscription'):
        m=sys.modules.get(name)
        if m is not None and getattr(m,'engine',None) is not None: mods.append(m.engine)
    done=set()
    for m in mods:
        B=m.Battle
        if id(B) in done or getattr(B,'_ps',0): continue
        done.add(id(B)); oh=B.hostile
        def hostile(self,e,oh=oh):
            armed="swing" in e and e.get("stop",0)<=self.t+1e-8; para=e.get("para",0)
            oh(self,e)
            if armed and para and "swing" not in e and (who=='all' or e['name']=='挟潮・来'):
                e["stop"]=self.t+post; HITS['n']+=1
        B.hostile=hostile; B._ps=1
    return len(done)
