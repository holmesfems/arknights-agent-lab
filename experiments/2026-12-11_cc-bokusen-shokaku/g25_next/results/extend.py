"""Extend every censored trial of the conservative Run 50 scenario."""
from pathlib import Path
import json,sys
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]))
from g25_run50.contact import Contact,inputs,HERE

if __name__=="__main__":
    groups=json.loads((HERE/"contact_results.json").read_text(encoding="utf8"))["groups"]
    cases=groups["require_fish"]["trials"]
    result=[]
    for case in cases:
        if case["strict"]!="TIMEOUT":
            continue
        b=Contact(dict(inputs(),seed=case["seed"]))
        b.wait_for_extra_fish=True
        r=b.run(450)
        assert b.t>=330
        result.append(dict(seed=case["seed"],outcome=r["outcome"],finish=b.finish,
                           leaks=b.leaks,life=b.life,kills=b.kills,errors=b.errors))
    print(Counter(x["outcome"] for x in result))
    (D/"extend.json").write_text(json.dumps(result,ensure_ascii=False,indent=1),encoding="utf8")

