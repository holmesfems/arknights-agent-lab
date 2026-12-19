from next920 import *
base=json.loads(Path('ethan_validation.json').read_text('utf8'))[0]['key']
def gate(x):
    tile,et,it,place,at=x
    k=[base[0],89,tile,et]
    p=extend(k)
    p['events'] += [skill(108.3,ASH),ret(108.8,ASH),skill(at,ASC,2),
                    dep(it,INES,*place),skill(it+.15,INES,2)]
    p['events'].sort(key=lambda a:a['t'])
    return p
def assess(arg):
    key,seed=arg
    return outcome(run13(gate(key),seed))
if __name__=='__main__':
    tiles=[(4,2,'up'),(3,1,'right'),(6,1,'left'),(7,1,'left')]
    places=[(5,0,'left'),(5,0,'right'),(3,0,'right'),(6,0,'left'),(6,1,'left')]
    keys=list(itertools.product(tiles,[0,2.5],[109.1,112.2,113.4,114.4],places,[110.1]))
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows=stage(pool,keys,[31],assess,'gate_screen')
        finalists=stage(pool,[r['key'] for r in rows[:8]],range(32,40),assess,'gate_selection')
        winner=finalists[0]['key']
        stage(pool,[winner],range(2000,2100),assess,'gate_holdout')
        Path('gate_plan.json').write_text(json.dumps(gate(winner),ensure_ascii=False,indent=2),encoding='utf8')
