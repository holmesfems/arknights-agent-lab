from own340_sim.probe1704 import *
seeds=[r[0] for r in json.loads((OUT/'screen1704.json').read_text(encoding='utf8')) if r[1]>=248.2 and r[4]==22]
def score(d):
    return [d.t,d.leaks and d.leaks[0]['id'],d.errors and d.errors[0]['reason'],d.kills,[(x['t'],x.get('name')) for x in d.log if x['t']>248 and x['event'] in ('skill','wait','death') and x.get('name') in d.load],[(x['action']['t'],x['before']['dp'],x['after']['dp']) for x in d.actions if x['action']['t']>=248]]
def compare(i):
    c=anchor(i)
    b=fork34(c,p,248.2,adjust)
    return [i,b.kills,[(x['t'],x['id']) for x in c.log if x['event']=='kill' and x['t']>220],*[score(fork34(b,variant(t),290)) for t in [252.2,262]]]
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(3) as pool:
        rows=pool.map(compare,seeds)
    (OUT/'pairs1704.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    for r in rows:print(*r[:3],r[3][:4],r[4][:4])
