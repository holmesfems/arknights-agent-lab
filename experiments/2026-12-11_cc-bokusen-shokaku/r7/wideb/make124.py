"""Translate the middle of keep128 to the actual 1x card layout and gauge."""
from search119 import read,save
def make():
    p=read('live117')
    s=p['steps']
    def get(key):
        return next(e for e in s if e['id']==key)
    def sync(key,t,ms,lo=None,hi=None):
        x=get(key)
        x['ms']=ms
        x['sync']['target']=t
        if lo is not None:x['sync']['range']=[lo,hi]
    # A119 first two skills, keeping stone4 and stone5 at the same times.
    s.insert(s.index(get('trago_s3')),dict(id='aim119',op='run',ms=550))
    get('gap5')['ms']=3500
    get('to_trago')['ms']=4190
    get('to_cut2')['ms']=810
    # In the live game the Bagpipe throw has reliably landed around 152.4.
    # Keep the reaction step. Move the gate before the occupied A119 frame.
    sync('wait_recall',158,2900)
    sync('to_single_gate',158.6,600,157,158.5)
    sync('to_pair',162,3400,158,161)
    get('third_drone').update(tx=1033,ty=209)
    sync('wait167',165.5,3500)
    sync('to_trago3',174.39,8890)
    sync('to_right',180.3,5800)
    get('right_drone').update(tx=1125,ty=274)
    get('to_mantra2')['ms']=2090
    sync('to_ines6',186.39,3890,181,186.3)
    sync('late_wait0',190,3500,185,189.9)
    get('late_wait1')['ms']=8200
    # Check the cards and drone availability before continuing.
    stop=s.index(get('edge196'))+1
    p['steps']=s[:stop]
    return p
if __name__=='__main__':save('live124',make())
