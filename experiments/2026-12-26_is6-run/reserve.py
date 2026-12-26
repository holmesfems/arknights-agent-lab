"""Compare substitutions for the last slot after an observed opening."""
from plan import *
from predict import HOS
from support import RAI

def assess(source,target,choices,wait):
    config=load(HERE/(source+'.json'))
    sid=config['candidates'][0]
    original=load(HERE/source/'report.json')[sid]['steps']
    cfg={**config,'wait_skill':wait}
    cfg['squad']=list({k:1 for k in config['squad']+[x[0] for x in choices if x]})
    cases=scenarios(cfg,sid)
    out=[]
    for item in choices:
        steps=[(t,k,tuple(p),f) for t,k,p,f in original[:-1]]
        if item:
            name,when=item
            steps.append((when,name,tuple(original[-1][2]),original[-1][3]))
        outcomes=[c.run(steps) for c in cases]
        out.append(dict(slot=item,results=outcomes))
        print(item,[(c['reason'],c['loss'],c['deaths'],c['sec']) for c in outcomes])
    write(HERE/target,dict(source=source,wait_skill=wait,options=out))

if __name__=='__main__':
    assess('n14','b06reserve.json',[[VER,111.6],['サントラ',108.6],None],{HOS:117})
