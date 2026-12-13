"""Post-analysis check. Run in isolation because the stage class is process-global."""
from model import ROOT, OUT, battle
from study import assess, save
from g275.detectors import detectors
import hashlib

if __name__=="__main__":
    seeds = [16,*range(2000,2016),2065,27597]
    rows = {}
    for key in ["C","camp","C+"]:
        if key=="C+":
            battle.Stage=detectors(battle.Stage)
        opts={}
        if key=="camp":
            from model import inputs
            opts["p"]=dict(inputs(),stage=dict(glyphs=[dict(pos=[9,2],value="Camp")]))
        rows[key]=[assess("C",seed,**opts) for seed in seeds]
        print(key,[(r["seed"],r["prefix"],r["kills"],r["end"]) for r in rows[key]],flush=True)
    rows["detectors_sha256"]=hashlib.sha256((ROOT/"g275/detectors.py").read_bytes()).hexdigest()
    save("plus",rows)

