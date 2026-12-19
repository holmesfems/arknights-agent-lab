"""S hypothesis. Reserve initially vacant glyphs in coordinate order for tied hops."""
from copy import copy,deepcopy
import shoal
from battle_stage import Stage
class BatchStage(Stage):
    def _hop(self,e):
        origin=e['pos']
        key=(e['_hop'],origin)
        if not hasattr(self,'pending'):
            self.pending={}
        if key not in self.pending:
            peers=sorted(p for p,v in self.swimmers.items() if abs(v['_hop']-key[0])<1e-8)
            if len(peers)<2:
                return super()._hop(e)
            self._log(key[0],'batch',starts=peers)
            probe=copy(self)
            probe.glyphs=self.glyphs.copy()
            probe.swimmers=self.swimmers.copy()
            probe.events,probe.choices=[],[]
            blocked=set(peers)
            for p in peers:
                v=deepcopy(self.swimmers[p])
                self.pending[v['_hop'],p]=blocked-{p}
                probe.sealed=self.sealed|(blocked-{p})
                Stage._hop(probe,v)
                if v['hidden']:blocked.add(v['pos'])
        old=self.sealed
        self.sealed=old|self.pending.pop(key)
        try:
            super()._hop(e)
        finally:
            self.sealed=old

if __name__=='__main__':
    import sys,json
    from pathlib import Path
    folder=Path(__file__).resolve().parent
    sys.path.insert(0,str(folder/'eval'))
    from assess import PANELS,plan_for
    rows={}
    for group,path in PANELS.items():
        for name,base in json.loads((folder/'eval'/f'R_{group}.json').read_text('utf8'))['trials'].items():
            plan=plan_for(path,name)
            shoal.engine.Stage=BatchStage
            s=shoal.simulate(plan,180,True)
            assert s['metrics'],s['errors']
            row=rows[name]={'batches':[x for x in s['stage_events'] if x['op']=='batch']}
            if row['batches']:
                for k,cls in [('S',BatchStage),('R',Stage)]:
                    shoal.engine.Stage=cls
                    r=shoal.simulate(plan,180,True)
                    row[k]=[shoal.simulate(plan,base['end'])['valid'],r['metrics']['defense'],r['metrics']['kills']]
    print(len(rows),[v for v in rows.values() if v['batches']][:2])
    (folder/'batches.json').write_text(json.dumps(rows,indent=2),'utf8')
