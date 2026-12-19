"""Read enemy root collision circles from offline MuMu update bundles."""
import sys, json, hashlib
from pathlib import Path
sys.path.insert(0,"g28/motion")
from mumu_extract import Index, locate, content, open_image, UnityPy, f

def collect(objects, keys):
    roots = {o.path_id:o.read_typetree() for o in objects if o.type.name == "GameObject" and o.peek_name() in keys}
    scales = {}
    rows = {}
    for obj in objects:
        if obj.type.name != "Transform":
            continue
        node = obj.read_typetree()
        if not node["m_Father"]["m_PathID"]:
            scales[node["m_GameObject"]["m_PathID"]] = node["m_LocalScale"]
    for obj in objects:
        if obj.type.name != "CircleCollider2D":
            continue
        c = obj.read_typetree()
        i = c["m_GameObject"]["m_PathID"]
        if i not in roots or i not in scales:
            continue
        key = roots[i]["m_Name"]
        row = dict(layer=roots[i]["m_Layer"], scale=scales[i], radius=c["m_Radius"],
                   offset=c["m_Offset"], trigger=c["m_IsTrigger"], enabled=c["m_Enabled"])
        rows.setdefault(key,[]).append(row)
    return rows

def scan(collector=collect):
    b = Index()
    keys = set(f.battle.DATA["enemies"])
    manifest = {x["name"]:x for x in b.man["abInfos"]}
    files = {ab:i for path,ab,i in locate(b,keys) if path.startswith("battle/prefabs/enemies/")
             and path.split("/")[-1] in keys and ab.startswith("battle/") and i}
    data = dict(version=b.man["versionId"], files={}, actors={})
    for ab,i in sorted(files.items()):
        raw = content(i,256<<20)
        md5 = manifest[ab]["md5"]
        if len(md5)==32 and hashlib.md5(raw).hexdigest()!=md5:
            raise ValueError(ab)
        data["files"][ab] = hashlib.sha256(raw).hexdigest()
        for k,rows in collector(list(UnityPy.load(raw).objects),keys).items():
            data["actors"].setdefault(k,[]).extend(rows)
    return data

if __name__=="__main__":
    open_image(sys.argv[2])
    data = scan()
    Path(sys.argv[1]).write_text(json.dumps(data,sort_keys=True,indent=1)+"\n","utf8")
    for k,rows in data["actors"].items():
        print(k, [(r["layer"],r["radius"],r["enabled"],r["trigger"]) for r in rows])

