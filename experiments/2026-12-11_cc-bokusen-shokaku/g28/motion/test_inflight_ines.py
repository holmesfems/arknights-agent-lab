import unittest
from viewer import f, simulate
from modes import configure

class Inflight(unittest.TestCase):
    def resolve(self,active,skill,loss=0):
        class Trial(f.Base):
            def hit(self,*args):
                self.damage.append(args[2])
        n=f.battle.INES
        b=configure(Trial,"direct-pull-steal")(f.build(5),False)
        b.t=1
        b.damage=[]
        default,s2=b.spec[n]
        u=b.create(n,(3,0),"up",default)
        if active:
            u.update(active=True)
            b.refresh(u,s2)
        enemy=dict(id=7,hidden=False,aspd_loss=loss)
        b.enemies[7]=enemy
        b.pending.append((1,u,s2 if skill else default,300,[enemy]))
        before=b.dp
        b.land()
        self.assertEqual(b.damage,[300])
        self.assertEqual(u["speed"],enemy["aspd_loss"]-loss)
        return b.dp-before,enemy["aspd_loss"]

    def test_projectile_crosses_skill_begin(self):
        self.assertEqual(self.resolve(True,False),(0,0))
        self.assertEqual(self.resolve(True,False,7),(0,7))

    def test_projectile_crosses_skill_end(self):
        self.assertEqual(self.resolve(False,True),(1,0))

    def test_in_skill(self):
        self.assertEqual(self.resolve(True,True),(1,7))
        self.assertEqual(self.resolve(True,True,70),(1,70))

    def test_expiry_fraction(self):
        r=simulate(f.build(5),61,"direct-pull-rescale")
        self.assertFalse(r["errors"])
        events=[x for x in r["log"] if x.get("name")==f.battle.INES]
        changes=[x for x in events if x["event"]=="expiry_cycle"]
        self.assertTrue(changes)
        speed=f.battle.OPS[f.battle.INES]["speed"]
        for x in changes:
            self.assertAlmostEqual((x["ready"]-x["t"])*speed,
                                   (x["previous"]-x["t"])*(speed+x["lost"]),places=4)
            after=next(e for e in events if e["event"]=="attack" and e["t"]>=x["t"])
            self.assertGreaterEqual(after["t"]+1e-7,x["ready"])

