"""Summarize APK collision shapes, layers and fixed step. No asset export."""
from extract import objects,UnityPy,z,Path,json,sys
from collections import Counter

def scan():
    settings={o.type.name:o.read_typetree() for o in UnityPy.load(z.read("assets/bin/Data/globalgamemanagers")).objects
              if o.type.name in ("TimeManager","TagManager","Physics2DSettings")}
    layers=settings["TagManager"]["layers"]
    phys=settings["Physics2DSettings"]
    matrix=phys["m_LayerCollisionMatrix"]
    table={name:[s for j,s in enumerate(layers) if s and matrix[i]&(1<<j)]
           for i,name in enumerate(layers) if name in ("ENEMY","ALLY","ENEMY_COLLIDER","RANGE","PROJECTILE")}
    rows=[]
    for key in ["enm_pfb_base_"]+["charpack/"+p["id"]+"." for p in json.loads(Path("g28/battle_ops.json").read_text("utf8")).values()]:
        obs=objects(key)
        go={o.path_id:o.read_typetree() for o in obs if o.type.name=="GameObject"}
        for o in obs:
            if o.type.name not in ("CircleCollider2D","CapsuleCollider2D","BoxCollider2D"):continue
            d=o.read_typetree()
            parent=go[d["m_GameObject"]["m_PathID"]]
            rows.append(dict(bundle=key,layer=layers[parent["m_Layer"]],node=parent["m_Name"],path=o.path_id,
                             shape=o.type.name,**{k:d[k] for k in ("m_Offset","m_Size","m_Radius","m_Direction","m_IsTrigger","m_Enabled") if k in d}))
    return dict(fixed_step=settings["TimeManager"]["Fixed Timestep"],contact=phys["m_DefaultContactOffset"],
                layers=table,shapes=sorted(rows,key=lambda x:(x["bundle"],x["path"])))
if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(scan(),ensure_ascii=False,indent=1),"utf8")
