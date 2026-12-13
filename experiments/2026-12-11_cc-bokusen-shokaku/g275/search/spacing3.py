from spacing import *
def choices():
    for gap in (4.125,4.135,4.145,4.155):
        p=adjust(19.82,5)
        for i,e in enumerate([e for e in p["events"] if e.get("value")=="Stone" and e["t"]<44]):
            e["t"]=round(19.82+gap*min(i,3)+4.21*max(i-3,0),3)
        yield str(gap),p
if __name__=="__main__":
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(work,((n,p,"plus","product",j)for n,p in choices()for j in [0,*range(4950,5014)]),chunksize=2))
        stats(rows)
        save("spacing3.json",rows)
