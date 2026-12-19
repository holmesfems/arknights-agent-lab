from lab import *
if __name__=="__main__":
    compare((dict(jump_in_area=a,jump_range=r,jump_priority=j,jump_flight=f,nerve_splash=1.2,cage_center=c)
             for a,r,j,f,c in product((False,True),(1,1.2,1.5,1.7,2,2.5,3),(0,1),(0,.1,.3,.5),(.3,.71))),"jump",("D02","A04"))

