"""Offline Trago S3 comparison. The optional interventions are diagnostic only."""
from uncertainty import Probe,r6,OUT
from fish_window import offset
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

def summarize(b,frames):
    mid=[e for e in b.log if e['event']=='capture' and e['pos']==(6,3) and e['t']>105]
    names={e['id']:e['name'] for e in b.log if e['event']=='spawn'}
    def hasfish(e):return any(names.get(i)=='浪裏玄跳' for i in e['ids'])
    return dict(first=next((e['t'] for e in b.log if e['event']=='nerve' and e['t']>105 and
                          names.get(e['id']) in ('挟潮・来','浪裏玄跳')),None),
                captures=[(e['t'],e['ids']) for e in mid],
                fish=[e['t'] for e in mid if hasfish(e)],
                dives=[e['t'] for e in b.stage.events if e['op']=='dive' and e['t']>105 and e['pos']==(4,3)],
                states=[[f['middle']['blk'],f['middle']['hp']] for f in frames],
                empty=next(g for x,y,g in frames[1]['stage']['glyphs'] if (x,y)==(4,3))=='Empty')

def finish(b):
    r=b.run(119.55,[114.45,117.27])
    if b.errors or len(r['frames'])!=3:return dict(stop=b.t,error=b.errors[:1])
    return summarize(b,r['frames'])

def replay(path):
    p=r6.read(path)
    runs={}
    for key,cfg in [('default',{}),('legacy3',dict(trago_potential=3)),('center',dict(nerve_splash=1.3)),
                    ('no_cancel',dict(retaliate_cancel=False)),('aim',dict(retaliate_aim=True)),
                    ('wind17',dict(windup=17/30)),('wind17_center',dict(windup=17/30,nerve_splash=1.3)),
                    ('center_no_cancel',dict(nerve_splash=1.3,retaliate_cancel=False))]:
        b=Probe(p)
        b.cfg.update(cfg)
        runs[key]=finish(b)
    # Paired sensitivity, no new rules in the simulator. Restore policy after
    # the observed cast window. Each displacement follows the current path.
    prefix=Probe(p)
    prefix.run(119.55,pause=104.6)
    rows=[]
    logs={}
    for cancel in (True,False):
        m=prefix.fork(p)
        m.cfg['retaliate_cancel']=cancel
        if m.run(119.55,pause=108.57) is not m:raise RuntimeError(m.errors)
        m.cfg['retaliate_cancel']=True
        for writer in (0,.8,1,1.2):
            for lead in (0,.05,.2,.4):
                for radius in (1.3,1.6):
                    b=m.fork(p)
                    b.cfg['nerve_splash']=radius
                    for e in b.visible():
                        if e['name']=='挟潮・来':offset(e,writer)
                        if e['name']=='浪裏玄跳' and e['pos'][1]<1:offset(e,lead)
                    row=finish(b)
                    rows.append(dict(cancel=cancel,writer=writer,lead=lead,radius=radius,**row))
                    if (writer,lead,radius) in [(0,0,1.6),(1,.2,1.3),(1,.2,1.6)]:
                        logs[str((cancel,writer,lead,radius))]=[e for e in b.log if e['t']>=104 and
                            (e['event'] in ('nerve','burst','capture','cancel','writer_aim') or
                             e['event']=='attack' and e['name']==r6.TRAG or
                             e['event']=='hit' and '彷徨の檻' in str(e.get('target')))]
    return dict(full=runs,diagnostic=rows,logs=logs)

if __name__=='__main__':
    paths=sorted((OUT/'observed').glob('G3A??.json'))
    with ProcessPoolExecutor(max_workers=4) as pool:
        data=dict(zip([p.stem for p in paths],pool.map(replay,paths)))
    for k in next(iter(data.values()))['full']:
        print(k,[(r.get('first'),r.get('fish'),r.get('empty')) for r in [v['full'][k] for v in data.values()]])
    for n,v in data.items():
        print(n,Counter((r['cancel'],r['radius']) for r in v['diagnostic'] if r.get('fish')),
              sum(r.get('states',[None])[-1]==[6,2] for r in v['diagnostic']))
    r6.save(OUT/'trago_p2_log.json', {n:v.pop('logs') for n,v in data.items()})
    r6.save(OUT/'trago_p2.json',data)

