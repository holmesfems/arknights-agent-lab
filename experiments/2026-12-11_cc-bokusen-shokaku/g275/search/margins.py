from spacing import *
from validate import contenders
def options():
    return {"original":contenders_ref(),"tight":adjust(19.90,5),"safe":adjust(20.10,5),"even":adjust(19.82,4),"middle":adjust(19.94,5)}
def contenders_ref():
    return finalists()["bridge"]
if __name__=="__main__":
    q=options()
    for n,p in q.items():
        if n!="original":save("spacing_"+n+".json",p)
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(work,((n,p,mode,key,j)for n,p in q.items()for mode in ("plus","P")for key in ("C","product")for j in (0,*range(4950,5014))),chunksize=4))
        stats([r for r in rows if r["shift_seed"]])
        save("spacing.json",rows)
