import sys, zipfile, json, re
from pathlib import Path
import UnityPy
from UnityPy.helpers import CompressionHelper as ch

def decode(data,size):
    b=bytearray(data)
    i=0
    while i<len(b):
        a=b[i]
        b[i]=(a>>4)|(a&15)<<4
        i+=1
        n=a&15
        if n==15:
            while b[i]==255:
                n+=255
                i+=1
            n+=b[i]
            i+=1
        i+=n
        if i==len(b):break
        b[i],b[i+1]=b[i+1],b[i]
        i+=2
        if a>>4==15:
            while b[i]==255:i+=1
            i+=1
    return ch.decompress_lz4(bytes(b),size)
ch.DECOMPRESSION_MAP[4]=decode
z=zipfile.ZipFile(r'F:\home\downloads\arknights-hg-2801.apk')
def objects(key):
    name=next(n for n in z.namelist() if key in n)
    return list(UnityPy.load(z.read(name)).objects)


def scan():
    ids=[p["id"] for p in json.loads(Path("g28/battle_ops.json").read_text("utf8")).values()]
    codes=[s.split("_")[-1] for s in ids]
    result={}
    for key in ["charpack/"+s+"." for s in ids]+["/effects/"+c+"." for c in codes]+["btl_pfb_tokens_0.", "btl_pfb_tokens_4.", "enm_pfb_base_", "[uc]projectiles."]:
        if not any(key in n for n in z.namelist()):
            result[key]=None
            continue
        obs=objects(key)
        names={o.path_id:o.peek_name() for o in obs if o.type.name=="GameObject"}
        transforms={o.path_id:o.read_typetree() for o in obs if o.type.name=="Transform"}
        parents={t["m_GameObject"]["m_PathID"]:t["m_Father"]["m_PathID"] for t in transforms.values()}
        def hierarchy(go):
            labels=[]
            while go in names:
                labels.append(names[go])
                parent=transforms.get(parents.get(go))
                if not parent:break
                go=parent["m_GameObject"]["m_PathID"]
            return "/".join(reversed(labels))
        rows=[]
        for o in obs:
            if o.type.name!="MonoBehaviour":continue
            d=o.read_typetree()
            name=names.get(d["m_GameObject"]["m_PathID"],"")
            if key.startswith("[") and not any("_"+c+"_" in name+"_" for c in codes) and "enemy" not in name:continue
            fields={k:v for k,v in d.items() if re.search("selectTargetTiming|selectTargetSource|alwaysIncludeTarget|resetCdStrategy|interruptAbilityOnDetach|movetype|lifetime|mainEffect|hitnum|tracetarget|onlyReachedInTime|delay|attackevent|animkey|playbackspeed|maxanim|timemode|escapetime|projectilekey|speed|targetdead|flytime|flyto|duration|acceleration|offset",k,re.I) and isinstance(v,(str,int,float))}
            def nested(obj, prefix=""):
                if isinstance(obj, dict):
                    for key,value in obj.items():
                        full=prefix+"."+key if prefix else key
                        if isinstance(value,(list,dict)):
                            nested(value,full)
                        elif prefix and isinstance(value,(str,int,float)) and re.search("preDelay|playbackspeed|animKey|attackEvent|timeMode|escapeTime|maxanimscale|projectileKey",key,re.I):
                            fields[full]=value
                elif isinstance(obj,list):
                    for i,value in enumerate(obj):nested(value,f"{prefix}[{i}]")
            nested(d)
            for effects in ("_castEffects","_hitEffects","_castTargetEffects"):
                if d.get(effects):
                    fields[effects]=[effect for entry in d[effects] if isinstance(entry,dict)
                                     for effect in entry.get("_effects",[]) if isinstance(effect,str)]
            if fields:
                rows.append(dict(name=name,path=o.path_id,
                                 hierarchy=hierarchy(d["m_GameObject"]["m_PathID"]),**fields))
        result[key]=dict(bundle=next(n for n in z.namelist() if key in n),rows=sorted(rows,key=lambda r:r["path"]),text=[o.peek_name() for o in obs if o.type.name=="TextAsset"],roots=sorted(set(n for n in names.values() if n.startswith(("enemy_","token_")))))
    return result
if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(scan(),ensure_ascii=False,indent=1),"utf8")

