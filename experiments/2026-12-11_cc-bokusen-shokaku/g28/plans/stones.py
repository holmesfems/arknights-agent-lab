"""Pre-register velocity predictions using only Q/R simulation, no recorded scores."""
import study as s
import sys
def main(m):
    s.setup(m)
    out={}
    for name in ('pair','single'):
        p=s.read(s.HERE/'center.json')
        a=next(e for e in p['events'] if e.get('value')=='Stone')
        p['events']=[e for e in p['events'] if e['t']<28 and e.get('value')!='Stone']+[dict(a,t=28)]
        if name=='single':p['events']+=[dict(a,t=28.65,value='RemoveStone',pos=[9,4],cost=0)]
        s.save(name+'.json',p)
        for mode,model in [('default',{}),('aircap',dict(stone_layers=1,paired_slow=0,trap_radius=.5)),('product',dict(stone_layers=1,paired_slow=1,trap_radius=.5))]:
            x=s.engine.simulate(dict(p,model=model),43,samples=[28.2,29.6,32.5,33.5,34.5,35.5,36.5,37.5])
            assert x['valid'],x['errors']
            stone=[e for e in x['log'] if e['event']=='stone']
            assert len(stone)==(1 if name=='single' else 2)
            points={f['t']:f['enemies']['0']['pos'] for f in x['frames']}
            speed=round((points[34.5][0]-points[32.5][0])/2,4)
            out[name+'_'+mode]=dict(stone=stone,points=points,speed=speed)
            print(name,mode,speed)
    s.save(m+'_stone.json',out)
if __name__=='__main__':main(sys.argv[1])
