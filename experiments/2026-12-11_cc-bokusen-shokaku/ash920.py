from early920 import *
def opening(mt=(2,2),tr=(4,1),wt=(1,1),t=17.1,w=12,st=12.3):
    p=early()
    e=p['events']
    e[5].update(pos=[3,0],facing='down')
    e[-1]['pos']=list(mt)
    e+=[dep(7,TRAG,*tr),ret(9.7,CLOSURE),ret(10,INES),skill(11,MANTRA),skill(t,TRAG),dep(w,WANG,*wt)]
    e += [stone(round(st+i*4.1,2),9,5 if st+i*4.1<37 else 3) for i in range(8)]
    e.sort(key=lambda a:a['t'])
    return p
if __name__=='__main__':
    b=report(opening())
    print([l for l in b.stage.events if l['op'] not in ('swim','dive')][:15])
