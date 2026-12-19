from lab import *
if __name__=="__main__":
    compare((dict(jump_in_area=a,jump_range=n,jump_priority=j,drone_pulse=d,jump_flight=f)
          for a,n,j,d,f in product((False,True),(1.5,2),(0,1),(False,True),(0,.1,.25,.5))),"chain")

