from own340_sim.pairs1704 import *
def delay(z):
    z.enemies[60]['pos']=(5.4,0.)
def both(z):
    delay(z)
    z.enemies[41]['pos']=(0.4,0.)
def trial(i):
    c=anchor(i)
    b=fork34(c,p,248.2,adjust)
    out={}
    def save(key,d):
        out[key]=dict(end=d.t,leak=d.leaks[:1],errors=d.errors[:1],dp=d.dp,
            actions=score(d)[5],log=[x for x in d.log if x['t']>=248 and x['event'] in ('skill','death','wait','skip','stone','kill')])
    for t in [252.2,262]:
        save('fish'+str(t),fork34(b,variant(t,tile=None),290,delay))
        save('both'+str(t),fork34(b,variant(t,tile=None),290,both))
    save('late',fork34(c,variant(ret=248.56,tile=None),258,adjust))
    for st in (248.4,249.8):
        save('early'+str(st),fork34(b,variant(tile=(3,0),stone=st),259.7))
    e=fork34(b,variant(tile=(3,0)),258.5,both)
    if e.t>=258.5:
        out['dp']=e.dp
        for tile in [(3,0),(8,3),(4,0),(3,1)]:
            save(str(tile),fork34(e,variant(tile=tile),290,lambda z:setattr(z,'dp',max(-3,z.dp))))
    return out
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(3) as pool:
        rows=pool.map(trial,seeds)
    (OUT/'sensitivity1704.json').write_text(json.dumps(dict(zip(seeds,rows)),ensure_ascii=False),encoding='utf8')
