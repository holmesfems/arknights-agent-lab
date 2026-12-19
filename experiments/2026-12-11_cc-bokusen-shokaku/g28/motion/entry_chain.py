"""Show the cage and retaliation sequence without selecting particular enemy ids."""
import sys
sys.path.insert(0,'g28/motion')
from viewer import f,json,Path
from modes import configure

def trace(mode):
    b=configure(type('Probe',(f.Base,),{'trace_motion':True}),mode)(f.build(5),False)
    r=b.run(44,[],30)
    assert not r['errors']
    return [e for e in r['log'] if 32<=e['t']<=44 and
            (e['event'] in ('block','aim','nerve','burst','kill') or
             e['event']=='launch' and e.get('name')==f.battle.TRAG)]

if __name__=='__main__':
    Path(sys.argv[1]).write_text(json.dumps({m:trace(m) for m in ('direct-retry','direct-entry')},
                                           ensure_ascii=False,indent=1),'utf8')
