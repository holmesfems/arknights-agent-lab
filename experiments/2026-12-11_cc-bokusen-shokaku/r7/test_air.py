import unittest
from air_probe import Trial,squad

class AirStudy(unittest.TestCase):
    def replay(self,**opts):
        b=Trial(dict(squad.inputs(),seed=0,model=opts))
        b.mode='deployment'
        b.fish_cost=2
        b.run(330,pause=26)
        self.assertEqual(b.enemies[1]['radius'],1.4)
        return [x['t'] for x in b.log if x['event']=='cancel' and x['id']==1]

    def test_diagonal(self):
        self.assertEqual(self.replay(),[20.28,24.28])
        self.assertEqual(self.replay(enemy_contact='base'),[])
        self.assertEqual(self.replay(enemy_contact='base',air_margin=.01),[])
        early=self.replay(enemy_contact='base',air_margin=.02,air_windup_f=9)
        late=self.replay(enemy_contact='base',air_margin=.02,air_windup_f=39)
        self.assertEqual(len(late),2)
        self.assertEqual(len(early),2)
        self.assertAlmostEqual(late[1]-late[0],4,places=4)
        self.assertAlmostEqual(late[0]-early[0],1,places=4)

    def test_invalid(self):
        for opts in (dict(air_margin=-.01),dict(air_windup_f=1.5),dict(air_margin=True)):
            with self.assertRaises(ValueError):
                self.replay(**opts)

