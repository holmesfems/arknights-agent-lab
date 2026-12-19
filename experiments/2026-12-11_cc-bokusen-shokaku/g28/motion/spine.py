from extract import objects, Path, json, sys
import subprocess
def read():
    for bundle in ["btl_pfb_tokens_0.", "btl_pfb_tokens_4."]:
        for o in objects(bundle):
            if o.type.name!="TextAsset":continue
            name=o.peek_name()
            if not name.endswith(".skel") or not any(c in name for c in ("wang","mgllan","phatm2","mlyss","svash2","closur")):continue
            raw=o.read().m_Script.encode("utf8","surrogateescape")
            out=subprocess.check_output(["node",Path(__file__).with_suffix(".cjs")],input=raw)
            yield dict(name=name,bundle=bundle,path=o.path_id,animations=json.loads(out))
if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(list(read()),indent=1),"utf8")

