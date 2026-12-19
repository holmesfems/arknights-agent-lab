"""MuMu JP offline, read only. Run with instance 0 stopped. Numeric metadata only."""
import sys,io,os,json,subprocess,zipfile,hashlib
from pathlib import Path
deps=Path('../../tmp/cc/analysis920').resolve()
sys.path[:0]=['g28/motion',str(deps/'lib')]
os.environ['NODE_PATH']=str(deps/'node_modules')
import mumu_resources as r
from baked_events import Baked
from ally_timing import clips
from mumu_extract import prefab,UnityPy
pkg='com.YoStarJP.Arknights'
r.open_image('C:/Program Files/Netease/MuMu/vms/MuMuPlayer-15.0-0/data.vdi')
b=r.Index(pkg)
ids=['char_355_ethan','char_1042_phatm2','char_218_cuttle','char_4132_ascln','char_4204_mantra']
ids=[k for k in ids if any(a['name']=='chararts/'+k+'.ab' for a in b.man['abInfos'])]
out={k:dict(logic=[],events=[],spine=[]) for k in ids}
apks=next(r.ls(v) for n,i in r.ls(r.ls(2)['app']).items() if n.startswith('~~') for k,v in r.ls(i).items() if k.startswith(pkg+'-'))
archives={}
class Stream(io.RawIOBase):
    def __init__(self,i):
        x=r.inode(i);self.n=r.u(x,4)+(r.u(x,108)<<32);self.pos=0
        self.blocks=list(r.ext(x[40:100]))
    def seek(self,v,w=0):
        self.pos=max(0,[0,self.pos,self.n][w]+v);return self.pos
    def seekable(self):return True
    def tell(self):return self.pos
    def read(self,n=-1):
        a=self.pos;z=min(self.n,a+n) if n>=0 else self.n
        buf=bytearray(max(0,z-a))
        for j,m,p in self.blocks:
            l=max(j*4096,a);h=min((j+m)*4096,z)
            if h>l:buf[l-a:h-a]=r.read((p-j)*4096+l,h-l)
        self.pos=z
        return bytes(buf)
sources={}
def obs(ab):
    try:
        raw=r.content(r.lookup(b.root+ab),128<<20);source='Bundles'
    except KeyError:
        for source in ('split_unityStreamingAssetPack.apk','split_unityDataAssetPack.apk','base.apk'):
            if source not in archives:archives[source]=zipfile.ZipFile(Stream(apks[source]))
            z=archives[source]
            key=next((n for n in z.namelist() if n.endswith('/'+ab)),None)
            if key:raw=z.read(key);break
        else:print('Absent',ab);return []
    sources[ab]=[source,hashlib.sha256(raw).hexdigest()]
    return list(UnityPy.load(raw).objects)
if __name__=='__main__':
    for ab in {ab for path,ab,_ in r.locate(b,ids) if path.startswith('gamedata/bakemuzzledata/') and path.endswith('_defaultskin')}:
        for o in obs(ab):
            if o.type.name!='TextAsset':continue
            k=o.peek_name().lower().removesuffix('_defaultskin')
            if k in ids:out[k]['events']=list(Baked(o.read().m_Script.encode('utf8','surrogateescape')).events())
    for k in ids:
        prefab(obs('charpack/'+k+'.ab'),[k],out)
        for o in obs('chararts/'+k+'.ab'):
            if o.type.name=='TextAsset' and o.peek_name()==k+'.skel':
                v=json.loads(subprocess.check_output([r'C:/Program Files/nodejs/node.exe','g28/motion/spine.cjs'],input=o.read().m_Script.encode('utf8','surrogateescape')))
                out[k]['spine'].append(dict(animations=v))
        print(k,clips(out[k]),len(out[k]['events']),len(out[k]['spine']))
        out[k]['clips']=clips(out[k])
    Path('motion920.json').write_text(json.dumps(dict(pkg=pkg,version=b.man['versionId'],sources=sources,actors=out),indent=1),encoding='utf8')
