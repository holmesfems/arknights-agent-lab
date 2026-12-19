"""Extract water clone clip times from APK, validating the attack against baked events."""
import json,sys,subprocess
from pathlib import Path

KEY="token_10030_mlyss_wtrman"

def build(animations,events,speed):
    rows={x["name"]:x for x in animations}
    def frames(x):
        return round(30*x,4)
    def duration(k):
        d=frames(rows[k]["duration"])
        if d<=0:
            raise ValueError(k)
        return d
    def common(keys):
        ds={duration(k) for k in keys}
        if len(ds)!=1:
            raise ValueError(keys)
        return ds.pop()
    clips=("Attack","A_Attack","A_Combat","B_Attack","B_Combat")
    times=[]
    for k in clips:
        marks=[frames(t) for name,t in rows[k]["events"] if name=="OnAttack"]
        baked=[e["frames"] for e in events if e["animation"]==k and e["event"]=="OnAttack"]
        if len(marks)!=1 or marks!=baked or not 0<marks[0]<=duration(k):
            raise ValueError(k)
        times.append(marks[0])
    if len(set(times))!=1 or speed<=0:
        raise ValueError("inconsistent water clone")
    return dict(actor=KEY,hz=30,start=common(("Start","A_Start","B_Start")),
                change=common(("Change_A","Change_B")),event=times[0],length=common(clips),
                projectile="projectile_chr_mlyss_wtrman_logic",speed=speed)

def extract(baked):
    from extract import objects
    obs=objects("btl_pfb_tokens_0.")
    obj,=[o for o in obs if o.type.name=="TextAsset" and (o.peek_name() or "").lower()==KEY+".skel"]
    raw=obj.read().m_Script.encode("utf8","surrogateescape")
    clips=json.loads(subprocess.check_output(["node",Path("g28/motion/spine.cjs")],input=raw))
    obs=objects("[uc]projectiles.")
    roots={o.path_id for o in obs if o.type.name=="GameObject" and o.peek_name()=="projectile_chr_mlyss_wtrman_logic"}
    speeds={d["_speed"] for o in obs if o.type.name=="MonoBehaviour" for d in [o.read_typetree()]
            if d["m_GameObject"]["m_PathID"] in roots and "_speed" in d}
    speed,=speeds
    out=build(clips,baked["data"][KEY+"_default"]["events"],speed)
    out["version"]=baked["version"]
    return out

if __name__=="__main__":
    out=extract(json.loads(Path(sys.argv[1]).read_text("utf8")))
    Path(sys.argv[2]).write_text(json.dumps(out,indent=1)+"\n","utf8")
    print(out)

