"""Read only JP MuMu battle data. Retain relevant logic parameters, no assets."""
from motion920 import b,obs,sources,json,Path,pkg
import sys,re
bundles=['pkgrps/btl_pfb_tokens_0.ab','battle/prefabs/[uc]projectiles.ab','battle/prefabs/[uc]skills.ab','charpack/char_1042_phatm2.ab','battle/prefabs/[uc]equips.ab']
def collect(ab):
    objects=obs(ab)
    names={o.path_id:o.peek_name() for o in objects if o.type.name=='GameObject'}
    tr={o.path_id:o.read_typetree() for o in objects if o.type.name=='Transform'}
    parent={v['m_GameObject']['m_PathID']:tr.get(v['m_Father']['m_PathID'],{}).get('m_GameObject',{}).get('m_PathID') for v in tr.values()}
    def path(i):
        parts=[]
        while i in names:
            parts.append(names[i])
            i=parent.get(i)
        return '/'.join(reversed(parts))
    ids={i:path(i) for i,n in names.items() if 'phatm2' in path(i)}
    out=[]
    for o in objects:
        if o.type.name!='MonoBehaviour':continue
        if int.from_bytes(o.get_raw_data()[4:12],'little',signed=True) not in ids:continue
        d=o.read_typetree()
        key=ids.get(d['m_GameObject']['m_PathID'])
        if not key or 'mndclv' in key or '/S3/' in key:continue
        def fields(v,k=''):
            if isinstance(v,dict):
                for n,val in v.items():
                    if n.startswith('m_') or n in ('_castEffects','_hitEffects'):continue
                    yield from fields(val,k+'.'+n if k else n)
            elif isinstance(v,list):
                for j,val in enumerate(v):yield from fields(val,k+'['+str(j)+']')
            elif isinstance(v,(int,float,str)) and v!='' and len(str(v))<120:yield k,v
        out.append([key,dict(fields(d))])
    return out
if __name__=='__main__':
    data={}
    for idx in map(int,sys.argv[1:] or range(len(bundles))):
        ab=bundles[idx]
        data[ab]=collect(ab)
        print(ab,len(data[ab]),sources[ab][0],flush=True)
    Path('cat8_fields'+''.join(sys.argv[1:])+'.json').write_text(json.dumps(dict(pkg=pkg,version=b.man['versionId'],sources=sources,data=data),ensure_ascii=False,indent=1),encoding='utf8')
