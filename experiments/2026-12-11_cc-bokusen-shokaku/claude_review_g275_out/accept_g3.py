"""Acceptance tests proposed by the third Claude audit (Goal 2.75 -> next goal).
Run from the experiment root:  python -B -X utf8 claude_review_g275_out/accept_g3.py  A|Q|<module>
A = g25_next/battle.py, Q = g275/shoal.py.  Each test states the observation it encodes.
These are targets for the next developer, not regression locks: several fail today by design."""
import sys, json, copy, unittest, subprocess
from pathlib import Path
ROOT=Path.cwd()
WHICH=sys.argv.pop(1) if len(sys.argv)>1 else 'Q'
if WHICH=='A':
    sys.path[:0]=[str(ROOT/'g25_next'),str(ROOT)]; import battle as eng
else:
    sys.path[:0]=[str(ROOT/'g275'),str(ROOT)]; import shoal; eng=shoal.engine
RECORDED=['water8','seven23','D02']  # real players executed every action (dev trials loadable by name)

def group_shift(plan,bias):
    p=copy.deepcopy(plan); t=0
    for a in p['events']:
        t=max(t,round(a['t']+bias,3)); a['t']=t
    return p

class Replay(unittest.TestCase):
    def test_AT1_recorded_inputs_replay_without_invalid(self):
        """A human performed these inputs; any INVALID is a falsified prediction."""
        bad={}
        for name in RECORDED:
            plan=eng.load(str(ROOT/'g275/D02_right.json')) if name=='D02' else eng.load(name)
            r=eng.simulate(plan,165)
            if not r['valid']: bad[name]=r['errors'][:1]
        self.assertFalse(bad,bad)

    def test_AT2_water8_shadow_survives_to_copy(self):
        """W8-10: all three 挟潮・来 are paralysed near the right cage; the 122.33 s Copy succeeded."""
        r=eng.simulate(eng.load('water8'),125,True)
        early=[e for e in r['log'] if e['event']=='death' and e.get('name')=='水影' and e['t']<122.33]
        self.assertFalse(early,early)

    def test_AT3_mantra_s3_ready_at_94s(self):
        """A01/A03/A05/A04: Mantra S3 cast at ~94.4 s in the recordings is INVALID (insufficient SP)
        under A, C and Q alike (g275/eval/*_validation.json). Checked from the stored eval rows
        until the trial loader is exposed by name."""
        bad=[]
        for f in ('Q_validation.json','Q_development.json'):
            d=json.loads((ROOT/'g275/eval'/f).read_text(encoding='utf8'))
            bad+=[(k,v['first_error'][0]['t']) for k,v in d['trials'].items()
                  if v['first_error'] and v['first_error'][0].get('reason')=='insufficient SP']
        self.assertFalse(bad,bad)

class Fish(unittest.TestCase):
    @unittest.skipIf(WHICH=='A','Q-specific stage API')
    def test_AT4_no_permanent_hidden_fish(self):
        """Spec gap: Q waits forever when a hidden fish has no candidate (e.g. (4,2) with Fortune
        at (3,2) and Camp at (4,3)). An invulnerable fish that never surfaces blocks 57/57.
        The next model must make an explicit, finite rule (surface in place, or verified wait)."""
        from battle_stage import KEY,FISH
        b=shoal.Battle(dict(events=[],stage={}),True); s=b.stage
        s.glyphs[(3,2)]='Fortune'; s.glyphs[(4,3)]='Camp'
        b.spawn(0,KEY[FISH],20); e=b.enemies[0]
        e.update(pos=(4,2),_steps=[['MOVE',(4,-1)]]); s._dive(e,(4,2),0)
        for _ in range(15):
            # Fixed 2026-12-13 (Codex #200): stop once surfaced; _hop is only defined for hidden fish.
            if not e['hidden']: break
            s._hop(e)
        self.assertFalse(e['hidden'],'fish still hidden after 60 s with no candidate')

class Robust(unittest.TestCase):
    @unittest.skipIf(WHICH=='A','candidate built for Q')
    def test_AT5_live_candidate_tolerates_human_lateness(self):
        """A plan proposed for live play must survive a uniform 0.2 s reaction delay."""
        plan=eng.load(str(ROOT/'g275/search/bridge_wide.json'))
        r=eng.simulate(group_shift(plan,.2),160)
        self.assertTrue(r['valid'],r['errors'][:1])

    @unittest.skipIf(WHICH=='A','candidate built for Q')
    def test_AT6_tick_rate_does_not_move_defence_by_more_than_5s(self):
        """Numerical stability: first-leak time at 10 Hz vs 20 Hz within 5 s."""
        plan=eng.load(str(ROOT/'g275/search/bridge_wide.json'))
        d=[ (eng.simulate(plan,210,hz=h).get('metrics') or {}).get('defense') for h in (10,20)]
        self.assertTrue(all(d) and abs(d[0]-d[1])<=5,d)

if __name__=='__main__':
    unittest.main(verbosity=2)
