"""Use g28's existing Spine reader. Export numerical event times only."""
import json,sys,subprocess,os
from pathlib import Path
sys.path.insert(0,'g28/motion')
from extract import objects

def scan(cn,jp):
    values={}
    for db in (cn,jp):db["actors"]["token_10020_ling_soul1"]=dict(spine=[])
    for k,v in cn['actors'].items():
        modes=v['spine']
        if k.startswith('token_'):
            asset,=[x for x in objects('btl_pfb_tokens_0.') if x.type.name=='TextAsset' and x.peek_name()==k+'.skel']
            raw=asset.read().m_Script.encode('utf8','surrogateescape')
            modes=[dict(animations=json.loads(subprocess.check_output(['node','g28/motion/spine.cjs'],input=raw)))]
        out={}
        for m in modes+jp['actors'][k]['spine']:
            for a in m['animations']:
                name=a['name']
                row=[round(a['duration']*30,3),[round(t*30,3) for event,t in a['events'] if event=='OnAttack']]
                if name in out and row!=out[name]:
                    print('variant',k,name,out[name],row)
                    continue
                out[name]=row
        values[k]=out
    return dict(sources=[cn['version'],jp['version'],'APK btl_pfb_tokens_0'],clips=values)
if __name__=="__main__":
    value=scan(*(json.loads(Path(p).read_text('utf8')) for p in sys.argv[1:3]))
    print(value['clips']['token_10020_ling_soul3'])
    Path(sys.argv[3]).write_text(json.dumps(value,ensure_ascii=False,indent=1),'utf8')

