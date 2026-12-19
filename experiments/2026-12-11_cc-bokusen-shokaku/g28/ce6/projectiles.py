"""Extract only numerical and animation metadata using the existing APK reader."""
import json,sys,re
from pathlib import Path
sys.path.insert(0,"g28/motion")
from extract import objects,z
def collect():
    result={}
    for key in ("[uc]projectiles.","charpack/char_4039_horn.","charpack/char_2023_ling.","charpack/char_4109_baslin."):
        if not any(key in x for x in z.namelist()):continue
        obs=objects(key)
        names={o.path_id:o.peek_name() for o in obs if o.type.name=="GameObject"}
        rows=[]
        for o in obs:
            if o.type.name!="MonoBehaviour":continue
            d=o.read_typetree()
            name=names.get(d["m_GameObject"]["m_PathID"],"")
            if key.startswith("["):
                if not re.fullmatch(r"projectile_chr_(horn|ling)(_.*)?_logic",name) or "_speed" not in d:continue
            elif "_waitForAttackEvent" not in d:continue
            row={k:v for k,v in d.items() if k.startswith('_') and isinstance(v,(str,int,float,bool))
                 and re.search("speed|time|delay|anim|event|projectile|target|arc|gravity|offset|height|move|radius|duration",k,re.I)}
            rows.append(dict(name=name,path=o.path_id,fields=row))
        result[next(n for n in z.namelist() if key in n)]=sorted(rows,key=lambda x:x['path'])
    return result
if __name__=='__main__':
    a=collect()
    Path(sys.argv[1]).write_text(json.dumps(a,ensure_ascii=False,indent=1),'utf8')
    for r in next(iter(a.values())):
        print(r['name'],{k:v for k,v in r['fields'].items() if v and re.search('^_speed$|^_moveType$|^_lifeTime$|^_flyTime$|gravity|^_timeMode$',k,re.I)})
