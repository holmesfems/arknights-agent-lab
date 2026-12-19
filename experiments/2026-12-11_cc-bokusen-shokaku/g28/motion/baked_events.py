"""Read only animation event names and times from APK baked muzzle data."""
from pathlib import Path
import json,math,re,struct,subprocess,sys

class Baked:
    def __init__(self,data):
        if data[:10]!=b"\x06\0\0\0c02f39":raise ValueError("unknown baked schema")
        self.d=data

    def num(self,p,fmt="i"):
        if p<0:raise ValueError(p)
        return struct.unpack_from("<"+fmt,self.d,p)[0]

    def ptr(self,p):
        return p+self.num(p,"I")

    def field(self,table,index):
        v=table-self.num(table)
        offset=4+2*index
        if offset>=self.num(v,"H"):return None
        delta=self.num(v+offset,"H")
        return self.ptr(table+delta) if delta else None

    def vector(self,p):
        if p is None:return []
        n=self.num(p,"I")
        if n>len(self.d)//4 or p+4+4*n>len(self.d):raise ValueError("bad vector")
        return range(p+4,p+4+4*n,4)

    def string(self,p):
        size=self.num(p,"I")
        if size>len(self.d)-p-4:raise ValueError("bad string")
        return self.d[p+4:p+4+size].decode("utf8")

    def items(self,table,field):
        for entry in self.vector(self.field(table,field)):
            pair=self.ptr(entry)
            yield self.string(self.field(pair,0)),self.field(pair,1)

    def events(self):
        for mode,body in self.items(self.ptr(10),0):
            for anim,events in self.items(body,3):
                ts=self.vector(self.field(events,0))
                names=self.vector(self.field(events,1))
                for t,n in zip(ts,names,strict=True):
                    sec=self.num(t,"f")
                    if not math.isfinite(sec) or sec<0:raise ValueError("invalid time")
                    yield dict(mode=mode,animation=anim,event=self.string(self.ptr(n)),
                               seconds=round(sec,7),frames=round(sec*30,4))

def scan():
    from extract import z,UnityPy
    from viewer import f
    manifest=json.loads(z.read("assets/AB/Android/hot_update_list.json"))
    paths=set()
    for path in z.namelist():
        if path.endswith(".idx"):
            paths.update(s.decode() for s in re.findall(rb"dyn/[ -~]{3,200}",z.read(path).lower()))
    names={p.split("/")[-1][:-6] for p in paths if p.startswith("dyn/gamedata/bakemuzzledata/") and p.endswith(".bytes")}
    data={}
    for n in z.namelist():
        if "/anon/" not in n or not n.endswith(".bin"):continue
        with z.open(n) as stream:
            if stream.read(7)!=b"UnityFS":continue
        env=UnityPy.load(z.read(n))
        for o in env.objects:
            if o.type.name!="TextAsset":continue
            name=(o.peek_name() or "").lower()
            if name not in names:continue
            raw=o.read().m_Script.encode("utf8","surrogateescape")
            if not raw.startswith(b"\x06\0\0\0c02f39"):continue
            events=list(Baked(raw).events())
            if name in data:raise ValueError(("duplicate",name))
            data[name]=dict(bundle=n,path_id=str(o.path_id),events=events)
    stage={}
    for key,e in f.battle.DATA["enemies"].items():
        base=re.sub(r"_\d+$","",key)
        code=base.split("_")[-1]
        stage[key]=dict(name=e["name"],baked=[s for s in data if s in (key,base)],
                        references=sorted(p for p in paths if code in p and ("/battle/" in p or "/bakemuzzledata/" in p)))
    return dict(version=manifest["versionId"],index_count=len(names),unread=sorted(names-data.keys()),stage=stage,data=data)

def check(result):
    from extract import objects
    checks={}
    for key in ("enm_art_base_","btl_pfb_tokens_0.","btl_pfb_tokens_4."):
        for o in objects(key):
            if o.type.name!="TextAsset":continue
            name=(o.peek_name() or "").lower()
            if not name.endswith(".skel"):continue
            root=name[:-5]
            record=result["data"].get(root) or result["data"].get(root+"_default")
            if not record or not record["events"]:continue
            raw=o.read().m_Script.encode("utf8","surrogateescape")
            animations=json.loads(subprocess.check_output(["node",Path(__file__).with_name("spine.cjs")],input=raw))
            for a in animations:
                direct=[round(t*30,4) for event,t in a["events"] if event=="OnAttack"]
                baked=[x["frames"] for x in record["events"] if x["animation"]==a["name"] and x["event"]=="OnAttack"]
                if direct or baked:
                    checks.setdefault(root,[]).append(dict(animation=a["name"],spine=direct,baked=baked,
                        frames=round(30*a["duration"],4),path_id=str(o.path_id)))
    return checks

if __name__=="__main__":
    result=scan()
    print("index",result["index_count"],"decoded",len(result["data"]),"unread",len(result["unread"]),flush=True)
    if "--check" in sys.argv:
        result["spine"]=check(result)
        print("checked",len(result["spine"]))
    Path(sys.argv[1]).write_text(json.dumps(result,ensure_ascii=False,indent=1,sort_keys=True),"utf8")
