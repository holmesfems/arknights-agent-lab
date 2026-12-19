import sys
sys.path.insert(0,"g28/motion")
from extract import z,objects,Path,json
obs=objects("btl_pfb_fx_enemy_17.")
byid={o.path_id:o for o in obs}
names={o.path_id:o.peek_name() for o in obs if o.type.name=='GameObject'}
trans={o.path_id:o.read_typetree() for o in obs if o.type.name=='Transform'}
up={t['m_GameObject']['m_PathID']:trans[t['m_Father']['m_PathID']]['m_GameObject']['m_PathID'] for t in trans.values() if t['m_Father']['m_PathID'] in trans}
def root(go):
    while go in up:go=up[go]
    return names[go]

def extract():
    n=next(n for n in z.namelist() if "btl_pfb_fx_enemy_17." in n)
    fx={}
    for go,name in names.items():
        label=root(go)
        if not label.startswith("enemy_tjg"):continue
        record=fx.setdefault(label,dict(particles=[],components=[]))
        for c in byid[go].read_typetree()["m_Component"]:
            o=byid[c["component"]["m_PathID"]]
            if o.type.name=="ParticleSystem":
                p=o.read_typetree()
                em=p["EmissionModule"]
                record["particles"].append(dict(name=name,path_id=str(o.path_id),
                    delay=p["startDelay"]["scalar"],delay_mode=p["startDelay"]["minMaxState"],
                    duration=p["lengthInSec"],speed=p["simulationSpeed"],loop=p["looping"],
                    active=em["enabled"],bursts=[b["time"] for b in em.get("m_Bursts",[])]))
            elif o.type.name=="MonoBehaviour":
                d=o.read_typetree()
                record["components"].append(dict(name=name,path_id=str(o.path_id),
                    fields={k:v for k,v in d.items() if k.startswith("_") and type(v) in (int,float,bool)}))
    key="enemy_tjgsfj_skill_01_start"
    markers={}
    for p in fx[key]["particles"]:
        if p["name"] in ("Glow","WaterSplash02"):
            assert p["active"] and p["delay_mode"]==0 and p["speed"]==1
            markers[p["name"]]=round(p["delay"]+p["bursts"][-1],6)
    assert len(markers)==2 and len(set(markers.values()))==1
    return dict(bundle=n,crc32=z.getinfo(n).CRC,fx=fx),dict(bundle=n,skill=key,markers=markers)
if __name__=="__main__":
    for path,obj in zip(sys.argv[1:3],extract(),strict=True):
        Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=1,sort_keys=True),"utf8")
