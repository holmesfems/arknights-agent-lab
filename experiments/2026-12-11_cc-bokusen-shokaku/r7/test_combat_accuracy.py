import unittest
from copy import deepcopy
from model import Model, before_accuracy, snapshot, r6
from contract_stats import stats
from run50 import Run50, make, squad
from utility import thirteen, seven

class CombatAccuracyTests(unittest.TestCase):
    def test_contract_hp_multiply(self):
        # Wangcai has two separate HP% contracts (+150%, +100%) -> 75000, while ATK% stays additive (3600).
        wk=next(k for k,v in r6.DATA['enemies'].items() if v['name']=='旺財')
        fk=next(k for k,v in r6.DATA['enemies'].items() if v['name']=='浪裏玄跳')
        w_hp=stats(wk,'flat_first','hp_multiply')
        w_add=stats(wk,'flat_first','add')
        self.assertEqual(w_hp['hp'],75000)
        self.assertEqual(w_add['hp'],52500)
        self.assertEqual(w_hp['atk'],3600)
        self.assertEqual(stats(fk,'flat_first','hp_multiply')['atk'],2200)

    def test_validation(self):
        p=squad.inputs()
        for bad in (dict(solo_jump=1),dict(keep_mantra='yes'),dict(nerve_first_tick_f=0),
                    dict(nerve_first_tick_f=31),dict(windup_reaim=0),dict(jump_on_gain=None),
                    dict(release_on_exit=2),dict(enemy_stack='bad'),dict(enemy_contact='bad')):
            with self.assertRaises(ValueError):
                Run50(dict(p,model=bad))

    def test_run50_default_victory_and_snapshot(self):
        p=dict(squad.inputs(),seed=0)
        b=Run50(p)
        r=b.run(330)
        self.assertEqual(r['outcome'],'VICTORY')
        self.assertEqual((b.done,b.kills,b.life),(71,57,1))
        self.assertFalse(b.errors or b.leaks)
        self.assertTrue(304.0<=b.t<=312.0)
        # Verify snapshot/fork equivalence across mid-battle mechanics (nerve 2F, windup cancel, excess jumps, Wangcai 75k).
        for cut in (25.0, 114.5, 199.5):
            mid=Run50(p)
            mid.run(330,pause=cut)
            fork=deepcopy(mid)
            self.assertEqual(fork.run(330),r)

    def test_s17_s27_victory(self):
        for k,seed in ((17,16),(27,16)):
            p,_=thirteen(k)
            b=Run50(dict(p,seed=seed))
            r=b.run(360)
            self.assertEqual(r['outcome'],'VICTORY')
            self.assertEqual((b.kills,b.life),(57,1))
            self.assertFalse(b.errors or b.leaks)

    def test_seven_op_cage_and_kills(self):
        # With 2F first nerve tick, A54/A55/A56 reproduce observed end kill counts (within +-5F Mantra SP sync).
        for k,expected_kills in ((56,8),(55,14),(54,19)):
            p,obs=seven(k)
            evs=[dict(ev,t=round(ev['t']+0.16,3))
                 if ev.get('op')=='skill' and ev.get('name')=='マントラ' and 93<=ev['t']<=95
                 else ev for ev in p['events']]
            b=Model(dict(p,events=evs,seed=0))
            r=b.run(obs[-1]['t'])
            self.assertEqual(r['outcome'],'TIMEOUT')
            self.assertFalse(b.errors or b.leaks)
            self.assertEqual(b.kills,expected_kills)

    def test_legacy_opt_out_reproduces_prior_behavior(self):
        p=before_accuracy(dict(squad.inputs(),seed=0))
        b=Run50(p)
        b.run(330)
        self.assertEqual((b.kills,round(b.t,2)),(21,116.87))
        h=make(legacy=True)
        h.run(330)
        self.assertEqual(h.enemy_stack,'add')

if __name__=='__main__':
    unittest.main()
