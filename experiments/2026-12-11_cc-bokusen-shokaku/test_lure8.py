import unittest
from lure8 import cat_route,cat_walk,cat_range,FENCES

class CatRouteTests(unittest.TestCase):
    def test_turn(self):
        route=cat_route((10,2),(9,3),False,())
        self.assertEqual(route,((9,2),(9,3)))
        self.assertEqual(cat_walk((10,2),route,1.25),((9,2.25),((9,3),)))
    def test_detour(self):
        start,goal=(3,3),(5,3)
        self.assertTrue(cat_range(goal,start))
        route=cat_route(start,goal,False,{(4,3)})
        self.assertNotIn((4,3),route)
        self.assertTrue(any(not cat_range(goal,tile) for tile in route))
        self.assertEqual(cat_walk(start,route,100),(goal,()))
    def test_enclosed(self):
        self.assertFalse(cat_route((9,2),(9,4),False,{(9,3),(9,5),(10,4)}))
        self.assertFalse(cat_route((0,3),(0,1),False,()))
        self.assertIn((0,2),FENCES)
        self.assertTrue(cat_route((0,3),(0,1),True,()))
    def test_flying(self):
        self.assertEqual(cat_route((3,3),(5,3),True,{(4,3)}),((5,3),))
    def test_same_tile(self):
        self.assertEqual(cat_walk((9.2,3),cat_route((9,3),(9,3),False,()),1),((9,3),()))

class CatTimingTests(unittest.TestCase):
    def test_timers(self):
        from lure8 import Lure,ref,replay8
        class NoContact(Lure):
            scan_delay=20
        for model,reason in [(Lure,'contact'),(NoContact,'timeout')]:
            p=ref()
            p['events'][18]['t']=34.1
            b=replay8(p,model=model,end=46)
            events={v['event']:v for v in b.log}
            arrival=events['cat_arrival']
            self.assertEqual(arrival['reason'],reason)
            if reason=='timeout':self.assertAlmostEqual(arrival['t'],44.1,places=5)
            self.assertAlmostEqual(b.catready,34.1+25*1.75,places=5)
            self.assertAlmostEqual(events['trigger_cat']['t']-arrival['t'],46/30,places=5)

if __name__=='__main__':unittest.main()
