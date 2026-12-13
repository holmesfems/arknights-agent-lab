from lab import *
if __name__=="__main__":
    compare((dict(jump_in_area=True,jump_priority=1,jump_flight=.1,nerve_splash=n,
                  dynamic_speed=d,swing_scaled=r,windup=w,retaliate_cancel=x,gate_delay=g)
             for n,d,r,w,x,g in product((1.2,1.3),(False,True),(False,True),(.3,.5,.7,.9),(False,True),(.2,.3,.4))),"speed",("D02","A04"))

