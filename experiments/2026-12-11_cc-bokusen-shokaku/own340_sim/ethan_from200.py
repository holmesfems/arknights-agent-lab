from own340_sim.ethan_compare import *
def from200(i):
 s=fork34(base,prefix,218.8,lambda z:z.rng.seed(i))
 if s.t<218.8 or s.errors or s.leaks:
  return [replay(base,i,t) for t in (218.9,225)]
 return [replay(s,i+10000,t) | dict(seed=i) for t in (218.9,225)]
if __name__=='__main__':batch(from200,range(8100,8200),'ethan_from200.json')
