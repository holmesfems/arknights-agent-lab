from spacing3 import *
if __name__=="__main__":
    p=dict(choices())["4.145"]
    save("bridge_wide.json",p)
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(work,((tag,p,m,k,j)for tag,rng in [("paired",range(4950,5014)),("fresh",range(5050,5114))]for m in ("plus","P")for k in ("C","product")for j in rng),chunksize=3))
        stats(rows)
        save("wide.json",rows)
