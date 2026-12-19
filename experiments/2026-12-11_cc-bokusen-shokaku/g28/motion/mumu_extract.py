"""Read only battle resources from an offline MuMu VDI. Write numeric metadata only."""
import sys,re,hashlib,subprocess,json
from pathlib import Path
sys.path.insert(0,'g28/motion')
from mumu_resources import Index,locate,lookup,content,open_image
from baked_events import Baked
from extract import UnityPy
from viewer import f

def mounts(b,body,animation,frame):
    result={}
    for name,seq in b.items(body,2):
        if name!=animation:continue
        for ptr in b.vector(seq):
            pair=b.ptr(ptr)
            def scalar(t,i):
                vt=t-b.num(t)
                if 4+i*2>=b.num(vt,"H"):return 0
                d=b.num(vt+4+i*2,"H")
                return b.num(t+d) if d else 0
            id=scalar(pair,0)
            pose=b.field(pair,1)
            n=scalar(pose,1)
            if n<1 or not 0<=frame or (n>1 and frame>=n):continue
            values=[b.num(j,"f") for j in b.vector(b.field(pose,2))]
            if not values or values[0]!=3+sum(1 if x==1 else n for x in values[1:4]):continue
            v=[]
            j=4
            for constant in values[1:4]:
                v.append(round(values[j if constant else j+frame],6))
                j+=1 if constant else n
            result[str(id)]=v
    return result

def prefab(obs,keys,out):
    names={o.path_id:o.peek_name() for o in obs if o.type.name=="GameObject"}
    nodes={o.path_id:o.read_typetree() for o in obs if o.type.name=="Transform"}
    bygo={n["m_GameObject"]["m_PathID"]:n for n in nodes.values()}
    def path(g):
        while g in bygo:
            yield names[g]
            parent=nodes.get(bygo[g]["m_Father"]["m_PathID"])
            if not parent:return
            g=parent["m_GameObject"]["m_PathID"]
    for o in obs:
        if o.type.name!="MonoBehaviour":continue
        d=o.read_typetree()
        p=list(reversed(list(path(d["m_GameObject"]["m_PathID"]))))
        if not p or p[0] not in keys:continue
        fields={k:v for k,v in d.items() if k in ("_preDelay","_preDelayFactor","_waitForAttackEvent","_animKey","_maxAnimScale","_timeMode","_escapeTime","_projectileKey","_mountPointType","_selectTargetTiming","_recalculatePlaybackSpeed","_affectedBySlowDown","_height") and isinstance(v,(int,float,str))}
        if fields:out[p[0]]["logic"].append(dict(path="/".join(p),fields=fields))

def scan(pkg,spine):
    b=Index(pkg)
    manifest={x["name"]:x for x in b.man["abInfos"]}
    keys={k:v["name"] for k,v in f.battle.DATA["enemies"].items()}
    keys.update({v["id"]:n for n,v in f.battle.OPS.items()})
    out={k:dict(name=n,logic=[],events=[],spine=[]) for k,n in keys.items()}
    src={}
    def objects(ab):
        if ab not in manifest or ab.startswith("/") or ".." in ab or ":" in ab:return []
        try:i=lookup(b.root+ab)
        except KeyError:
            src[ab]=None
            return []
        raw=content(i,256<<20)
        info=manifest[ab]
        md5=info["md5"]
        if len(md5)==32 and hashlib.md5(raw).hexdigest()!=md5:raise ValueError(("hash",ab))
        src[ab]=dict(sha256=hashlib.sha256(raw).hexdigest(),size=len(raw),manifest_md5=md5)
        return list(UnityPy.load(raw).objects)
    tables=[b.ptr(x) for x in b.vector(b.field(b.top,1))]
    names=[b.string(b.field(x,0)) for x in tables]
    assets={}
    for path,ab,_ in locate(b,keys):
        k=path.split("/")[-1].removesuffix("_defaultskin")
        if k in keys and path.startswith(("battle/prefabs/enemies/","gamedata/bakemuzzledata/")):
            assets.setdefault(ab,set()).add(k)
    art=set()
    for ab,group in sorted(assets.items()):
        if ab.startswith("battle/"):
            prefab(objects(ab),group,out)
            art.update(names[b.num(i)] for i in b.vector(b.field(tables[names.index(ab)],3)) if names[b.num(i)].startswith("refs/arts/enm_art"))
            continue
        if not ab.startswith("anon/"):continue
        for o in objects(ab):
            if o.type.name!="TextAsset":continue
            k=o.peek_name().lower().removesuffix("_defaultskin")
            if k not in group:continue
            baked=Baked(o.read().m_Script.encode("utf8","surrogateescape"))
            bodies=dict(baked.items(baked.ptr(10),0))
            for ev in baked.events():
                if ev["event"]=="OnAttack":
                    ev["local"]=mounts(baked,bodies[ev["mode"]],ev["animation"],round(ev["frames"]))
                out[k]["events"].append(ev)
            out[k]["baked"]=ab
    for k in keys:
        if not k.startswith("char_"):continue
        for ab in names:
            if ab.startswith("charpack/"+k+"."):
                prefab(objects(ab),[k],out)
            if ab.startswith("chararts/"+k+"."):art.add(ab)
    if spine:
        for ab in sorted(art):
            for o in objects(ab):
                if o.type.name!="TextAsset":continue
                name=o.peek_name()
                if not name.endswith(".skel"):continue
                k=name[:-5]
                if k not in out:continue
                raw=o.read().m_Script.encode("utf8","surrogateescape")
                a=json.loads(subprocess.check_output(["node",Path(__file__).with_name("spine.cjs")],input=raw))
                out[k]["spine"].append(dict(bundle=ab,path_id=str(o.path_id),animations=a))
    for k,row in out.items():
        print(k,len(row["logic"]),len(row["spine"]),[(x["animation"],x["frames"]) for x in row["events"] if x["event"]=="OnAttack" and x["mode"]!="Back"][:8],flush=True)
    return dict(package=pkg,version=b.man["versionId"],source=src,actors=out)
if __name__=="__main__":
    open_image(sys.argv[2])
    pkg="com.YoStarJP.Arknights" if "--jp" in sys.argv else "com.hypergryph.arknights"
    data=scan(pkg,"--spine" in sys.argv)
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1,sort_keys=True),"utf8")



