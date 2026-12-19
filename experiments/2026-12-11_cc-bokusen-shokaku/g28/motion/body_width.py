"""Read only enemy steering half-widths from the stopped emulator's update files."""
import sys,json
from pathlib import Path
sys.path.insert(0,"g28/motion")
import enemy_colliders as source

def widths(objects,keys):
    roots={o.path_id:o.peek_name() for o in objects if o.type.name=="GameObject" and o.peek_name() in keys}
    out={}
    for obj in objects:
        if obj.type.name!="MonoBehaviour":continue
        fields=obj.read_typetree()
        key=roots.get(fields["m_GameObject"]["m_PathID"])
        if key and "_halfBodyWidth" in fields:
            out.setdefault(key,[]).append(fields["_halfBodyWidth"])
    return out

def scan():
    data=source.scan(widths)
    if set(data["actors"])!=set(source.f.battle.DATA["enemies"]):raise ValueError("missing actors")
    for k,values in data["actors"].items():
        if len(set(values))!=1 or not 0<values[0]<.5:raise ValueError(k)
        data["actors"][k]=round(values[0],6)
    data["field"]="_halfBodyWidth"
    return data

if __name__=="__main__":
    source.open_image(sys.argv[2])
    data=scan()
    Path(sys.argv[1]).write_text(json.dumps(data,sort_keys=True,indent=1)+"\n","utf8")
    print(data["actors"])
