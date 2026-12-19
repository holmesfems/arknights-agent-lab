from cage_release import MODES,Path,sys,dump
import opening_score
from collections import Counter
from archive_g3 import read

def evaluate(folder):
    selected=tuple("direct-"+m for m in MODES)
    original=opening_score.MODES
    try:
        opening_score.MODES=selected
        data=opening_score.evaluate(folder)
    finally:
        opening_score.MODES=original
    for m in MODES:
        v=data["models"][m]
        b=read(folder/(m+"-benchmark.json"))
        v["outcomes"]=dict(Counter(x["trial"]["strict_outcome"] for z in b.values() for x in z["charts"].values()))
        print(m,v["outcomes"])
    return data

if __name__=="__main__":
    dump(Path(sys.argv[2]),evaluate(Path(sys.argv[1])))
