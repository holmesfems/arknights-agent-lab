"""Check the last courier and fish of every saved, full-length strict victory."""
from contact import Contact, HERE, inputs
import json
from rebuild import VIDEO
import cv2
import numpy as np

if __name__=="__main__":
    report=json.loads((HERE/"contact_results.json").read_text(encoding="utf8"))
    output=[]
    for group in ("development","replication"):
        for x in report["groups"][group]["trials"]:
            if x["strict"]!="VICTORY":
                continue
            b=Contact(dict(inputs(),seed=x["seed"]))
            r=b.run(330,[304.36,306.1,306.3,307,308,309])
            assert r["valid"] and r["complete"] and b.finish==x["finish"]
            fish=[{k:e[k] for k in ("id","t","name","pos","hidden","_swim","hp","route")}
                  for e in b.enemies.values() if e["name"]=="浪裏玄跳"]
            output.append(dict(seed=x["seed"],finish=b.finish,remaining_fish=fish,
                               trace=[e for e in r["log"] if e["t"]>=300 and
                               (e["event"] in ("income","kill") or
                                e["event"]=="spawn" and e["name"] in ("餉事","浪裏玄跳"))],
                               final_dp=b.dp,dp=[[f["t"],f["dp"]] for f in r["frames"] if f["t"]<=b.finish]))
    (HERE/"residual.json").write_text(json.dumps(output,ensure_ascii=False,indent=1)+"\n",encoding="utf8")
    cap=cv2.VideoCapture(str(VIDEO))
    cap.set(cv2.CAP_PROP_POS_FRAMES,1860)
    ims=[]
    for i in range(1860,1900):
        ok,f=cap.read()
        assert ok
        if i%2==0:
            g=np.hstack([f[176:332,376:570],f[176:332,719:800]])
            cv2.putText(g,str(i),(0,18),0,.5,(0,255,0))
            ims.append(g)
    cap.release()
    cv2.imwrite(str(HERE/"fish104.jpg"),np.vstack([np.hstack(ims[i:i+5]) for i in range(0,20,5)]))
