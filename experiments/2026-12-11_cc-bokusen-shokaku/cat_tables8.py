from motion920 import *
from baked_events import Baked
class Table(Baked):
 def __init__(self,name):
    ab=next(a for p,a,_ in r.locate(b,['excel/'+name]))
    self.d=next(o.read().m_Script.encode('utf8','surrogateescape') for o in obs(ab) if o.type.name=='TextAsset' and o.peek_name().startswith(name))
    self.table=dict(self.items(self.ptr(128),0))
 def cols(self,t):
    return r.Index.cols(self,t)
