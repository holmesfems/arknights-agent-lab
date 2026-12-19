from lab import *
if __name__=="__main__":
    compare((dict(jump_in_area=True,jump_priority=1,jump_flight=.1,nerve_splash=n,
                  ground_layers=g,slow_cap=l,block_soldier=b,cage_radius=c,stone_delay=d)
             for n,(g,l),b,c,d in product((1.2,1.3,1.5),((1,0),(0,0),(0,3)),(False,True),(0,.7), (1,1.25,1.5))),"ground",("D02","A04"))

