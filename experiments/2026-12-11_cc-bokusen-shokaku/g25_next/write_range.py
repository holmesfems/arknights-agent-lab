from lab import *
if __name__=="__main__":
    compare((dict(jump_in_area=True,jump_priority=j,jump_flight=f,nerve_splash=n,
                  reach=r,stage=dict(write_radius=w),retaliate_cancel=x)
             for n,r,w,x,(j,f) in product((1.2,1.3,1.5),(.15,.2,.25,.3),(.2,.71),(False,True),((1,.1),(0,0),(0,.1)))),"write_range",("D02","A04"))

