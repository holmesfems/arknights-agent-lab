from lab import *
if __name__=="__main__":
    compare((dict(fly_gate=f,spawn_interval=s,stone_occupancy=o,stage=dict(write_radius=w))
             for f,s,o,w in product((0,.3),(0,1/30,.1,.3,.4,.5),(.15,.2),(.2,.71))),"movement",tuple(observations(DEV)))

