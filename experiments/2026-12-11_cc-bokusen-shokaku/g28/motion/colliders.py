"""APK CircleCollider2D and trigger transform audit. No sprite or texture output."""
import sys
sys.path.insert(0,'g28/motion')
from extract import objects,z,json,Path

def collect(key):
    if not any(key in n for n in z.namelist()): return []
    obs=objects(key)
    names={o.path_id:o.read_typetree() for o in obs if o.type.name=="GameObject"}
    transforms={o.path_id:o.read_typetree() for o in obs if o.type.name=="Transform"}
    lookup={d["m_GameObject"]["m_PathID"]:i for i,d in transforms.items()}
    rows=[]
    for o in obs:
        if o.type.name!="CircleCollider2D":continue
        d=o.read_typetree()
        go=d["m_GameObject"]["m_PathID"]
        tid=lookup[go]
        chain=[]
        while tid in transforms:
            tr=transforms[tid]
            parent=tr["m_GameObject"]["m_PathID"]
            chain.append(dict(name=names[parent]["m_Name"],layer=names[parent]["m_Layer"],
                         scale=tr["m_LocalScale"],pos=tr["m_LocalPosition"]))
            tid=tr["m_Father"]["m_PathID"]
        rows.append(dict(radius=d["m_Radius"],trigger=d["m_IsTrigger"],enabled=d["m_Enabled"],
                         offset=d["m_Offset"],chain=chain[::-1]))
    return rows

if __name__=="__main__":
    ids=[p["id"] for p in json.loads(Path("g28/battle_ops.json").read_text("utf8")).values()]
    data={k:collect(k) for k in [*["charpack/"+s+"." for s in ids],"enm_pfb_base_","btl_pfb_tokens_0.","btl_pfb_tokens_4."]}
    for k,v in data.items():
        print(k,len(v),set((x["radius"],x["chain"][-1]["layer"]) for x in v))
    print(data['charpack/char_1042_phatm2.'])
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
    if len(sys.argv)>2:
        wanted=set(ids)
        tokens={s.split("_")[-1] for s in ids}
        radii={}
        for rows in data.values():
            for x in rows:
                root=x["chain"][0]
                key=root["name"]
                if key not in wanted and not (key.startswith("token_") and key.split("_")[2] in tokens):
                    continue
                if len(x["chain"])!=1 or root["layer"]!=10 or not x["enabled"] or not x["trigger"]:
                    continue
                assert not any(x["offset"].values()) and set(root["scale"].values())=={1.0}
                assert key not in radii or radii[key]==x["radius"]
                radii[key]=x["radius"]
        assert wanted<=radii.keys()
        Path(sys.argv[2]).write_text(json.dumps(radii,sort_keys=True,indent=2)+"\n","utf8")
