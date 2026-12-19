"""Extract only Mantra's S3 bounce configuration from the supplied APK."""
from pathlib import Path
import sys,json
sys.path.insert(0,"g28/motion")

def extract_chain():
    from extract import objects,z
    key="[uc]projectiles."
    bundle,=[n for n in z.namelist() if key in n]
    obs=objects(key)
    name="projectile_chr_mantra_s3_2"
    actor,=[o.path_id for o in obs if o.type.name=="GameObject" and o.peek_name()==name]
    wanted=("_moveType","_speed","_speedAfterFirstReach","_delayToBounce","_isChainLightingUse",
            "_onlyCheckHitWhenReachTarget","_canHitSameTargetMultipleTimes","_allowRepetitionIfNoTarget",
            "_hitTraceTargetIfNoOtherTarget","_useMapPosIfTargetInvalid","_delayToStart","_atkScaleRatePerBounce")
    fields={}
    for o in obs:
        if o.type.name!="MonoBehaviour":continue
        d=o.read_typetree()
        if d["m_GameObject"]["m_PathID"]!=actor:continue
        for key in wanted:
            if key in d:
                if key in fields and d[key]!=fields[key]:raise ValueError(key)
                fields[key]=d[key]
    if set(wanted)!=set(fields):raise ValueError(set(wanted)-set(fields))
    return dict(bundle=bundle,crc=z.getinfo(bundle).CRC,actor=name,fields=fields)
if __name__=="__main__":
    data=extract_chain()
    print(data)
    with Path(sys.argv[1]).open("x",encoding="utf8") as out:
        json.dump(data,out,indent=2,sort_keys=True)
        out.write("\n")
