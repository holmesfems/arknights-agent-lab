"""Approximate Ascalon E1 skill 2. No credited dodge or death chain."""
from routes import HZ, table, values
from climate import offsets

ASC='アスカロン'


def card():
    unit='char_4132_ascln'
    data=table('character_table')[unit]
    phase=data['phases'][1]
    attrs=phase['attributesKeyFrames'][-1]['data']
    talent=next(t for t in data['talents'][0]['candidates'] if t['unlockCondition']['phase']=='PHASE_1')
    skill=table('skill_table')[data['skills'][1]['skillId']]['levels'][6]
    params=values(skill['blackboard'])
    sp=skill['spData']
    return dict(id=unit,level=phase['maxLevel'],cost=19,hp=1880,atk=824,armor=355,res=20,block=attrs['blockCnt'],
                position='MELEE',interval=attrs['baseAttackTime'],kind='physical',targets=999,range=offsets(phase['rangeId']),
                talent=values(talent['blackboard']),basis='#862 1593/763/323 × 1.18/1.08/1.10, no evasion credit',
                skill=dict(slot=2,delay=sp['spCost']-sp['initSp'],need=sp['spCost'],duration=skill['duration'],
                           atk=params['atk'],slow=-params['move_speed']))


def use(u,t,enemies,note,activate):
    if t<u.trigger or t<getattr(u,'ice',0) or u.dot:
        return
    targets=[e for e in enemies if e.pos in u.area and not e.spec.air and e.hp>0]
    if len(targets)<2 and not any(e.spec.hit_count or e.hp>=5000 for e in targets):
        return
    sk=u.s['skill']
    u.active=t+sk['duration']*HZ
    u.trigger=u.active+sk['need']*HZ
    note('skill',u.name,[e.i for e in targets])
    activate(u)


def stack(u,t,e):
    if e.hp<=0 or e.spec.air:
        return
    talent=u.s['talent']
    if not hasattr(e,'poison'):
        e.poison=[]
        e.dot_next=t+HZ
        e.acc=0
    e.poison=[x for x in e.poison if x>t]+[t+talent['debuff_duration']*HZ]
    e.poison=e.poison[-int(talent['max_stack_cnt']):]


def pulse(u,t,e,hit,power,buff,credit=True):
    if not u or e.spec.air or getattr(e,'airborne',False):
        return
    talent=u.s['talent']
    n=0
    active=t<u.active
    if getattr(e,'poison',None):
        n=sum(x>=t for x in e.poison)
        if n and t>=e.dot_next:
            # At most one hit per second against damage-count objects.
            if credit or not e.spec.hit_count:
                atk=u.s['atk']*(buff+u.s['skill']['atk']*active)
                hit(e,atk*power*n*talent['atk_ratio'],'arts',u.name,False)
            e.dot_next=t+HZ
    in_range=e.pos in u.area and active
    if n or in_range:
        e.move_scale=(1+n*talent['move_speed'])*(1-u.s['skill']['slow']*in_range)
    else:
        e.move_scale=1.


def skip_step(e):
    scale=getattr(e,'move_scale',1.)
    if scale>=1.:
        return False
    e.acc=getattr(e,'acc',0)+max(.1,scale)
    if e.acc<1.:
        return True
    e.acc-=1.
    return False
