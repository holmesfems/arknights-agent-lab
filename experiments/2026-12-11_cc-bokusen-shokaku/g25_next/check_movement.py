from lab import *
if __name__=="__main__":
    compare((dict(mag_reset=r,mag_phase=p,mag_retro=True, no_jump_queue=j,
                   nerve_splash=n,mag_center=c)
          for r,p,j,n,c in product((False,True),(0,.5,1,1.5,2,2.5),(True,False),(1.3,1.5),(True,False))),"mag2")

