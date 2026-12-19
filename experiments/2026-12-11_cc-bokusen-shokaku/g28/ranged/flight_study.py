"""Offline only: replay measured actions and compare flight-time hypotheses."""
import sys,json,math
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path[:0]=[str(out.parent),str(out.parent/'eval')]
import replay,shoal,battle
from assess import PANELS,plan_for as archived_plan,ev,run_one

def apply_release_input(plan,steps):
    """Translate the recorded tap, using g275/eval/design.md and ruling D02-10."""
    clicks=[s for s in steps if s.get("op")=="withdraw_token" and s.get("id")=="release_middle"]
    events=[e for e in plan["events"] if e.get("value")=="ReleaseCage"]
    if len(clicks)!=1 or len(events)!=1:
        return plan
    step=clicks[0]
    if (step.get("x"),step.get("y"))!=(966,426) or events[0].get("pos")!=[5,3]:
        return plan
    return dict(plan,events=[dict(e,pos=[6,3]) if e is events[0] else e for e in plan["events"]])

def plan_for(folder,label,right=True,*,legacy=False):
    p=archived_plan(folder,label,right)
    if legacy or not right or not any(e.get("value")=="ReleaseCage" for e in p["events"]):
        return p
    src=out.parents[3]/"tmp"/"cc"/"film"/label/"plan.json"
    if not src.is_file():
        return p
    return apply_release_input(p,json.loads(src.read_text("utf-8-sig"))["steps"])
replay.install()
Base=shoal.Battle
def build(k, *, historical=False):
    p=shoal.load('g28/plans/center.json')
    m={r['gesture']['id']:r['prediction'] for r in json.loads(Path('g3/mapping.json').read_text('utf8')) if 'gesture' in r}
    # Historical action names determine the original comparison window only.
    # Re-read the calibrated coordinates from r6/convert.py's gesture export.
    m['horse_again']=m['horse_start']
    if not historical:
        calibrated=json.loads(Path(f'r6/inputs/G3A0{k}.json').read_text('utf8'))['events']
    p['events']=[]
    for a in map(json.loads,(Path('../../tmp/cc/film')/f'G3A0{k}/index.jsonl').read_text('utf8').splitlines()):
        if a.get('error') or (k==5 and a['id']=='wave2b'):break
        if a['id'] not in m:
            continue
        action=dict(m[a['id']],t=a['game_t'])
        if not historical:
            ref=calibrated[len(p['events'])]
            if action.get('value')=='Stone':
                action['pos']=ref['pos']
            if action!=ref:
                raise ValueError(f"Gesture mismatch at {a['id']} for A0{k}")
        p['events'].append(action)
    return p

# Approximate observed release-to-contact frames per tile. Keep R5 launch timing.
RATE={'クロージャ':3,'イネス':2,'ウァン':4,'マゼラン':5,'マントラ':2.5}
class TestFlight(Base):
    ally=False
    writer=False
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.flying=[]
        self.nearest=100
    def attack(self,u):
        n=u['name']
        if not self.ally or n not in RATE or (n=='イネス' and not (u['active'] and self.load[n]==2)) or (n=='マントラ' and not (u['active'] and self.load[n]==3)):
            return super().attack(u)
        before=len(self.windups)
        super().attack(u)
        for j in range(before,len(self.windups)):
            launch,(_,unit,p,atk,targets)=self.windups[j]
            # Multi-target attacks share launch, retain separate arrivals.
            for i,target in enumerate(targets):
                frames=round(RATE[n]*math.dist(u['pos'],target['pos']))
                shot=(launch+frames/30,unit,p,atk,[target])
                if i==0:self.windups[j]=(launch,shot)
                else:self.windups.append((launch,shot))
                self.record('flight_estimate',name=n,id=target['id'],due=shot[0])
    def hostile(self,e):
        if e['name']=='挟潮・来' and battle.TRAG in self.units:
            self.nearest=min(self.nearest,math.dist(e['pos'],self.units[battle.TRAG]['pos']))
        super().hostile(e)
    def hostile_hit(self,i,u,atk,kind):
        if self.writer and self.enemies.get(i,{}).get('name')=='挟潮・来':
            self.flying.append((self.t+12/30,i,u,atk,kind))
            return True
        return super().hostile_hit(i,u,atk,kind)
    def land(self):
        while self.flying and self.flying[0][0]<=self.t+1e-7:
            _,i,u,atk,kind=self.flying.pop(0)
            super().hostile_hit(i,u,atk,kind)
        super().land()

def compare(mode,hz=30):
    TestFlight.ally=mode in ('both','ally')
    TestFlight.writer=mode in ('both','writer')
    shoal.Battle=shoal.engine.Battle=TestFlight
    results={}
    for k,stop in [(3,113.55),(4,113.55),(5,117.99),(6,119.55)]:
        p=build(k,historical='--historical' in sys.argv)
        b=TestFlight(p,False)
        r=b.run(stop,[],30)
        results[k]=dict(errors=r['errors'],through=b.t,kills=b.kills,nearest=round(b.nearest,4),
            damage=[a for a in r['log'] if a['event']=='hit' and a.get('target')==battle.TRAG],
            live=battle.TRAG in b.units)
    rows={}
    valid=0
    for group,path in PANELS.items():
        for k,obs in ev.observations(path).items():
            trial,rows[k],_,_=run_one(shoal,plan_for(path,k),k,obs,group=='development',False,hz=hz)
            valid+=int(trial['valid'])
    return dict(panel_hz=hz,recent=results,valid=valid,metrics=ev.aggregate(rows)['all']['micro'])

if __name__=='__main__':
    if '--extract' in sys.argv:
        folder=out/'calibrated'
        folder.mkdir(exist_ok=True)
        for k in range(3,7):
            (folder/f'A0{k}.json').write_text(json.dumps(build(k),ensure_ascii=False,indent=2),'utf8')
        if '--extract-only' in sys.argv:sys.exit(0)
    for name in ('base','writer','ally','both'):
        r=compare(name,10 if '--10' in sys.argv else 30)
        print(name,r['metrics'],r['valid'],[(k,x['nearest'],x['live'],x['through']) for k,x in r['recent'].items()],flush=True)
        (out/(('historical-' if '--historical' in sys.argv else 'calibrated-')+name+str(r['panel_hz'])+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')

