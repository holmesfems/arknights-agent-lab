from own340_sim.fishtrial import *
if __name__=='__main__':
 cases={str(t):((t,261.8,264),[(267,2)]) for t in (252.1,252.25,252.3,252.35,252.4,252.5,252.6,252.7)}
 cases['one']=((252.3,261.8,264),one)
 batch(cases,range(3000,3012),'fishgrid.json')
