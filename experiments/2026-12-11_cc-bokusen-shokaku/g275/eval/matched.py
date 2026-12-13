"""Exploratory paired intersections and onset of extra errors. No resimulation."""
from score import HERE,PANELS,ev

def stats(rows):
    return [ev.avg(abs(x[i]-y[i]) if i<2 else int(x[i]==y[i]) for x,y in rows) for i in range(3)]

def intersection(r):
    a,c=[{(k,t):(x,y) for k,rs in x['rows']['strict_prefix'].items() for t,x,y in rs} for x in r]
    same=a.keys() & c.keys()
    return dict(n=len(same),A=stats([a[k] for k in same]),C=stats([c[k] for k in same]))

def film(r):
    a,c=[{(k,e['k']):(e['obs'],e['pred']) for k,t in x['trials'].items() for e in t['movie'].get('timeline',[])
          if e['pred'] is not None} for x in r]
    keys=a.keys() & c.keys()
    return dict(n=len(keys),A=ev.avg(abs(a[k][0]-a[k][1]) for k in keys),C=ev.avg(abs(c[k][0]-c[k][1]) for k in keys))

def changes(r):
    a,c=[x['rows']['battle'] for x in r]
    out={}
    for k,l in a.items():
        events=[]
        for (t,x,y),(t2,x2,z) in zip(l,c[k],strict=True):
            assert t==t2 and x==x2
            if y[0]!=z[0]:
                events.append(dict(t=t,actual=x[0],A=y[0],C=z[0],
                                   delta=abs(z[0]-x[0])-abs(y[0]-x[0])))
        out[k]=events
    return out

if __name__=='__main__':
    book={}
    for panel in PANELS:
        r=[ev.read(HERE/(m+'_'+panel+'.json')) for m in 'AC']
        book[panel]={'common':intersection(r),'clock':film(r),'differences':changes(r)}
    ev.OUT=HERE
    ev.save('matched.json',book)
    for k,v in book['ice']['differences'].items():
        print(k[:10],sum(x['delta'] for x in v),v[:2])

