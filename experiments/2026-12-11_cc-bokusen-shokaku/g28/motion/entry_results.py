"""Compare same input and same annotations across modes."""
import sys
sys.path.insert(0,'g28/motion')
from sequence import summary,inputs,compare,json,Path
import observed,measure_s3

def report(mode,more):
    charts={k:observed.compare(k,t,False if mode=='old' else mode)
            for k,t in [(3,113.55),(4,113.55),(5,117.99),(6,119.55)]}
    print(mode,charts[5]['launch'],charts[5]['impact'],[c['first'] for c in charts.values()])
    contacts={}
    for k,row in json.loads(Path("g28/motion/final-s3.json").read_text("utf8")).items():
        seq=measure_s3.trial(measure_s3.chart(int(k)),mode)
        contacts[k]=[round((x['impact']-y['contact'])*30,3) for x,y in zip(seq,row['observed'])
                     if 'contact' in y and 'impact' in x]
    print('S3',summary(sum(contacts.values(),[])))
    groups={}
    for path in [Path("g28/motion/independent.json"),more]:
        group={}
        for k,row in json.loads(path.read_text('utf8')).items():
            if 'marks' not in row:continue
            res=compare(*inputs(int(k)),row['marks'],mode)
            group[k]=res
        stats=summary(sum([x['frame_error'] for x in group.values()],[]))
        ok=sum(x['counts']==x['observed'] for x in group.values())
        print(path.name,stats,ok,len(group),[k for k,v in group.items() if v['errors']])
        groups[path.stem]=dict(stats=stats,matching=ok,charts=group)
    return dict(charts=charts,contacts=contacts,groups=groups)

if __name__=="__main__":
    data={mode:report(mode,Path(sys.argv[1])) for mode in ('old','direct-retry','direct-entry','direct-circle')}
    Path(sys.argv[2]).write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
