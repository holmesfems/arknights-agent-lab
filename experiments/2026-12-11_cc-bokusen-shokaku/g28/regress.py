"""Run from the experiment directory. No device, recording or trial labels required."""
import unittest
from math import dist
import shoal as sim
from battle import ASH, INES, TRAG, CAGE, WANG, MANTRA
from battle_stage import KEY, FISH, WRITER, THIEF, HEAVY, SOLDIER
class Rules(unittest.TestCase):
    def setUp(self):
        self.b=sim.Battle(dict(events=[],loadout={TRAG:3,MANTRA:3,WANG:2,ASH:3,INES:3}),True)
        self.s=self.b.stage
    def add(self,i,name=FISH,pos=(4,3)):
        self.b.spawn(i,KEY[name],20)
        e=self.b.enemies[i]
        e.update(pos=pos,_steps=[['MOVE',(4,-1)]])
        self.s._rebuild(e)
        return e
    def test_competition(self):
        for up in (False,True):
            for diagonal in (False,True):
                self.setUp()
                e=self.add(1)
                for p,occupied in [((4,2),up),((3,2),diagonal)]:
                    if occupied:self.s._dive(self.add(len(self.b.enemies)+1,pos=p),p,0)
                self.s._dive(e,(4,3),1)
                self.s._hop(e)
                self.assertEqual(e['pos'],(3,3) if up else (4,2))
                self.assertEqual(e['hidden'],not up)
                self.assertEqual(self.s.glyphs[4,3],'Empty')
                self.assertEqual(len(self.s.swimmers),1+diagonal)
    def test_rejected_fortune_control(self):
        self.b=sim.Battle(dict(events=[],stage={'fortune_exit':True}),True)
        self.s=self.b.stage
        self.s.glyphs[3,1]='Fortune'
        a=self.add(1,pos=(3,2))
        self.s._dive(a,a['pos'],0)
        self.s._dive(self.add(2,pos=(4,2)),(4,2),0)
        self.s._hop(a)
        self.assertEqual((a['pos'],a['hidden'],self.s.glyphs[3,1]),((3,1),False,'Fortune'))
    def test_hidden(self):
        a=self.add(1)
        self.s._dive(a,a['pos'],1)
        self.b.hit(TRAG,a,500,'true')
        self.b.nerve(a,1100,{'p':{}})
        self.b.paralyze(a,2)
        self.assertEqual((a['hp'],a['nerve'],a['para']),(a['max_hp'],0,0))
        self.assertNotIn(a,self.b.visible())
        self.assertFalse(self.s.device((4,3),'Knife'))
    def test_print_lock(self):
        a=self.add(1)
        self.s._dive(a,a['pos'],1)
        effects=[]
        self.s._print(20,[a],[],effects)
        self.assertIn(dict(op='stun',id=1,amount=5),effects)
        self.assertEqual(a['_lock'],60)
    def test_cage(self):
        b=self.b
        group=[self.add(i,pos=(4+d,3)) for i,d in enumerate([0,.19,.2,.21,.35,.4,.44])]
        p=(4,3)
        b.cage(p,dict(end=35))
        c=b.units[b.cage_name(p)]
        self.assertEqual((len(c['caught']),c['p']['block'],c['expire']),(7,14,65))
        self.assertEqual([x['pos'] for x in group[:3]],[(4,3),(4.19,3),(4.2,3)])
        for x in group:self.assertLessEqual(dist(p,x['pos']),.2000001)
        b.wound(99,c,1000,'true')
        self.assertEqual(c['hp'],2)
        b.wound(1,c,1000,'true')
        b.cage(p,dict(end=35))
        self.assertEqual(b.units[c['name']]['hp'],1)
        later=self.add(8,pos=(4.4,3.4))
        b.engagement()
        self.assertIsNone(later['block'])
        b.cage(p,dict(end=35))
        self.assertAlmostEqual(later['pos'][0]-4,later['pos'][1]-3)
        c=b.units[c['name']]
        self.assertEqual((len(c['caught']),c['hp']),(8,2))
        for i in [1,2]:b.wound(i,c,1,'physical')
        self.assertNotIn(c['name'],b.units)
        self.assertIsNone(later['block'])
    def test_contract_wall(self):
        s=self.s
        p=(6,0)
        s.walls=frozenset([p])
        u=s.ridges[p]=s._ridge(p)
        self.assertEqual((u['hp'],s.cfg['wall_block']),(2000,5))
        s.strike(u,1,2320,1)
        self.assertFalse(s.walls)
        self.assertEqual(s.events[0]['amount'],2120)
    def test_fish_finish(self):
        b=self.b
        b.kills=57
        for i,name in [(90,FISH),(91,SOLDIER)]:
            self.add(i,name)
            self.assertTrue(b.victory())
        b.life=0
        self.assertFalse(b.victory())
        b.life=1
        self.add(1)
        self.assertFalse(b.victory())
    def test_coins(self):
        self.b.cfg['first_interval']=0
        b=self.b
        for n,p in [(TRAG,(3,1)),(WANG,(2,1))]:b.create(n,p,'right',b.spec[n][0])
        e=self.add(88,'旺財',(4,0))
        e['para']=1
        for i,t in enumerate([0,2.1,4.2]):
            b.t=t
            b.hostile(e)
            b.t+=1.5
            b.hostile(e)
            self.assertEqual((e['coins'],len(b.coins_in_flight)),(2-i,2*i))
    def test_stones(self):
        self.b.cfg['stone_layers']=1
        b=self.b
        u=b.create(WANG,(1,1),'right',b.spec[WANG][0])
        es=[self.add(i,pos=(4,3)) for i in [4,5]]
        es[1]['air']=True
        for t in [0,2]:
            b.t=t
            b.stones[(4,3)]={0:2,1:2}
            b.stone_due[(4,3)]=t
            b.stones_fire()
        for e in es:self.assertEqual(e['stone_slows'],[6,8])
        for t,count in [(6.1,1),(8.1,0)]:
            b.t=t
            b.advance(.1)
            for e in es:self.assertEqual(len(e['stone_slows']),count)
    def test_speed(self):
        for k,speed in enumerate([.6,.3,.15,.075,.05,.05]):
            self.setUp()
            e=self.add(2,HEAVY,(5,0))
            e.update(_speed=.6,slow=.5,slow_end=2,stone_slows=[6]*k,_path=[('MOVE',(4,0),None)],_wait=0)
            e['_speed']=1.2
            self.b.t=.1
            self.b.advance(.1)
            self.assertAlmostEqual(5-e['pos'][0],.1*speed)
    def test_ash(self):
        b=self.b
        u=b.create(ASH,(3,0),'up',b.spec[ASH][0])
        u['hp']=100
        b.t=16
        b.advance(2)
        self.assertAlmostEqual(u['hp'],100+u['max_hp']*.045)
        b.wound(4,u,600,'physical')
        self.assertEqual(b.log[-1]['armor'],557)
    def test_shadow(self):
        self.b.cfg['shadow_seconds']=1.25
        b=self.b
        before=b.slots()
        b.action(dict(op='deploy',name=INES,pos=[3,3],facing='up',cost=0))
        self.assertEqual(b.slots(),before-1)
        b.t=2
        self.assertEqual(b.slots(),before)
    def test_detector(self):
        s=self.s
        w=self.add(7,WRITER,(9,3))
        thief=self.add(20,THIEF,(9,3))
        for t in [.9,1]:
            for e in [w,thief]:s.move(e,t,.1,0)
            self.assertEqual(s.glyphs[9,3],'Empty' if t<1 else 'Camp')
        self.assertTrue(thief['stealing'])
        s.move(thief,4.49,3.49,0)
        self.assertEqual(s.glyphs[9,3],'Camp')
        s.move(thief,4.5,.01,0)
        self.assertFalse(thief['stolen'])
        self.assertEqual(s.glyphs[9,3],'Empty')
        s.move(thief,6,1.5,0)
        self.assertTrue(thief['stolen'])
        self.assertEqual(s.events[-1]['multiplier'],.4)
        s.move(w,7,6,0)
        self.assertEqual(s.glyphs[9,3],'Empty')
    def test_failed_theft(self):
        e=self.add(1,THIEF,(9,2))
        self.s.move(e,1,1,0)
        self.s.glyphs[9,2]='Empty'
        self.s.move(e,6,5,0)
        self.assertFalse(e['stolen'])
    def test_q_single_check(self):
        import shoal
        for at_due in ['Empty','Fish','Occupied','Camp']:
            self.b=shoal.Battle(dict(events=[]),True)
            self.s=self.b.stage
            e=self.add(1,THIEF,(9,2))
            self.s.move(e,1,1,0)
            self.s.glyphs[9,2]=at_due
            self.s.move(e,4.5,3.5,0)
            self.s.glyphs[9,2]='Camp'
            self.s.move(e,6,1.5,0)
            self.assertEqual(e['stolen'],at_due=='Camp')
            self.assertEqual(self.s.glyphs[9,2],'Camp')
            self.assertEqual([v['t'] for v in self.s.events if v['op']=='steal'],
                             [4.5] if e['stolen'] else [])
if __name__=='__main__':unittest.main(verbosity=2)
