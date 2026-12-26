"""Replay a frozen deployment sequence with revised assumptions. Skills still use the model policy."""
import argparse
from plan import scenarios, HERE, load, write


def rescore(job):
    output=HERE/job['target']
    output.mkdir(exist_ok=True,parents=True)
    base=load(HERE/job['input'])
    report=load(HERE/job['origin']/'report.json')
    sid=job.get("sid",next(iter(report)))
    action=job.get("steps",report[sid]["steps"])
    conf={**base,**job['change']}
    results=[]
    for i,trial in enumerate(scenarios(conf,sid)):
        r=trial.run(action,True)
        events=r.pop('events')
        if i==0:
            write(output/(sid+'.events.json'),events)
        results.append(r)
        print(r['reason'], r['sec'],r['loss'], r['deaths'][:3])
    write(output/'report.json',{sid:dict(results=results,steps=action,source=job)})


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('input')
    rescore(load(HERE/p.parse_args().input))
