import unittest,sys
sys.path.insert(0,"g28/motion")
from viewer import f
from modes import configure
from battle_stage import KEY,FISH

class Prisoner(unittest.TestCase):
    def test_refresh_keeps_actor(self):
        cls=type("Trial",(f.Base,),{})
        for mode,heal in (("fish-heal",True),("fish-wait",False),("prisoner",True),("local",False)):
            b=configure(cls,"direct-"+mode)(f.build(5),False)
            pos=(3,1)
            e=dict(id=0,name='dummy',pos=pos,hidden=False,life=1,block=None,need=1)
            b.enemies={0:e}
            b.cage(pos,dict(end=5),e)
            n=b.cage_name(pos)
            c=b.units[n]
            c["hp"]=1
            b.cage(pos,dict(end=5),None)
            self.assertEqual(c["hp"],1)
            b.cage(pos,dict(end=5),e)
            self.assertIs(c,b.units[n])
            self.assertEqual(c["hp"],c["max_hp"] if heal else 1)
            self.assertEqual(e["block"],n)

    def test_fish_delay(self):
        cls=type("Trial",(f.Base,),{})
        for mode,wait in (("fish-heal",8),("fish-wait",8),("prisoner",0),("local",0)):
            b=configure(cls,"direct-"+mode)(f.build(5),False)
            b.spawn(501,KEY[FISH],0)
            e=b.enemies[501]
            self.assertAlmostEqual(e["_wait"],wait/30)
            self.assertFalse(e["hidden"])

