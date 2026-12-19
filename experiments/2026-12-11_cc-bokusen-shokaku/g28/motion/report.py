"""Summarize paired, unrounded event residuals from sequence.py and holdout.py."""
from sequence import summary,json,Path,sys

def aggregate(rows):
    out={}
    for mode in ("old","3d","release"):
        runs=[v[mode] for v in rows.values()]
        assert all(not r["errors"] and r["end"]==26 for r in runs)
        out[mode]=dict(launch=summary([e for r in runs for e in r["frame_error"]]),
                       interval=summary([e for r in runs for e in r["interval_error"]]),
                       count_match=sum(r["counts"]==r["observed"] for r in runs),
                       predicted=sum(sum(r["counts"]) for r in runs),
                       observed=sum(sum(r["observed"]) for r in runs),
                       dp=summary([p-o for r in runs for t,p,o in r["dp"]]))
    return out
if __name__=="__main__":
    base=Path(sys.argv[1])
    result={key:aggregate(json.loads((base/(key+".json")).read_text("utf8"))) for key in ["measured","independent"]}
    print(result)
    (base/"aggregate.json").write_text(json.dumps(result,indent=1),"utf8")
