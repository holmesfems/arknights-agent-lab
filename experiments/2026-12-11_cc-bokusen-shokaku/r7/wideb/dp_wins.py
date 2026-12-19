"""Does the seven-slot opening remain affordable with release-based DP?"""
from ines_dp import Model,ProcessPoolExecutor,HERE,json
from frame_replay import FILES
def check(name):
    p=json.loads((HERE/(name+'.json')).read_text('utf8'))
    b=Model(dict(p,model={'ines_s2_dp':'launch','ines_s2_windup_f':9}))
    r=b.run(500)
    return name,b.t,b.kills,r['outcome'],b.errors[:1],b.leaks[:1]
if __name__=='__main__':
    with ProcessPoolExecutor(9) as pool:
        data=list(pool.map(check,FILES+['frames_729','frames_1266','cross_Model_1201']))
    (HERE/'dp_wins.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),'utf8')
    print([(n,t,k,r) for n,t,k,r,*_ in data])
