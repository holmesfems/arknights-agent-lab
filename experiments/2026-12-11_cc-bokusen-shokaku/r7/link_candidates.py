"""Compare occupied neighbours on the same talent decision state."""
from link_study import Model,r6,OUT,direction,labels,Counter

class Candidates(Model):
    def choose_talent(self,pos,check):
        x,y=pos
        taken=self.reserved()
        es=list(self.visible())
        opts={}
        for k,q in zip('URDL',[(x,y-1),(x+1,y),(x,y+1),(x-1,y)]):
            if q not in r6.TILES or q in taken or not (0<=q[0]<=9 and q[1]>=0):continue
            on=[dict(enemy=e['name'],pos=e['pos'],remaining=e['remaining']) for e in es if r6.cell(e['pos'])==q]
            if on:opts[k]=dict(on=on,center=min(r6.dist(q,e['pos']) for e in es),
                               hand=min(r6.dist((x,y),e['pos']) for e in on))
        check['candidates']=opts
        return super().choose_talent(pos,check)

def audit(p,truth):
    b=Candidates(p)
    b.cfg['stone_nearest']=False
    b.run(140)
    out=[]
    for j,row in enumerate(b.checks,1):
        if not row['ok'] or j not in truth:continue
        opts=row['candidates']
        scores=dict(order=direction(row))
        if opts:
            for k in ['center','hand']:scores[k]=min(opts,key=lambda s:opts[s][k])
            scores['progress']=min(opts,key=lambda s:min(o['remaining'] for o in opts[s]['on']))
        out.append(dict(index=j,t=row['t'],decision=row.get('generated'),q=row['q'],real=truth[j],options=opts,pred=scores))
    return out

if __name__=='__main__':
    observed={p.stem:audit(r6.read(p),dict(enumerate(labels(p.stem),1))) for p in sorted((OUT/'observed').glob('G3A??.json'))}
    early={p.stem:audit(r6.read(p),{5 if p.stem=='G3A02' else 9:'U'}) for p in sorted((r6.HERE/'inputs').glob('G3A??.json')) if int(p.stem[-2:]) in [2,*range(5,14)]}
    for table in [observed,early]:
        allrows=sum(table.values(),[])
        multi=[r for r in allrows if len(r['options'])>1]
        print(len(table),Counter(len(r['options']) for r in allrows),Counter((''.join(r['options']),r['real']) for r in multi))
        print({k:sum(r['pred'][k]==r['real'] for r in multi) for k in ['order','center','hand','progress']})
    print([(r['index'],list(r['options']),r['pred'])for r in observed['G3A18']])
    r6.save(OUT/'link_candidates_7f.json',dict(observed=observed,early=early),True)

