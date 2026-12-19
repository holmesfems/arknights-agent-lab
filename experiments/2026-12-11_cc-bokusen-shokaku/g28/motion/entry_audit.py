"""Out-of-sample S2 launch counts, A05 markers and contact checks."""
import sys
sys.path.insert(0,'g28/motion')
from sequence import compare,inputs,summary,Path,json
from holdout import detect
import observed,measure_s3

def audit(out):
    records={}
    for k in (7,8,10,65,89,104,115):
        try:
            p,dp=inputs(k)
            marks=detect(k)
            row=dict(marks=marks)
            for mode in ('old','direct-retry','direct-entry','direct-circle'):
                row[mode]=compare(p,dp,marks,mode)
            records[k]=row
            print(k,row['old']['observed'],row['direct-entry']['counts'],flush=True)
        except (ValueError,KeyError,AssertionError,FileNotFoundError) as exc:
            records[k]=dict(excluded=repr(exc))
            print(k,repr(exc),flush=True)
        out.write_text(json.dumps(records,ensure_ascii=False,indent=1),'utf8')

if __name__=='__main__':audit(Path(sys.argv[1]))
