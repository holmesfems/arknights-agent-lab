from lab import *
if __name__=="__main__":
    compare((dict(jump_in_area=a,jump_priority=j,jump_flight=f,nerve_splash=n,trago_potential=p,additive=t,retaliate_cancel=r)
             for a,j,f,n,p,t,r in product((False,True),(0,1),(0,.1),(1,1.2,1.3,1.5,1.7),(2,3),(False,True),(False,True))),"nerve",("D02","A04"))

