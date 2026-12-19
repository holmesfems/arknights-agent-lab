"""Offline JP MuMu. Execute from this folder with MuMu stopped."""
from cat_tables8 import Table
from apk_cat8 import collect,bundles
from motion920 import b,obs,sources,json,Path,pkg,subprocess
def entries(d,t,k):
    return [d.ptr(i) for i in d.vector(d.field(t,k))]
def board(d,v,i):
    out={}
    for z in entries(d,v,i):
        name=d.string(d.field(z,0))
        fields=d.cols(z)
        out[name]=round(d.num(fields[1],'f'),6) if fields[1] else d.string(d.field(z,2))
    return out
if __name__=='__main__':
    c=Table('character_table')
    s=Table('skill_table')
    tok=c.table['token_10054_phatm2_encdool']
    talent=entries(c,entries(c,tok,32)[0],0)[0]
    phase=entries(c,tok,29)[-1]
    attrs=c.cols(c.field(entries(c,phase,3)[-1],1))
    stats=dict(cost=c.num(attrs[4]),redeploy=c.num(attrs[9]),range=c.string(c.field(phase,1)),talent=board(c,talent,6))
    for key in ('skchr_phatm2_2','sktok_phatm2_encdool_2'):
        stats[key]=board(s,entries(s,s.table[key],3)[-1],8)
    for o in obs(bundles[0]):
        if o.type.name=='TextAsset' and o.peek_name().endswith('encdool.skel'):
            anim=json.loads(subprocess.check_output([r'C:/Program Files/nodejs/node.exe','g28/motion/spine.cjs'],input=o.read().m_Script.encode('utf8','surrogateescape')))
            stats['frames30']={a['name']:{k:round(t*30) for k,t in a['events']} for a in anim if a['events']}
    keys=set('_interval _firstPeriod _immediatelyReach _checkReachableToOwner _avoidObstacleLike _filterAbnormalImmune _abnormalFlagImmune _postFilter _limitTargetNum _maxTargetKey _waitForAttackEvent _animKey _timeMode _preDelay _cooldown _targetMotion _ignoreHitRange _stopAfterMaxHit'.split())
    for ab in bundles[:3]:
        for k,v in collect(ab):
            if k.startswith(('projectile_token_phatm2_encdool_logic','projectile_chr_phatm2_s2[boom]','sktok_phatm2_encdool_2/Boom')):
                fields={a:round(z,6) if isinstance(z,float) else z for a,z in v.items() if a in keys}
                if fields:stats.setdefault(k,{}).update(fields)
    Path('cat8_jp.json').write_text(json.dumps(dict(package=pkg,version=b.man['versionId'],sources=sources,stats=stats),indent=2),encoding='utf8')
    print(stats['talent'],stats['frames30'],stats['sktok_phatm2_encdool_2'])
