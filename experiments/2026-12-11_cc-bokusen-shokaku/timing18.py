"""G28 with the per-action R7 wave clock. See r7/model.py:compile_schedule."""
from search17 import *
def stage_times():
    data=battle.DATA
    meta=json.loads(Path(__file__).with_name('r7').joinpath('stage.json').read_text(encoding='utf8'))
    if meta['source']!=data['source_sha256']:raise ValueError('wrong stage')
    prev=[a['times'][0]-3 for rows in meta['groups'] for a in rows if a['preview']]
    fragments={(t,a['route']):i for i,group in enumerate(meta['groups'])for a in group for t in a['times']}
    times=[]
    count=0
    for r in data['spawns']:
        t=r['t']
        frames=count+fragments.pop((t,r['route']))+sum(2 if v<t else 1 if v==t else 0 for v in prev)
        times.append(round(t+frames/30,7))
        count+=int(r['origin']!='fish')
    assert not fragments
    return tuple(times)
class Body(Jump):
    # The extracted table covers only the older roster. Treat the operators
    # added here as other standard actors. JP15e shows 5027 at about 138.9.
    def body_radius(self,n,drone=False):
        return .25 if n in self.load else super().body_radius(n,drone)
class Timed(Body):
    wave_times=stage_times()
def near18(**kw):
    return plan17(**dict(dict(cat=128.29,kt=106.43,m=133.53,a=135.22,bagcast=128.48,
             bag=123.81,bagout=136.52,flag=136.55,flagcast=136.68,bind=162.66,
             cat4=172.34,kt3=170.88,catpos=(7,0),stun=156.7),**kw))

def assess(p,model=Timed,s=0,end=191):
    b=sim16(p,s,end,model)
    print(model.__name__,b.t,b.kills,intervals(b),b.deaths,b.errors[:1],b.leaks[:1])
    print([(round(l['t'],2),l['event'],l.get('target'))for l in b.log if l.get('id',l.get('source'))==31][:12])
    print([(round(l['t'],2),l.get('targets',l.get('id')))for l in b.log if l['event']=='trigger_cat' or (l['event']=='kill'and l['id']in(20,21,23))])
    return b
if __name__=='__main__':
    for p in [plan17(),near18()]:
        for model in [Body,Timed]:assess(p,model)
