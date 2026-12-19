"""Compare alternatives on the same valid observations, including untouched groups."""
import json,sys
from pathlib import Path

def paired(paths):
    sets=[json.loads(Path(p).read_text("utf8")) for p in paths]
    result={}
    for group,charts in sets[0].items():
        result[group]={}
        assert all(set(d[group])==set(charts) for d in sets)
        for chart in charts:
            indexes=[{s[0]:s for s in d[group][chart]["samples"]} for d in sets]
            times=sorted(set.intersection(*(set(x) for x in indexes)))
            matched=[]
            for t in times:
                _,obs,original,_=indexes[0][t]
                assert all(ix[t][1:3]==[obs,original] for ix in indexes)
                matched.append([t,obs,original]+[ix[t][3] for ix in indexes])
            result[group][chart]=matched
    for name,rows in [*(result.items()),("all",{(g,k):r for g,c in result.items() for k,r in c.items()})]:
        samples=[s for row in rows.values() for s in row]
        print(name,len(samples),[[sum(abs(s[i][j]-s[1][j]) for s in samples if s[1][j]!=None)
                                  for j in range(3)] for i in range(2,len(sets)+3)])
    return result

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(paired(sys.argv[2:]),ensure_ascii=False),'utf8')
