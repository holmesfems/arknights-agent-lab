from lab import *
BASE=dict(additive=False,trago_potential=3,retaliate_cancel=True,jump_in_area=True,
          ally_windup=.4,stage=dict(cage_seals=False))
if __name__=="__main__":
    compare((dict(BASE,jump_priority=j,jump_flight=f,nerve_splash=n,cage_center=c,
                  windup=w,retaliate_aim=r)
             for n,j,f,c,w,r in product((1.2,1.3,1.5),(0,1),(0,.1,.25),(.3,.71),(.3,.5,.7),(False,True))),"potential",("D02","A04"))

