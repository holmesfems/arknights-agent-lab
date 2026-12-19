import unittest
from model import Model,r6,OUT,snapshot,talent_target
from unittest.mock import patch
from link_candidates import Candidates,labels,direction
from fish_window import trace

class LinkTests(unittest.TestCase):
    path=OUT/'observed/G3A18.json'

    def test_direction_and_terrain(self):
        q=(3,2)
        u,r,d,l=(3,1),(4,2),(3,3),(2,2)
        ring=[u,r,d,l]
        tiles={p:dict(buildableType='MELEE',heightType='LOWLAND') for p in ring}
        with patch.dict(r6.TILES,tiles):
            for i,p in enumerate(ring):
                self.assertEqual(talent_target(q,set(ring[:i]),set(ring)),p)
            self.assertIsNone(talent_target(q,set(ring),set(ring)))
            self.assertEqual(talent_target(q,set(),{d}),d)
            tiles[d]['buildableType']='NONE'
            self.assertEqual(talent_target(q,set(),{u,d}),d)
            self.assertEqual(talent_target(q,set(),{u}),u)
            self.assertEqual(talent_target(q,set(),set()),d)
            tiles[u].update(buildableType='RANGED',heightType='HIGHLAND')
            self.assertEqual(talent_target(q,{d},set()),r)
            self.assertEqual(talent_target(q,{d},{u}),u)

    def test_right_beats_closer_left_on_top_lane(self):
        p=r6.read(self.path)
        b=snapshot(p,20.68,140)
        # User observation. Both neighbours are deployable low ground.
        left=dict(id=1,name='サル',pos=(6,0),air=False,remaining=2)
        right=dict(id=2,name='カエル',pos=(8,0),air=False,remaining=4)
        with patch.object(b,'visible',return_value=[left]):
            b.device(dict(op='device',value='Stone',pos=[7,0],cost=2))
            b.t+=6/30
            b.generate()
            self.assertNotIn('auto',b.checks[-1])
        with patch.object(b,'visible',return_value=[left,right]):
            b.t+=1/30
            b.generate()
        self.assertEqual(b.checks[-1]['auto'],(8,0))

    def test_placement_delay(self):
        p=r6.read(self.path)
        b=Model(p)
        full=b.run(22)
        pending=snapshot(p,20.8,22)
        self.assertEqual(len(pending.talents),1)
        self.assertEqual(pending.fork(p).run(22),full)
        q=b.checks[0]
        self.assertEqual(q['auto'],(9,4))
        self.assertAlmostEqual(q['due']-q['t'],7/30)
        self.assertAlmostEqual(q['generated'],q['due'],places=6)
        links=[e for e in b.log if e['event']=='stone_link']
        self.assertEqual(len(links),2)
        for e in links:
            self.assertAlmostEqual(e['link']-q['t'],12/30)
            self.assertAlmostEqual(e['ready']-q['t'],(44 if e['manual'] else 42)/30,places=6)
        old=Model(p,delay=0)
        old.run(22)
        self.assertEqual(old.checks[0]['generated'],q['t'])

    def test_options(self):
        from model import before_accuracy
        p=r6.read(self.path)
        active=Candidates(p)
        active.run(140)
        self.assertEqual(''.join(map(direction,active.checks)),labels(self.path.stem))
        self.assertFalse(active.errors)
        old=Candidates(before_accuracy(p))
        old.run(140)
        self.assertEqual(''.join(map(direction,old.checks)),labels(self.path.stem)[:10])
        self.assertEqual(old.errors[0]['t'],119.66)
        m=Candidates(before_accuracy({**p,'model':{**p.get('model',{}),'trago_potential':3}}),ordered_stones=True,legacy_jumps=True)
        m.run(140)
        self.assertEqual(''.join(map(direction,m.checks)),labels(self.path.stem))
        self.assertEqual([list(m.checks[i]['candidates']) for i in (8,11,12)],[['U','L'],['D'],['U','D']])
        self.assertFalse(Model(p).cfg['stone_nearest'])
        self.assertTrue(Model(p,ordered_stones=False).cfg['stone_nearest'])

    def test_snapshot(self):
        p=r6.read(self.path)
        b=snapshot(p,111,140,ordered_stones=True)
        self.assertEqual(b.fork(p).run(140),Model(p,ordered_stones=True).run(140))

    def test_central_window(self):
        r=trace(self.path)
        start,end=next(iter(r['window'].values()))
        self.assertLess(start,114.39)
        self.assertLess(114.39,end)
        self.assertLess(end,r['dives'][0]['t'])
        self.assertFalse(any(e['event']=='capture' and e['pos']==(6,3) and start<=e['t']<=end for e in r['events']))

if __name__=='__main__':unittest.main()

