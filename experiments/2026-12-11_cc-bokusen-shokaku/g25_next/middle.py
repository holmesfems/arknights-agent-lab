from lab import *
if __name__=="__main__":
    compare((dict(jump_in_area=a,jump_priority=j,jump_flight=f,retaliate_aim=r,cage_spread=c,precise_impacts=p,attack_block_radius=b)
             for a,j,f,r,c,p,b in product((False,True),(0,1),(0,.1,.25),(False,True),(0,.14),(False,True),(.69,.75))),"middle",("D02","A04"))

