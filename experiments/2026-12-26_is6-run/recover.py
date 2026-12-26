"""Compare feasible continuations from fixed live prefixes and partial observations."""
import sys
from plan import HERE, load,write,scenarios,chart,Search
from predict import TEX, EY, VER, GUM, HOS, BOW, CAST

def recover(battle,sid,source,start,observations,plans,save_as=None,changes=None,select=None):
    conf=load(HERE/(source+'.json'))
    conf.update(observe=observations,**(changes or {}))
    trials=scenarios(conf,sid)
    score=Search(trials,conf['seed']).score
    folder=HERE/battle
    result={}
    for name,steps in plans.items():
        p=start+steps
        outputs=[]
        for b in trials:
            r=b.run(p,True)
            r['events']=[a for a in r['events'] if a[1] not in ['spawn','block']]
            outputs.append(r)
        result[name]=dict(actions=p,score=score(p),results=outputs)
    key=select or min(result,key=lambda k:result[k]['score'])
    print('selected',key)
    for name,r in result.items():
        print(name,r['score'],[(x['loss'],x['sec'],[k[:2] for _,k,_ in x['deaths']])for x in r['results']])
    if save_as:
        write(folder/(save_as+'.json'),dict(source=source,sid=sid,selected=key,conf=conf,comparison=result))
        write(folder/(save_as+'.chart.json'),chart(trials[0],result[key]['actions'],battle))
    return result[key]

def quills():
    c=[[6.2,GUM,[8,1],'right'],[29.2,HOS,[9,3],'down'],[48.2,EY,[8,2],'right']]
    obs=[dict(sec=56.2,lost=[EY],ally_ratio={HOS:.71},ratio={'2':.35,'3':0})]
    med="フィリオプシス"
    options={}
    for tile,face in [([9,2],'down'),([9,5],'up'),([7,1],'right'),([8,5],'up')]:
        for healer in [(8,2,'down'),(8,4,'up')]:
            x,y,d=healer
            options[f'{tile}-{y}']=[[57.2,TEX,tile,face],[71.4,med,[x,y],d],
                                     [81.4,VER,[8,6-y],'up' if y==2 else 'down'],
                                     [98.4,CAST,[6,4],'right'],[108.4,BOW,[4,4],'right']]
    # Same worst predicted loss (2), but shorten the time the right porcupine is
    # alive. Two additional sheep at the blocker were visible, absent from model.
    r=recover('b04','ro5_n_3_2','b04d',c,obs,options,'observed57',changes=dict(seconds=500),select='[9, 2]-2')
    print([e for e in r['results'][0]['events'] if 56<=e[0]<87])

if __name__=='__main__':
    quills()
