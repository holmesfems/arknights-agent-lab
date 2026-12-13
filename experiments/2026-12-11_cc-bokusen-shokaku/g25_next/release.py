from lab import *
if __name__=="__main__":
    compare((dict(cage_spread=p,retaliate_aim=r,retaliate_cancel=c,attack_block_radius=n)
          for r,p,c,n in product((False,True),(0,.14,.3,.5),(True,False),(.5,.6,.69,.7,.8))),"release")

