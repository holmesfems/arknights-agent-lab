"""Audit elevation fields without producing textures or skeleton files."""
from extract import objects, Path, json, sys, z

def relative_point(chain):
    """Apply local scale, rotation and translation up to (excluding) the root."""
    from math import sqrt
    def cross(a,b):
        return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    pos=(0,0,0)
    for node in chain[:-1]:
        rot=node["rotation"]
        norm=sqrt(sum(rot[c]**2 for c in "xyzw"))
        q=[rot[c]/norm for c in "xyz"]
        w=rot["w"]/norm
        vec=[node["scale"][c]*v for c,v in zip("xyz",pos)]
        uv=cross(q,vec)
        uuv=cross(q,uv)
        pos=[node["local"][c]+vec[i]+2*(w*uv[i]+uuv[i]) for i,c in enumerate("xyz")]
    return [round(x,6) for x in pos]

def scan(key):
    obs=objects(key)
    names={o.path_id:o.peek_name() for o in obs if o.type.name=="GameObject"}
    nodes={o.path_id:o.read_typetree() for o in obs if o.type.name=="Transform"}
    transforms={v["m_GameObject"]["m_PathID"]:v for v in nodes.values()}
    def chain(go):
        t=transforms.get(go)
        while t:
            yield t
            t=nodes.get(t["m_Father"]["m_PathID"])
    def label(t):
        return names[t["m_GameObject"]["m_PathID"]]
    rows=[]
    for o in obs:
        if o.type.name!="MonoBehaviour":continue
        d=o.read_typetree()
        go=d["m_GameObject"]["m_PathID"]
        path=list(chain(go))
        if not path:continue
        owner=label(path[-1])
        if key.startswith("btl") and not any(c in owner for c in ("wang","mgllan","mlyss","closur","svash2","phatm2")):continue
        fields={k:v for k,v in d.items() if "height" in k.lower() or k in ("_mountPointType","_projectileKey","_groundBoundHeightZOffset")}
        if not fields and '_headTransform' not in d:continue
        row=dict(owner=owner,node=names[go],path=o.path_id,**fields)
        if "_headTransform" in d:
            head=nodes.get(d["_headTransform"]["m_PathID"])
            if head:
                row["headLocalChain"]=[dict(node=label(t),local=t["m_LocalPosition"],scale=t["m_LocalScale"],rotation=t["m_LocalRotation"]) for t in chain(head["m_GameObject"]["m_PathID"])]
        if "headLocalChain" in row:row["headRelativeXYZ"]=relative_point(row["headLocalChain"])
        rows.append(row)
    return sorted(rows,key=lambda r:(r["owner"],r["path"]))

if __name__=="__main__":
    ops=json.loads(Path("g28/battle_ops.json").read_text("utf8"))
    keys=["[uc]tiles.","enm_pfb_base_","btl_pfb_tokens_0.","btl_pfb_tokens_4."]+["charpack/"+v["id"]+"." for v in ops.values()]
    result={next(n for n in z.namelist() if key in n):scan(key) for key in keys}
    Path(sys.argv[1]).write_text(json.dumps(result,ensure_ascii=False,indent=1),"utf8")
