from lab import *
if __name__=="__main__":
    compare((dict(jump_in_area=a,jump_priority=j,jump_flight=f,nerve_splash=n,shot_travel=v,shot_windup=w,shot_range=q)
             for (a,j,f),n,v,w,q in product(((True,1,.1),(False,0,0)),(1.2,1.3,1.5),(.1,.15,.2,.25),(.2,.3,.4,.5),(0,1))),"travel",("D02","A04"))

