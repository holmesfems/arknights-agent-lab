"""Read only the local rotation of the Graphic node from the supplied APK."""
import sys,json,math
from pathlib import Path
sys.path.insert(0,'g28/motion')
from extract import objects,z

def inspect(key):
    path,=[p for p in z.namelist() if key in p]
    obs=objects(key)
    ids={o.path_id for o in obs if o.type.name=='GameObject' and o.peek_name()=='Graphic'}
    nodes=[o.read_typetree() for o in obs if o.type.name=='Transform']
    q,=[t['m_LocalRotation'] for t in nodes if t['m_GameObject']['m_PathID'] in ids]
    if max(abs(q[k]) for k in ('y','z'))>1e-5:raise ValueError(q)
    return dict(bundle=path,crc=z.getinfo(path).CRC,rotation=q,
                local_x_degrees=math.degrees(2*math.atan2(q['x'],q['w'])))

if __name__=='__main__':
    data=[inspect('charpack/'+k+'.') for k in ('char_4039_horn','char_2023_ling')]
    Path(sys.argv[1]).write_text(json.dumps(data,indent=2),'utf8')
    print(data)
