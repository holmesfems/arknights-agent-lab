from lab import *
if __name__=='__main__':
    compare((dict(trago_potential=p,additive=a,retaliate_cancel=c,retaliate_aim=r,mag_last=g) for p,a,c,r,g in product((2,3),*[ (True,False)]*4)), "traits",tuple(observations(DEV)))
