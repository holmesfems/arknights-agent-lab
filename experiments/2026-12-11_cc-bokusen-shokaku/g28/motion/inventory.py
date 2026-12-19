from extract import *
def inventory():
    for n in z.namelist():
        if not n.startswith("assets/AB/"):continue
        try:
            with z.open(n) as stream:
                if stream.read(7)!=b"UnityFS":
                    continue
            env=UnityPy.load(z.read(n))
            texts=[o.peek_name() for o in env.objects if o.type.name=="TextAsset"]
            matches=[k for k in env.container if any(x in k for x in keys)]
            if texts or matches:print(n,texts,matches,flush=True)
        except Exception as exc:print("ERROR",n,str(exc)[:80],flush=True)
if __name__=="__main__":
    sys.path.insert(0,'g28/ranged')
    import flight_study as f
    keys=[v["id"] for v in f.battle.OPS.values()]+list({s["enemy"].rsplit("_",1)[0] if s["enemy"][-1].isdigit() else s["enemy"] for s in f.battle.DATA["spawns"]})
    print(keys,flush=True)
    inventory()
