"""Predict route risks and choose an opening, using only the supplied squad and raw level."""
from collections import Counter
from math import dist
from random import Random
from pathlib import Path
import argparse
from stages import HERE, RUN, load, write
from predict import Trial, Map, HZ, GUM, EY, VER, TEX, MED, DEF, CAST, BOW, GUARD


def scenarios(conf,sid):
    trials=[]
    for i,patch in enumerate(conf.get('scenarios',[{},dict(power=.85,speed=1.22,atk_factor=1.1)])):
        c = {**conf,**conf.get('cases',{}).get(sid,{}),**patch}
        c['atk'] = c.get('atk',1)*c.get('atk_factor',1)
        c.setdefault('seed',conf['seed']+i)
        trials.append(Trial(Map(sid,**c),c))
    return trials


class Search:
    def __init__(self,cases,seed):
        self.cases = cases
        self.trial = b = cases[0]
        self.rng = Random(seed)
        hits, tails = Counter(),Counter()
        for items,_,_ in b.m.waves:
            for _,k,r in items:
                if k in b.conf.get('escort',[]):
                    continue
                path = b.m.tracks[k,r]
                weight = min(4, max(1, b.m.spec[k]['hp']/3000))
                for j,(x,y,h,m,*_) in enumerate(path):
                    if not h:
                        hits[x,y] += weight*(1 if m else .1)
                        if len(path)-j<9*HZ:
                            tails[x,y] += weight
        self.rank = {}
        for name, choices in b.options.items():
            ranked = []
            for p,direction in choices:
                area = b.areas[name,p,direction]
                if b.units[name]['position']=='MELEE':
                    score = hits[p] + tails[p]*3 + .15*sum(hits[q] for q in area)
                else:
                    score = sum(hits[q]+tails[q]*1.5 for q in area)
                if p in b.soil and name in (EY,GUM,VER):
                    score*=1.3
                if b.conf.get("soil") and b.atk_speed.get(p,0)>0:
                    score*=1+b.atk_speed[p]/150
                if b.conf.get('tactical'):
                    if b.cold and any(p in z for z in b.cold.zones):
                        score*=.62
                    if (name,p) in b.wide:
                        score+=.8*sum(hits[q] for q in b.wide[name,p])
                    if name==TEX:
                        score+=sum(hits[q] for q in hits if dist(p,q)<=1.5)
                ranked.append((score,p,direction))
            self.rank[name] = sorted(ranked,reverse=True)

    def sequence(self,order,rand,prev=None):
        b = self.trial
        steps, occupied = [],set()
        offset, total = b.conf.get('first_time',1.),0
        for name in order[:b.slots]:
            positions = [(s,p,d) for s,p,d in self.rank[name] if p not in occupied]
            if not positions:
                continue
            if b.units[name]['kind']=='heal':
                def support(opt):
                    score,p,face = opt
                    area = b.areas[name,p,face]
                    return (sum((3 if b.units[k]['position']=='MELEE' else 1)
                                for _,k,q,_ in steps if q in area),score)
                positions.sort(key=support,reverse=True)
            inherit = prev and self.rng.random()<.76
            old = next(((q,face) for _,k,q,face in prev or [] if k==name and q not in occupied),None)
            if inherit and old:
                p,face = old
            else:
                tail = len(positions) if self.rng.random()<.1 else min(len(positions),5)
                _,p,face = positions[int(self.rng.random()**2*tail) if rand else 0]
            occupied.add(p)
            total+=b.units[name]['cost']
            at = max(offset,(total-b.dp0)/b.rate+.6,b.conf.get('earliest',{}).get(name,0))
            steps.append((round(at,2),name,p,face))
            offset=at+1.
        return steps

    def score(self,plan):
        results = [b.run(plan) for b in self.cases]
        invalid = sum(r['reason']!='resolved' for r in results)
        lows = [min((hp/b.units[k]['hp'] for k,hp in r['min_hp'].items() if k in b.units),default=0)
                for b,r in zip(self.cases,results)]
        return (invalid,max(r['loss'] for r in results), sum(r['loss'] for r in results),
                sum(len(r['deaths']) for r in results),int(max(0,.62-min(lows))*10),
                len(plan),sum(r['sec'] for r in results))

    def solve(self,count):
        b = self.trial
        order = b.conf.get("priority",[EY,GUM,VER,DEF,MED,CAST,BOW,TEX,GUARD])
        order = list(dict.fromkeys(n for n in [*order,*b.units] if n in b.units and b.options[n]))
        full = order[:b.conf.get('max_ops',b.slots)]
        minimum=min(len(full),b.conf.get('min_ops',3))
        best = []
        for i in range(count):
            names = full[:]
            prev = None
            if i==0:
                pass
            elif i==1:
                names=names[:minimum]
            else:
                if i%3 and best:
                    prev = self.rng.choice(best)[1]
                    names=[a[1] for a in prev]
                    if len(names)<len(full) and self.rng.random()<.45:
                        names.append(self.rng.choice([n for n in order if n not in names]))
                if self.rng.random()<.45 or not prev:
                    if self.rng.random()<.12:
                        self.rng.shuffle(names)
                    elif len(names)>1:
                        a,c=self.rng.sample(range(len(names)),2)
                        names[a],names[c]=names[c],names[a]
                if len(names)>minimum and self.rng.random()<.85:
                    names=names[:self.rng.randint(minimum,len(names))]
            plan = self.sequence(names,i>1,prev)
            if not plan or any(plan==p for _,p in best):
                continue
            score=self.score(plan)
            best.append((score,plan))
            best.sort(key=lambda x:x[0])
            best=best[:6]
        return best[0]


def chart(b,plan,identity):
    from reuse import Rotation
    squad={k:({'skill':v['skill']['slot']} if v.get('skill') and v['skill'].get('slot') else {})
           for k,v in b.units.items()}
    steps=[]
    rot=Rotation(b.units[TEX],b.conf['rotation']) if 'rotation' in b.conf and TEX in b.units else None
    resume=b.conf.get('resume')
    if rot and resume:
        rot.count=resume['tex_deployments']
    visits=Counter()
    for i,(t,k,p,face) in enumerate(plan):
        step=dict(id='step'+str(i+1),name=k,at=t,by=round(t+3,2))
        if face=='retreat':
            step.update(op='retreat')
            if p is not None:
                step['pos']=p
        else:
            cost=b.units[k]['cost']
            if visits[k] and k in b.conf.get('after_death',{}):
                cost=b.conf['after_death'][k]['cost']
            visits[k]+=1
            if k==TEX and rot:
                cost=rot.price()
                rot.count+=1
            step.update(op='deploy',pos=p,facing=face,when=['dp>='+str(cost)])
        steps.append(step)
    note=RUN+'/'+identity+' 予測。実行した手は観測記録を参照。'
    if resume:
        note+=f" 観測#{resume['evidence']}、{resume['resolved']}/{resume['total']}後の部分手順。時刻は戦闘開始から。"
    return dict(format='chart/1',stage=b.m.name,note=note,
                squad=squad,steps=steps)


def solve(conf, folder, show=True):
    folder.mkdir(exist_ok=True,parents=True)
    result={}
    for sid in conf['candidates']:
        trials = scenarios(conf,sid)
        b = trials[0]
        search=Search(trials,conf['seed'])
        score, plan = search.solve(conf.get('budget',50))
        outcomes=[]
        for j,m in enumerate(trials):
            outcome=m.run(plan,True)
            events=outcome.pop('events')
            if not j:
                write(folder/(sid+'.events.json'),events)
            outcome.update(draw=m.m.draw,total=m.m.count,enemy_hp=m.hp,enemy_atk=m.atk,
                           flags=sorted(m.m.notes))
            outcomes.append(outcome)
        result[sid]=dict(name=b.m.name,score=score,steps=plan,results=outcomes)
        write(folder/(sid+'.chart.json'),chart(b,plan,conf['battle']))
        if show:
            print(sid,b.m.name,score,plan)
            for o in outcomes:
                print(o['reason'],o['total'],o['sec'],o['loss'],o['deaths'][:3],o['min_hp'],o['leaks'][:2],o['flags'])
    write(folder/'report.json',result)
    return result


if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('case',type=Path)
    arg.add_argument('--out',type=Path)
    args=arg.parse_args()
    solve(load(args.case),args.out or args.case.with_suffix(''))
