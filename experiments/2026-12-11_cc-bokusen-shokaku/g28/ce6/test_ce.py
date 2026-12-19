import unittest
from stage import schedule,load,tick
from combat import CE
from audit import compare
from event_audit import samples,summary
from intercept import run as intercept

class Replay(unittest.TestCase):
    def test_pre_move_tracking(self):
        sim=CE(pre_move_tracking=True)
        sim.f=7
        target=dict(key=next(iter(sim.points['contacts'])),pos=(2.,1.),
                    previous_pos=(2.1,1.),_guide_frame=7)
        self.assertEqual(sim.shot_point(target)[0],2.1)
        self.assertEqual(sim.shot_point(target,True)[0],2.)
        self.assertEqual(target['pos'],(2.,1.))
        sim.f+=1
        self.assertEqual(sim.shot_point(target)[0],2.)
        del target['_guide_frame']
        self.assertEqual(sim.shot_point(target)[0],2.)
        self.assertFalse(CE().pre_move_tracking)

    def test_guidance_replay(self):
        from volley_audit import PROJECTED,run_chart
        current=run_chart(PROJECTED,22)
        earlier=run_chart(dict(PROJECTED,pre_move_tracking=True),22)
        def frames(result,kind):
            return [e['frame'] for e in result['log']
                    if e.get('name')=='horn' and e['event'] in kind]
        self.assertEqual(frames(current,('launch',)),frames(earlier,('launch',)))
        impacts=('impact','ground_impact')
        a,b=frames(current,impacts),frames(earlier,impacts)
        self.assertEqual(len(b),47)
        self.assertEqual((a[12],b[12]),(1437,1438))
        self.assertEqual(a[31],b[31])
        self.assertEqual((earlier['kills'],earlier['leaks'],earlier['frame']),(41,0,5219))

    def test_facing_point(self):
        for face,expected in zip(('up','right','down','left'),
                                 ((3,1),(4,2),(3,3),(2,2))):
            self.assertEqual(CE.facing_point(dict(pos=(3,2),face=face),1),expected)
        self.assertFalse(CE().s2_forward)

    def test_snapshot_exit(self):
        from facing_audit import FACING,SNAPSHOT,predict
        prior=predict(FACING,3)
        after=predict(SNAPSHOT,3)
        self.assertEqual(after[:-1],prior)
        self.assertEqual(len(after),53)
        self.assertEqual(after[-1],(5715,5724))
        self.assertEqual(predict(SNAPSHOT,0),predict(FACING,0))

    def test_forward_height(self):
        from tail_audit import FORWARD,predict
        self.assertIsNone(CE().horn_forward_height)
        for height in (-.5,float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                CE(horn_forward_height=height)
        tail=predict(FORWARD,3)
        self.assertEqual(tail[-3:],[(5608,5626),(5644,5659),(5715,5725)])
        self.assertEqual(predict(FORWARD,1)[46],(5240,5264))
        self.assertEqual(len(predict(FORWARD,0)),47)

    def test_ling_lost_target_and_buff_order(self):
        from ling_order import trial,trace
        log=trial()
        row=trace(log)
        self.assertEqual(row[3:5],[4705,4705])
        self.assertEqual(row[7:],[35,4841,33])
        self.assertLess(row[6],0)
        failed=next(e for e in log if e['event']=='launch_failed' and e['name']=='ling')
        self.assertLess(failed['frame'],failed['scheduled'])
        self.assertFalse(any(e['event']=='launch' and e['name']=='ling' and
                             e['frame']==failed['scheduled'] for e in log))
        for opts in [dict(delay=True),dict(ling_on_impact=False)]:
            later=trace(trial(**opts))
            self.assertGreater(later[6],0)
            self.assertGreater(later[8],row[8])

    def test_stun_skill_windup_and_cooldown(self):
        b=CE()
        self.assertIsNone(b.stun_profile([dict(prefabKey='other')]))
        skill=dict(prefabKey='stuncombat',spCost=1,blackboard=[dict(key='stun',value=.5)])
        a=dict(id=1,attacks=1,post=9,stun_profile=b.stun_profile([skill]))
        u=dict(name='defender',hp=10,wind=(23,[1]),next=56,stun=0)
        b.f=20
        b.stun_hit(a,u)
        self.assertEqual(u['wind'],(23,[1]))
        a['attacks']+=1
        b.stun_hit(a,u)
        self.assertIsNone(u['wind'])
        self.assertEqual((a['recover'],u['next'],u['stun']),(29,56,35))
        self.assertEqual(b.log[-2]['event'],'interrupted')
        self.assertEqual(b.log[-2]['scheduled'],23)
        u.update(stun=48,hp=0)
        b.stun_hit(a,u)
        self.assertEqual(u['stun'],48)

    def test_stun_recovery(self):
        from stun_audit import replay
        actual=replay()
        self.assertEqual(actual['duration'],210)
        self.assertEqual(actual['hits'],[4437,4543,4649,4827])
        self.assertEqual(actual['blocks'],[4408,4798])
        self.assertEqual(actual['first_move']-actual['hits'][2],29)
        self.assertLess(replay(None)['hits'][-1],actual['hits'][-1])

    def test_source_attack_phase(self):
        # Perturb a live source between release and impact. Keep the target
        # unblocked and unarmored so only the ATK sampling rule can vary.
        def round_trip(key,full=False,replace=False):
            b=CE()
            actor=dict(name=key,key=key,p={'atk':100},pos=(0,0),face='right',ammo=2)
            target=dict(id=1,pos=(3,0),key=next(iter(b.radii)),block=None,
                        p={'def':0,'magicResistance':0},hp=5000)
            b.units[key]=actor
            b.enemies[1]=target
            if key=='horn':b.active[key]=60
            b.release(actor,target,full)
            _,_,_,(_,source,profile,saved,targets)=b.flights.pop()
            if replace:b.units[key]=dict(actor,p={'atk':900})
            actor['p']['atk']=200
            b.active.clear()
            b.impact(source,profile,saved,targets[0])
            sample=next(e for e in b.log if e['event']=='power_sample')
            return sample['phase'],5000-target['hp']
        for key,full,replace,phase,amount in [
            ('ling',False,False,'impact',200),
            ('ling',False,True,'release_fallback',100),
            ('horn',False,False,'impact',200*1.31*3),
            ('horn',True,False,'release',100*1.31*3*2)]:
            result,value=round_trip(key,full,replace)
            self.assertEqual(result,phase)
            self.assertAlmostEqual(value,amount)

    def test_overlap_contact_does_not_add_an_attack(self):
        from upper_audit import simulate
        before,r0=simulate({},0)
        after,r1=simulate(dict(overlap_contact=True),0)
        self.assertEqual([k for k in before if before[k]!=after[k]],[(1,3),(1,4)])
        self.assertEqual(after[1,3],(605,4.5,618))
        self.assertEqual(after[1,4],(605,4.5,664))
        for kind in ('kill','launch','death'):
            self.assertEqual([e for e in r0['log'] if e['event']==kind],
                             [e for e in r1['log'] if e['event']==kind])

    def test_windup_contact_counterexample(self):
        from upper_audit import simulate
        events,r=simulate(dict(wind_contact=True),1)
        self.assertEqual(events[1,1][2],519)
        self.assertEqual([e['frame'] for e in r['log'] if e['event']=='damage'
                          and e['target']=='ling'],[4829])
        self.assertFalse(CE().wind_contact)

    def test_indicator_projection(self):
        from stage import indicators
        action=dict(actionType='SPAWN',preDelay=5,interval=2,count=3,
                    routeIndex=0,autoPreviewRoute=True)
        info=dict(actionType='DISPLAY_ENEMY_INFO',preDelay=1,routeIndex=1)
        level=dict(waves=[dict(preDelay=2,fragments=[
            dict(preDelay=0,actions=[action]),dict(preDelay=1,actions=[info])])])
        marks=indicators(level)
        self.assertEqual([(x['kind'],x['nominal']) for x in marks],
                         [('preview',210),('info',390)])
        data=load()
        with self.assertRaisesRegex(ValueError,'source mismatch'):
            list(schedule(dict(data,source_sha256=['wrong']),'indicators'))
        events=list(schedule(data,'indicators','reverse'))
        self.assertEqual(sorted(x['index'] for x in events),list(range(len(data['spawns']))))
        self.assertEqual(events[0]['frame'],152)
        self.assertEqual(events[-1]['frame']-data['spawns'][-1]['frame'],
                         len(events)-1+events[-1]['fragment']+9)
        self.assertEqual(CE().actions,CE(policy='fragment',initial=5).actions)

    def test_preview_dispatch(self):
        import stage,json
        data=load()
        marks=json.loads((stage.HERE/'indicators.json').read_text())['marks']
        ties={m['nominal']-3*stage.HZ for m in marks if m['kind']=='preview'}
        popup,=[m['nominal'] for m in marks if m['kind']=='info']
        def frames(mode):
            return {e['index']:f for f,ops in CE(policy=mode).actions.items()
                    for op,e in ops if op=='spawn'}
        base,split,double=map(frames,('indicators','split_preview','double_info'))
        for j,e in enumerate(data['spawns']):
            self.assertEqual(split[j]-base[j],int(e['frame'] in ties))
            self.assertEqual(double[j]-split[j],int(e['frame']>popup))

    def test_midpoint_order(self):
        from stage import midpoint_order
        source=[(t,i) for i,t in enumerate([0,0,12,12,6,6])]
        self.assertEqual([i for t,i in midpoint_order(source)],[1,0,4,5,2,3])
        self.assertEqual(source[0],(0,0))
        self.assertEqual(midpoint_order([]),[])
        data=load()
        seq=list(schedule(data,'split_preview','midpoint'))
        original=list(schedule(data,'split_preview','reverse'))
        self.assertEqual([e['frame'] for e in seq],[e['frame'] for e in original])
        self.assertEqual(sorted(e['index'] for e in seq),list(range(len(seq))))
        from compare_spawn import rows
        refs=list(rows(data))
        measured=[refs[e['index']]['observed'] for e in seq]
        self.assertEqual(measured,sorted(measured))

    def test_shared_world_samples(self):
        b=CE(shared_scan=True)
        for f,sample in [(10,7),(11,7),(12,7),(13,10)]:
            b.f=f
            self.assertEqual(b.prior_sample({'recent':tuple(range(f-5,f))}),sample)
            self.assertEqual(b.prior_sample({'recent':(f-1,)}),f-1)
        with self.assertRaises(ValueError):CE(idle_contact=True)

    def test_idle_poll_replay(self):
        from paired_contact import CASES
        from holdout import prefix
        opts=dict(CASES['contact'],ties='midpoint',shared_scan=True)
        for idle in [False,True]:
            b,_=prefix(3,idle_contact=idle,**opts)
            log=b.run_frames()['log']
            unit='soul1@(6, 1)'
            blocks=[e['frame'] for e in log if e['event']=='block' and e['name']==unit]
            self.assertEqual(blocks,[4878,5241] if idle else [4876,5242])
            first=next(e for e in log if e['event']=='attack' and e['source']==unit)
            self.assertEqual(first['start'],blocks[0]+(3 if idle else 2))
            self.assertEqual(first['launch']-first['start'],9)
        result,_=compare(dict(opts,idle_contact=True))
        self.assertEqual((result['displayed_within1'],result['kills'],result['leaks']),(31,41,0))

    def test_range_lock_retry(self):
        for blocked,replacement in [(True,False),(False,False),(False,True)]:
            b=CE(reset_idle_scan=True)
            b.run_frames(60)
            u=next(a for a in b.units.values() if a['key']=='soul1')
            u['next']=b.f
            b.spawn(dict(b.data['spawns'][0],index=0))
            e=b.enemies[0]
            e.update(pos=u['pos'],previous_pos=u['pos'],block=u['name'] if blocked else None)
            b.actor(u,False)
            self.assertEqual(u['range_lock'],not blocked)
            b.enemies.clear()
            b.f+=1
            b.actor(u,False)
            self.assertIsNone(u['wind'])
            self.assertEqual(u['next'],b.f)
            b.f+=1
            if replacement:b.enemies[1]=dict(e,id=1)
            b.actor(u,False)
            if replacement:
                self.assertEqual(u['wind'][1],[1])
            else:
                self.assertEqual(u['next'],b.f+b.summon_period+int(not blocked))
            self.assertNotIn('reset_if_empty',u)

    def test_projected_muzzle(self):
        from math import dist
        b=CE(volley_lateral=.25,height_planar=.5,same_tick_operators=True)
        for face,point in [('right',(3,1.75)),('left',(1,2.25)),
                           ('up',(1.75,1)),('down',(2.25,3))]:
            self.assertEqual(b.volley_point(dict(pos=(2,2),face=face)),point)
        self.assertAlmostEqual(dist((2,2,0),b.project_height(2,2,.7)),.7)
        self.assertFalse(b.defer_retry('ling'))
        self.assertTrue(b.defer_retry('soul1'))
        for setting in [dict(height_planar=1.2),dict(volley_lateral=float('nan')),dict(s2_offset=-1)]:
            with self.assertRaises(ValueError):CE(**setting)

    def test_projected_replay(self):
        from volley_audit import PROJECTED,run_chart
        from event_audit import samples_from_log
        from horn_audit import reviewed
        from summon_audit import samples as melee
        from audit import observations
        r=run_chart(PROJECTED,22)
        log=r['log']
        self.assertEqual((r['kills'],r['leaks'],r['frame']),(41,0,5219))
        visible={e['frame']:e['count'] for e in log if e['event']=='kill'}
        self.assertEqual(list(visible.values()),[n for _,f,n in observations()])
        for (_,f,_),p in zip(observations(),visible,strict=True):
            self.assertLessEqual(abs(f-p),1)
        for row in [*samples_from_log(log),*melee(log),*melee(log,True)]:
            self.assertLessEqual(abs(row[4]-row[3]),1,row)
        hits=[e['frame'] for e in log if e.get('name')=='horn'
              and e['event'] in ('impact','ground_impact')]
        for p,obs in zip(hits,reviewed(True),strict=True):
            self.assertLessEqual(abs(p-obs[-1]),1)
        for skip,end in [(1,5832),(3,6012)]:
            r=run_chart(PROJECTED,22,skip)
            self.assertEqual((r['kills'],r['leaks'],r['frame']),(40,1,end))

    def test_damage_overlay(self):
        import numpy as np
        from takeover import health_columns
        strip=np.array([[[218,189,117],[230,215,184],[74,63,20],[15,10,240]]]*4,
                       dtype=np.uint8)
        strip[0,0]=0
        strip[1,1]=[218,189,117]
        self.assertEqual(health_columns(strip).tolist(),[True,False,False,False])

    def test_deferred_block_target(self):
        from holdout import prefix
        opts=dict(block_poll=True,poll_window=True,contact_wait=True)
        for defer in (False,True):
            battle,_=prefix(3,defer_block_target=defer,**opts)
            r=battle.run_frames()
            block=next(e for e in r['log'] if e['event']=='block' and e['name']=='horn')
            attack=next(e for e in r['log'] if e.get('clip')=='Skill_2_A_Loop')
            self.assertEqual(attack['start']-block['frame'],battle.scan_period if defer else 0)
            self.assertEqual(attack['launch']-attack['start'],10)
            self.assertEqual((r['kills'],r['leaks'],r['frame']),(40,1,6012))
        self.assertEqual(CE(**opts).run_frames(),CE(defer_block_target=True,**opts).run_frames())
        b=CE(defer_block_target=True)
        b.f=10
        u=dict(key='soul1',name='test',area={(0,0)})
        e=dict(id=0,key=next(iter(b.radii)),remaining=1,block='test',joined=10,pos=(1,0))
        b.enemies={0:e}
        self.assertEqual(b.acquire(u),[])
        e['pos']=(0,0)
        self.assertEqual(b.acquire(u),[e])
        e['pos']=(1,0)
        b.f+=1
        self.assertEqual(b.acquire(u),[e])

    def test_compressed_summon(self):
        from holdout import prefix
        for enabled,period in [(False,26),(True,25)]:
            log=prefix(3,summon_compression=enabled)[0].run_frames()['log']
            hits=[e for e in log if e.get('source')=='soul1@(6, 1)' and e['event']=='attack']
            first=hits[:9]
            self.assertEqual(len(first),9)
            self.assertEqual([x['launch']-x['start'] for x in first],[9 if enabled else 10]*9)
            self.assertEqual([b['start']-a['start'] for a,b in zip(first,first[1:])],[period]*8)
            self.assertEqual(hits[-1]['launch']-hits[-1]['start'],11)
        for skip in (0,1):
            def outcome(setting):
                r=prefix(skip,summon_compression=setting)[0].run_frames()
                return [(e['event'],e['frame'],e.get('id')) for e in r['log']
                        if e['event'] in ('death','kill','leak')]
            self.assertEqual(outcome(True),outcome(False))

    def test_poll_window(self):
        from holdout import predict
        from tie_audit import OBS
        opt=dict(block_poll=True,poll_window=True,contact_wait=True)
        with self.assertRaises(ValueError):CE(poll_window=True)
        log=CE(**opt).run_frames()['log']
        shots=[e for e in log if e['event']=='launch' and e['name']=='horn']
        self.assertEqual({n:shots[n-1]['pos'][1] for n in OBS},OBS)
        self.assertEqual(compare(opt)[0]['displayed_within1'],31)
        self.assertEqual(summary(list(samples(**opt)))['ally_damage']['within1'],14)
        before=[e for e in log if e['event']=='attack' and e['targets']==['soul1@(5, 4)']]
        sequence=[e for e in before if e['frame']>4400]
        self.assertEqual([e['start']-e['frame'] for e in sequence],[1,0,0])
        trial=predict(1,**opt)
        self.assertEqual((trial['kills'],trial['leaks'],trial['frame']),(40,1,5832))

    def test_contact_poll(self):
        from tie_audit import OBS
        from holdout import predict
        for block,rank,expected in [(False,False,5),(False,True,6),(True,False,7),(True,True,8)]:
            opt=dict(block_poll=block,rank_poll=rank)
            result=CE(**opt).run_frames()
            shots=[e for e in result['log'] if e['event']=='launch' and e['name']=='horn']
            self.assertEqual(sum(shots[n-1]['pos'][1]==y for n,y in OBS.items()),expected)
            self.assertEqual((result['kills'],result['leaks'],result['frame']),(41,0,5219))
            if block:
                deployed={e['frame'] for e in result['log'] if e['event']=='deploy'}
                self.assertTrue(all(e['frame']%3==1 or e['frame'] in deployed
                    for e in result['log'] if e['event']=='block'))
        h=predict(1,block_poll=True)
        self.assertEqual((h['kills'],h['leaks'],h['frame']),(40,1,5832))
        self.assertEqual(CE().run_frames(),CE(block_poll=False,rank_poll=False).run_frames())

    def test_last_round_recovery(self):
        from holdout import prefix
        before=prefix(1,reset_on_empty=False)[0].run_frames()
        battle,_=prefix(1)
        result=battle.run_frames()
        log=result['log']
        empty,=[e for e in log if e['event']=='empty']
        shots=[e for e in log if e.get('source')=='horn' and e['event']=='attack']
        last=max((e for e in shots if e['launch']<=empty['frame']),key=lambda e:e['launch'])
        self.assertEqual(last['launch'],empty['frame'])
        self.assertEqual(last['end'],empty['finish'])
        self.assertEqual(empty['ready'],last['end']+battle.clips[battle.ids['horn']]['Skill_2_End'][0])
        self.assertEqual([e['launch'] for e in shots if e['clip']=='Attack_A'],[5560,5631,5702])
        self.assertEqual((result['kills'],result['leaks'],result['frame']),(40,1,5832))
        self.assertEqual([e for e in log if e['frame']<empty['frame']],
                         [e for e in before['log'] if e['frame']<empty['frame']])
        self.assertEqual(CE().run_frames(),CE(reset_on_empty=False).run_frames())

    def test_s1(self):
        c=CE()
        p=c.profiles['soul1']
        self.assertEqual(tuple(p[k] for k in ('max_hp','atk','def','cost')),(2650,594,351,9))
        result=c.run_frames()
        log=result['log']
        self.assertFalse([e for e in log if e['event']=='invalid'])
        self.assertEqual([e['name'] for e in log if e['event']=='withdraw'],['soul1@(6, 1)'])
        self.assertEqual({e['name'] for e in log if e['event']=='death'},{'soul1@(4, 1)','soul1@(4, 2)'})
        self.assertEqual((result['kills'],result['leaks'],result['dp']),(41,0,11))
        def strikes(events):
            return [e['frame'] for e in events if e['event']=='hit' and
                          e['target']==1 and e['source'].startswith('soul1')]
        self.assertEqual(strikes(CE(motion=False).run_frames()['log']),[306,345,384,423])
        self.assertEqual(strikes(log),[307,346,385,424])
        self.assertTrue(any(e.get('clip')=='Attack_NoPre' for e in log))
        self.assertTrue(any(e.get('rounds',0)>1 for e in log))
        self.assertGreater(c.units['horn']['hp'],0)
        compact=CE(trace=False).run_frames()
        self.assertEqual({k:v for k,v in result.items() if k!='log'},
                         {k:v for k,v in compact.items() if k!='log'})
        self.assertLess(len(compact['log']),len(log))

    def test_persistent_area(self):
        log=CE().run_frames()['log']
        blasts=[e for e in log if e['event']=='ground_impact']
        self.assertEqual([e['target'] for e in blasts],[1,12,13])
        for e in blasts:
            victims=[x['target'] for x in log if x['frame']==e['frame'] and x['event']=='hit' and x['source']=='horn']
            self.assertNotIn(e['target'],victims)
            if e['target']!=1:self.assertIn(e['target']+1,victims)
        self.assertTrue(all(len(e['pos'])==3 for e in log if e['event']=='flight'))

    def test_individual_events(self):
        new=summary(list(samples()))
        old=summary(list(samples(motion=False)))
        for k in ('horn_launch','horn_impact','ling_launch'):
            self.assertEqual(new[k]['matched'],new[k]['total'])
            self.assertLess(new[k]['p90'],old[k]['p90'])
            self.assertLessEqual(new[k]['maximum'],5)
        log=CE().run_frames()['log']
        times=[e['frame'] for e in log if e['event']=='launch' and e['name']=='ling']
        self.assertEqual([b-a for a,b in zip(times,times[1:]) if 4267<=a<4837],[48]*9+[42]+[32]*3)

    def test_counter_metrics(self):
        old,_=compare(dict(baseline=True))
        new,_=compare({})
        self.assertEqual((old['matched'],new['matched']),(30,31))
        self.assertLess(new['median'],old['median'])
        self.assertLessEqual(new['p90'],5)

    def test_interception(self):
        early,recorded,late=(intercept(d) for d in (-3,0,5))
        self.assertLess(early['range_margin'],0)
        self.assertIsNone(early['impact'])
        self.assertGreater(recorded['range_margin'],0)
        self.assertGreater(recorded['blast_margin'],0)
        self.assertEqual(recorded['inside'],3)
        self.assertLess(late['blast_margin'],0)
        self.assertEqual(late['inside'],2)
        self.assertAlmostEqual(recorded['x']-late['x'],5*.85/60,places=5)
        for i in [4,6]:
            self.assertEqual(intercept(initial=i)['last'],5219)

    def test_contact_timing(self):
        c=CE()
        log=c.run_frames()['log']
        self.assertEqual(set(c.radii.values()),{.1})
        hits=[e['frame'] for e in log if e['event']=='damage' and e['target']=='soul1@(6, 1)']
        self.assertEqual([b-a for a,b in zip(hits,hits[1:])],[48,60,60])
        def ling_hits(events):
            return [e['frame'] for e in events if e['event']=='damage' and e['target']=='ling']
        self.assertEqual(ling_hits(CE(tracking=False).run_frames()['log']),[4826])
        self.assertEqual(ling_hits(log),[4827])
        obs=summary(list(samples()))['ally_damage']
        self.assertEqual(obs['matched'],14)
        self.assertGreaterEqual(obs['within1'],12)
        self.assertLessEqual(obs['maximum'],2)

    def test_stop_phase(self):
        base,late_input,late_flight=intercept(4),intercept(4,1),intercept(4,0,1)
        self.assertEqual([r['inside'] for r in [base,late_input,late_flight]],[2,3,3])
        self.assertEqual(base['stop'],late_flight['stop'])
        self.assertEqual(base['impact']+1,late_flight['impact'])
        self.assertEqual(late_input['impact'],late_flight['impact'])
        self.assertEqual(intercept(-3,0,1)['rounds'],0)

    def test_reacquisition(self):
        for period in [0,-1]:
            with self.assertRaises(ValueError):CE(scan_period=period)
        new=summary(list(samples()))
        prior=summary(list(samples(tracking=False)))
        for k,maximum in [('horn_launch',1.5),('horn_impact',2),('ally_damage',1.5)]:
            self.assertLessEqual(new[k]['maximum'],maximum)
            self.assertGreater(new[k]['within1'],prior[k]['within1'])
        self.assertEqual([intercept(d)['inside'] for d in (-2,3,4)],[3,3,2])
        self.assertEqual(intercept(4,tracking=False)['inside'],3)

    def test_summon_search(self):
        from summon_audit import samples as flashes
        prior=CE(summon_scan=False).run_frames()['log']
        current=CE().run_frames()['log']
        for repeat in [False,True]:
            old,new=[summary(list(flashes(log,repeat)))['summon_flash'] for log in (prior,current)]
            self.assertEqual(new['matched'],45)
            self.assertGreaterEqual(new['within1'],35)
            self.assertLess(new['p90'],old['p90'])
        for opts in [dict(summon_margin=-.01),dict(summon_period=0)]:
            with self.assertRaises(ValueError):CE(**opts)
        m,rows=compare({})
        self.assertEqual(m['missing_updates']+m['extra_updates'],[])
        self.assertGreaterEqual(m['displayed_within1'],27)
        self.assertEqual([r[3] for r in rows if r[2] in (18,19)],[2889,2890])
        self.assertIn(18,compare(dict(retry_next_tick=False,horn_cycle=False))[0]['missing_updates'])

    def test_horn_cycle(self):
        from horn_audit import samples as horn
        for rep in (False,True):
            v5,v6=[summary(list(horn(rep,horn_cycle=cycle))) for cycle in (False,True)]
            for key in ('launch','impact'):
                self.assertEqual(v6[key]['matched'],47)
                self.assertGreater(v6[key]['within1'],v5[key]['within1'])
            self.assertEqual(v6['ammo']['within1'],19)
        self.assertEqual(compare(dict(ling_cycle=False,cancel_on_loss=False))[0]['displayed_within1'],29)
        self.assertEqual(compare(dict(cancel_on_loss=False))[0]['displayed_within1'],30)
        self.assertEqual(compare({})[0]['displayed_within1'],31)
        self.assertEqual(summary(list(samples()))['ling_launch']['within1'],31)
        self.assertEqual(compare(dict(horn_cycle=False))[0]['displayed_within1'],27)
        self.assertEqual(compare({})[0]['missing_updates'],[])
        with self.assertRaises(ValueError):CE(horn_birth=(0,1))

    def test_windup_loss(self):
        c=CE()
        c.run_frames(limit=60)
        u=c.units['soul1@(4, 2)']
        # A synthetic mid-windup target disappears. A stun must still take
        # precedence over a normal failure and preserve cooldown.
        u.update(wind=(c.f+7,[999]),next=c.f+38,stun=c.f+3)
        c.actor(u,False)
        self.assertEqual(u['next'],c.f+38)
        u['stun']=0
        c.actor(u,False)
        self.assertIsNone(u['wind'])
        self.assertEqual(u['next'],c.f)
        self.assertEqual((c.log[-1]['event'],c.log[-1]['scheduled']),('launch_failed',c.f+7))
        self.assertFalse(c.flights)

    def test_ranged_observations(self):
        from staff_audit import samples as staff
        for rep in [False,True]:
            stats=summary(list(staff(rep,True)))
            self.assertEqual(stats['normal_staff']['within1'],24)
        c=CE()
        log=c.run_frames()['log']
        self.assertTrue(any(e['event']=='launch_failed' and e['frame']<e['scheduled'] for e in log))
        # Keep the 2x S1 animation measurement separate from launch events.
        self.assertEqual(stats['s1_staff']['matched'],9)

class Scheduler(unittest.TestCase):
    def test_roster(self):
        s=load()
        self.assertEqual(len(s["spawns"]),41)
        self.assertEqual(len(s["enemies"]),5)
        self.assertEqual(s["routes"][11],[[7,4],[2,4],[2,3],[0,3]])
        self.assertTrue(all(s["routes"][x["route"]] for x in s["spawns"]))
        self.assertEqual(tick(s["options"]["costIncreaseTime"]),90)

    def test_coincident(self):
        s=dict(spawns=[dict(frame=n,fragment=f) for n,f in [(30,0),(30,0),(90,1)]])
        for mode,expected in [('nominal',[30,30,90]),('group',[30,30,91]),
                              ('unit',[30,31,92]),('fragment',[30,31,94])]:
            self.assertEqual([x["frame"] for x in schedule(s,mode)],expected)
        self.assertEqual([x['index'] for x in schedule(s,'unit','reverse')],[1,0,2])
        self.assertEqual(s['spawns'][1]['frame'],30)

