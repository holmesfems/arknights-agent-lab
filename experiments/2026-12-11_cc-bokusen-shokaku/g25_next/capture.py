from lab import *
if __name__=="__main__":
    compare((dict(jump_in_area=True,jump_priority=j,jump_flight=f,nerve_splash=n,
                  cage_center=c,cage_spread=r,cage_target=x)
             for n,c,r,x,(j,f) in product((1.2,1.3,1.5),(.2,.3,.35,.4,.45),(.14,.5),(False,True),((1,.1),(0,0),(0,.1)))),"capture",("D02","A04"))

