from raw117 import *
def sample(seed):
    b=replay(seed,N,('dp','late'))
    return [seed]+report(b)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(sample,range(3400,3496)))
    (HERE/'sample117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter(r[3] for r in data),[sum(x[1]>t for x in data) for t in (160,180,210,230,260,290,320)], [x for x in data if x[3]=='VICTORY'])
