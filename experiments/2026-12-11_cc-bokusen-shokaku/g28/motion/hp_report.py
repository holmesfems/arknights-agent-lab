"""Summarize the HP-bar onsets without dropping large errors."""
import sys,json,math,statistics
from pathlib import Path

def scores(values):
    v=sorted(map(abs,values))
    return len(v),round(statistics.median(v),3),v[math.ceil(.9*len(v))-1],sum(x<=5 for x in v)

def summarize(paths):
    merged={}
    for path in paths:
        for film,row in json.loads(Path(path).read_text("utf8")).items():
            if film in merged and merged[film]["marks"]!=row["marks"]:
                raise ValueError(film)
            merged.setdefault(film,dict(marks=row["marks"],modes={}))["modes"].update(row["modes"])
    modes=set.intersection(*(set(x["modes"]) for x in merged.values()))
    for mode in sorted(modes):
        rows=[x["modes"][mode]["error"] for x in merged.values()]
        print(mode,scores([v for row in rows for v in row]),[scores(col) for col in zip(*rows)])
if __name__=="__main__":summarize(sys.argv[1:])

