"""Refine deliberately redundant anti-air plans with fixed, action-order-preserving schedules."""
from explore import BASE, HERE, b, new_plan, uniq, save, read, table, ProcessPoolExecutor
from random import Random

def widen(p,start=20.02):
    # Leave enough time for a +/-50ms single-button error at either end of a cooldown.
    early=late=0
    for e in p["events"]:
        if e.get("value")=="Stone":
            if e["t"]<44:
                e["t"]=round(start+4.11*early,2)
                early+=1
            elif e["t"]>=113 and e["t"]<137:
                e["t"]=round((113.75 if p["contract"]=="seven" else 114.8)+4.12*late,2)
                late+=1
        if e["op"]=="deploy" and e.get("name")==b.WANG: e["t"]=15.93 if p["contract"]=="seven" else 15.15
    p["events"].sort(key=lambda e:e["t"])
    return p

def sweep():
    rng=Random(27531)
    for i in range(720):
        k="seven23" if i%2 else "D02"
        cast=rng.choice([105.4,106,108.1,110,112,114,116.2,118.6,120,122,124,126])
        aux=rng.choice([122,125,128,131,134,137,140])
        p=widen(new_plan(k,True,cast,aux,"simple"))
        ev=p["events"]
        early=rng.choice([False,True,True])
        drone=rng.choice([[3,1],[3,2],[4,2],[5,2],[6,2],[6,0],[7,3],[7,4]])
        hold=rng.random()<.5
        for e in ev[:]:
            if e.get("value")=="Drone":
                e.update(t=104.5 if early else 109.58,pos=drone)
            if e.get("value")=="Stone" and e["t"]>138:ev.remove(e)
            if e["op"]=="retreat" and e.get("name")==b.INES:
                if hold:ev.remove(e)
                else:e["t"]=rng.choice([120.2,122.16,125.4,127.5])
            if e.get("name")==b.MAG and e["op"]=="deploy":
                e["facing"]=rng.choice(["up","up","right"])
            if e["op"]=="skill" and e.get("name")==b.MANTRA:
                e["t"]=rng.choice([94.6,97,99,102,105,108,110])
        ev.sort(key=lambda e:e["t"])
        yield f"{k}.channel{i}",p

    for k in BASE:
        for aux,cast in [(123,105.55),(135,105.55),(123,110.1),(129,110.1),(123,118.1)]:
            for v in (["decoy","simple","copy"] if k=="water8" else ["shaft","simple","drone","hold"]):
                yield f"{k}.wide.{aux}.{cast}.{v}",widen(new_plan(k,True,cast,aux,v))

def main():
    with ProcessPoolExecutor(5) as pool:
        plans=uniq(sweep())
        save("adapted.json",plans)
        table(pool,plans,[("C",0,0)],"refine.json")

if __name__=="__main__": main()
