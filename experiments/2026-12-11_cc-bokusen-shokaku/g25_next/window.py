from lab import *
if __name__=="__main__":
    compare((dict(entry_radius=r,entry_window=t,fly_interval=f)
             for r,t,f in product((.14,.2,.3,.4,.71),(.3,.5,1,2,3,30),(0,.4))),"window",tuple(observations(DEV)))

