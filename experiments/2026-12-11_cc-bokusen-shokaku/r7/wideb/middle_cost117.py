from cost117 import *
def scan(tag_index):
    tag,i=tag_index
    p,skip=CASES[tag]
    start=p['events'][i]['t']
    rows=[]
    for dt in (.1,.2,.3,.4,.5,.6,.7,.8,.9,1,1.1,1.2):
        t=round(start-dt,2)
        if i==48 and t<163.7:continue
        if i==61 and t<212.8:continue
        x=measure((tag,i,t))
        rows.append(x)
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(scan,[(tag,i) for tag in CASES for i in (46,48,61)]),[])
    (HERE/'middle_cost117.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    for r in data:
        if r['total'] is not None:print(r['tag'],r['index'],r['t'],r['extra'],r['total'])
