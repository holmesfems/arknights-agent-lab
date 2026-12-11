"""Offline tests. No emulator input or capture."""
import json
import unittest
from unittest.mock import Mock, patch
import numpy as np

from gauge import BASE, lookup, read_fill
from play import Runner, PAUSE_XY, SKILL_XY, RETREAT_XY


def state(slots, paused=True):
    return dict(scene="battle_paused" if paused else "battle_running",
                life=1, deploy_left=slots, enemies=[27,57], cost=35)


class TimingTests(unittest.TestCase):
    def test_live_cursor(self):
        f = np.zeros((720,1280,3), dtype=np.uint8)
        self.assertTrue(np.isnan(read_fill(f,2)))
        f[73:79,364:579] = (220,70,10)
        f[69:84,579:581] = 235
        self.assertAlmostEqual(read_fill(f,2),76.72,delta=.08)
        self.assertAlmostEqual(read_fill(f,3),116.72,delta=.08)

    def test_sync(self):
        r = Runner.__new__(Runner)
        r.game_t, r.alerts, r.log_rows, r.out_dir = 0, [], [], BASE
        r.state = Mock(return_value=dict(state(0),speed="1x"))
        r.frame, r.shot = Mock(), Mock()
        r.run_ms = Mock(return_value=state(0))
        step = dict(op="run",id="align",ms=33000,
                    sync=dict(cycle=2,range=[68,80],target=105.8))
        with patch("gauge.read_fill",return_value=72.5):
            row,err = r.execute_step(step)
            self.assertIsNone(err)
            r.run_ms.assert_called_once_with(33300,1)
        with patch("gauge.read_fill",return_value=float("nan")):
            row,err = r.execute_step(step)
            self.assertIn("anchor",err)
            self.assertEqual(r.run_ms.call_count,1)

    def test_index(self):
        rows = np.array(json.loads((BASE/"game_time.json").read_text())["intervals"])
        self.assertTrue(np.all(np.diff(rows[:,0]) > 0))
        self.assertTrue(np.all((rows[1:,1]-rows[:-1,2] > .031) &
                               (rows[1:,1]-rows[:-1,2] < .035)))
        self.assertTrue(np.all(rows[:,1] <= rows[:,2]))
        self.assertEqual(lookup(np.array([2,3,4]),np.array([1,1,2]),1), (2,3))
        self.assertGreater(rows[-1,0],307)
        for game,video in [(0,52.9),(20.64,94),(144.19,293.1),(145.35,307.2),(198.3,457.8)]:
            row = rows[np.argmin(abs(rows[:,0]-game))]
            self.assertLessEqual(row[1]-.25,video)
            self.assertGreaterEqual(row[2]+.25,video)

    def test_and(self):
        c = dict(enemies=27, cost=35, deploy_left=0)
        self.assertTrue(Runner.matches(state(0),c))
        for s in [state(None), state(1), dict(state(0),cost=34),dict(state(0),enemies=None)]:
            self.assertFalse(Runner.matches(s,c))

    def simulate(self, op, initial, sequence, final, after, timeout=2):
        r = Runner.__new__(Runner)
        r.game_t, r.alerts, r.log_rows, r.cfg, r.out_dir = 0, [], [], {}, BASE
        r.select_unit, r.tap, r.frame, r.shot = Mock(), Mock(), Mock(), Mock()
        r.panel_visible = lambda frame: not any(c.args in (SKILL_XY, RETREAT_XY) for c in r.tap.call_args_list)
        r.state = Mock(side_effect=[state(initial),state(initial),state(final),state(after)])
        with patch("play.state_detect.detect_state",side_effect=[state(s,False) for s in sequence]), \
             patch("play.time.sleep"), patch("play.time.monotonic",side_effect=np.arange(0,5,.01)):
            result,err = r.execute_step(dict(id="test",op=op,x=745,y=270,
                                            when={"deploy_left":1-initial},timeout=timeout))
        self.assertEqual(r.select_unit.call_count,1)
        return [c.args for c in r.tap.call_args_list],err

    def test_selected_skill(self):
        taps,err = self.simulate("skill",0,[None,1,0,1,1],1,1)
        self.assertIsNone(err)
        self.assertEqual(taps,[PAUSE_XY,PAUSE_XY,SKILL_XY])

    def test_selected_retreat(self):
        taps,err = self.simulate("retreat",1,[1,0,0],0,1)
        self.assertIsNone(err)
        self.assertEqual(taps,[PAUSE_XY,PAUSE_XY,RETREAT_XY])

    def test_lost_condition(self):
        taps,err = self.simulate("skill",0,[1,1],0,0)
        self.assertIn("changed",err)
        self.assertEqual(taps,[PAUSE_XY,PAUSE_XY])

    def test_timeout(self):
        taps,err = self.simulate("skill",0,[0]*10,0,0,.08)
        self.assertIn("timeout",err)
        self.assertEqual(taps,[PAUSE_XY,PAUSE_XY])


if __name__ == "__main__":
    unittest.main()
