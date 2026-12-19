from lab import *
if __name__=="__main__":
    compare((dict(cage_radius=c,nerve_splash=n,stone_occupancy=o,retaliate_aim=a,coin_interval=2,coin_windup=1,coin_projectile=.6)
             for c,n,o,a in product((0,.55,.6,.7),(1.4,1.5,1.6,1.7),(.15,.2),(False,True))),"cohort",tuple(observations(DEV)))

