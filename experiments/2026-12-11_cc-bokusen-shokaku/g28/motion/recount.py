"""Count strict validity from trial.valid, separately from post-error diagnostics."""
import json,sys
from pathlib import Path

def summarize(file):
    groups=json.loads(Path(file).read_text("utf8"))
    valid=charts=n=kills=dp=slots=0
    for name,group in groups.items():
        for row in group["charts"].values():
            flag=row["trial"]["valid"]
            if type(flag) is not bool:raise ValueError((name,flag))
            charts+=1
            valid+=int(flag)
        m=group["metrics"]
        n+=m["n"]
        for metric in ("kill_mae","dp_mae","slots"):
            total=m["n"]*m[metric]
            if abs(total-round(total))>.0000051*m["n"]:raise ValueError((name,metric))
        kills+=round(m["n"]*m["kill_mae"])
        dp+=round(m["n"]*m["dp_mae"])
        slots+=round(m["n"]*m["slots"])
    return dict(charts=charts,strict_valid=valid,n=n,kill_abs=kills,dp_abs=dp,slots_match=slots,
                kill_mae=round(kills/n,5),dp_mae=round(dp/n,5))
if __name__=="__main__":
    for file in sys.argv[1:]:print(Path(file).name,summarize(file))
