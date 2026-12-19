from joint import *
if __name__=='__main__':
    tasks=list(product([50],('world','instant'),('air39','regular39'),[50002,*SEEDS]))+list(product(S,['world'],('air39','regular39'),[0]))
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(one,tasks))
    r6.save(OUT/'joint_windup.json',rows,True)
    print(Counter((x['mode'],x['profile'],x['result']) for x in rows if x['k']==50))
