"""Offline tests. No emulator input or capture."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
import numpy as np
import cv2

from gauge import BASE, lookup, read_fill
from play import Runner, PAUSE_XY, SKILL_XY, RETREAT_XY, archive_seven


def state(slots, paused=True):
    return dict(scene="battle_paused" if paused else "battle_running",
                life=1, deploy_left=slots, enemies=[27,57], cost=35)


class TimingTests(unittest.TestCase):
    def test_optional_hand_guard(self):
        runner = Runner.__new__(Runner)
        step = {"expect": {"card_count": 12}}
        self.assertIn("support", runner.check_assertions(step, dict(state(3), cards=[{}]*11))[1])
        self.assertIsNone(runner.check_assertions(step, dict(state(3), cards=[{}]*12))[1])

    def test_signed_cost_while_waiting(self):
        runner = Runner.__new__(Runner)
        runner.cfg = {}
        for negative in (True, False):
            frame = np.zeros((900, 1600, 3), dtype=np.uint8)
            if negative:
                frame[642:646, 1521:1538] = 255
            for cards in (False, True):
                with patch("play.state_detect.detect_state", return_value={"cost": 5}):
                    result = runner.read_battle_state(frame, with_cards=cards)
                    self.assertEqual(result["cost"], -5 if negative else 5)
                    self.assertEqual(runner.matches(result, {"cost": 3}), not negative)

    def test_trace_matches_attempt(self):
        with TemporaryDirectory() as tmp:
            args = SimpleNamespace(start=True, retry=False, from_id=None, to_id=None, out=Path(tmp))
            rows = []
            for i, key in enumerate(["trace_approach", "trace_fish"]):
                cv2.imwrite(str(args.out / (key + ".jpg")), np.full((450,800,3), i*255, np.uint8))
                rows.append(dict(game_t=138.36 + i*3, checkpoint=key))
            archive_seven(dict(name="870-jp-seven-opening"), args, rows)
            path = next(args.out.glob("attempts/*/[0-9]*.json"))
            sheet = cv2.imread(str(path.parent/json.loads(path.read_text())["trace"]))
            self.assertEqual(sheet.shape, (285,670,3))
            self.assertLess(sheet[50,75,0], sheet[50,410,0])

    def test_seven_attempts(self):
        with TemporaryDirectory() as tmp:
            args = SimpleNamespace(start=False, retry=True, loaded=False, from_id=None, to_id=None, out=Path(tmp))
            plan = dict(name="870-jp-seven-opening", steps=[dict(id="test",ms=100)])
            rows = [dict(id="test",enemies=[22,57])]
            archive_seven({},args,rows)
            self.assertFalse((args.out/"attempts").exists())
            archive_seven(plan,args,rows)
            args.retry, args.from_id = False, "test"
            archive_seven(plan,args,rows)
            plan["steps"][0]["ms"] += 10
            archive_seven(plan,args,rows)
            self.assertEqual(len(list(args.out.glob("attempts/*/plan.json"))),2)
            saved = [json.loads(p.read_text()) for p in args.out.glob("attempts/*/[0-9]*.json")]
            self.assertCountEqual([v["mode"] for v in saved], ["resume","retry","resume"])

    @patch("play.time.sleep")
    def test_delayed_pause(self, _sleep):
        for delayed in (True, False):
            r = Runner.__new__(Runner)
            r.game_t, r.alerts, r.log_rows, r.out_dir = 0, [], [], BASE
            r.state = Mock(side_effect=[state(3,False), state(3,not delayed), state(3)])
            r.tap, r.shot = Mock(), Mock()
            result, err = r.execute_step(dict(op="run", ms=450, id="lag"))
            self.assertEqual(result["scene"], "battle_paused")
            self.assertEqual(r.tap.call_count, 3 if delayed else 2)
            self.assertEqual(bool(err), delayed)

    @patch("play.time.sleep")
    def test_slow_retreat(self, _sleep):
        for opened, stayed in [(False, False), (True, False), (True, True)]:
            r = Runner.__new__(Runner)
            r.state = Mock(side_effect=[state(3), state(4)])
            r.select_unit = Mock(return_value=state(3))
            r.frame, r.tap, r.shot = Mock(), Mock(), Mock()
            r.panel_visible = Mock(side_effect=[opened, stayed])
            r.run_ms = Mock(return_value=state(3))
            r.game_t, r.alerts, r.log_rows, r.out_dir = 0, [], [], BASE
            result, err = r.execute_step(dict(op="retreat", x=1054, y=254, selected_ms=800, id="bait"))
            self.assertEqual(err is None, stayed)
            self.assertEqual(result["selected_ms"], 800 if opened else 0)
            if opened:
                r.run_ms.assert_called_once_with(800, .2)
            else:
                r.run_ms.assert_not_called()
            if stayed:
                r.tap.assert_called_once_with(*RETREAT_XY)
            else:
                r.tap.assert_not_called()
            self.assertEqual(result["deploy_left"], 4 if stayed else 3)

    @patch("play.state_detect.detect_state")
    def test_borrowed_cost(self, detect):
        r = Runner.__new__(Runner)
        r.cfg = {}
        frame = np.zeros((900,1600,3), dtype=np.uint8)
        for start, end, raw, value in [(0,0,5,5), (642,646,5,-5), (642,646,35,35),
                                       (642,646,None,None), (625,663,4,4)]:
            frame[start:end,1514:1540] = 245
            detect.return_value = dict(cost=raw)
            self.assertEqual(r.state(frame)["cost"], value)
        frame[:] = 0
        frame[642:646,1519:1546] = 240
        detect.return_value = dict(cost=1)
        self.assertEqual(r.state(frame)["cost"], -1)

    @patch("play.time.sleep")
    def test_terrain_token_is_consumed_once(self, _sleep):
        for remaining in (3, 4, 5, 6, 0):
            r = Runner.__new__(Runner)
            r.state = Mock(side_effect=[dict(state(3), cards=[{}]*n) for n in (5, remaining)])
            r.drag = Mock()
            _, ok = r.do_deploy(dict(card_x=1380, tx=1033, ty=209,
                                     expect_deploy_drop=False, expect_hand_drop=True))
            self.assertEqual(ok, remaining == 4)
            r.drag.assert_called_once()

    @patch("play.time.sleep")
    def test_stone_cooldown(self, _sleep):
        for color, expected in [((125, 27, 21), True), ((220, 220, 220), False),
                                ((25, 50, 70), False), ((0, 0, 0), False)]:
            with self.subTest(color=color):
                r = Runner.__new__(Runner)
                r.state = Mock(return_value=state(6))
                f = np.zeros((900, 1600, 3), dtype=np.uint8)
                f[790:865, 893:983] = color
                r.frame = Mock(side_effect=[np.zeros_like(f), f, f, f])
                r.drag = Mock()
                _, ok = r.do_deploy(dict(card_x=938, tx=752, ty=437,
                                         expect_deploy_drop=False, expect_stone_cooldown=True))
                self.assertEqual(ok, expected)
                self.assertEqual(r.drag.call_count, 1 if expected else 2)

    def test_stone_already_cooling(self):
        r = Runner.__new__(Runner)
        r.state = Mock(return_value=state(6))
        f = np.zeros((900, 1600, 3), dtype=np.uint8)
        f[790:865, 893:983] = (125, 27, 21)
        r.frame = Mock(return_value=f)
        r.drag = Mock()
        _, ok = r.do_deploy(dict(card_x=938, tx=752, ty=437, expect_stone_cooldown=True))
        self.assertFalse(ok)
        r.drag.assert_not_called()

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
        r = Runner.__new__(Runner)
        c = dict(enemies=27, cost=35, deploy_left=0)
        self.assertTrue(r.matches(state(0),c))
        for s in [state(None), state(1), dict(state(0),cost=34),dict(state(0),enemies=None)]:
            self.assertFalse(r.matches(s,c))

    def test_timer_condition(self):
        r = Runner.__new__(Runner)
        c = dict(timer=dict(card_x=91, le=42.0))
        self.assertTrue(r.matches(dict(state(0),timer=42.0),c))
        self.assertTrue(r.matches(dict(state(0),timer=41.5),c))
        for t in (42.1, None, 1.0):   # 1.0: a misread far below the target
            self.assertFalse(r.matches(dict(state(0),timer=t),c))
        r.clock_offset = 0.5   # our countdown starts 0.5 s higher than the video's
        self.assertTrue(r.matches(dict(state(0),timer=42.5),c))

    def test_bar_condition(self):
        r = Runner.__new__(Runner)
        c = dict(bar=dict(cycle=6, ge=247.0))
        for b in (247.0, 247.4):
            self.assertTrue(r.matches(dict(state(0), bar=b), c))
        for b in (246.9, None, 260.0):   # 260: too far past, a misread
            self.assertFalse(r.matches(dict(state(0), bar=b), c))

    def test_skill_ready_detector(self):
        from play import skill_ready, SKILL_LABEL_BOX
        x0, y0, x1, y1 = SKILL_LABEL_BOX
        f = np.full((900, 1600, 3), 40, dtype=np.uint8)
        self.assertFalse(skill_ready(f))                       # dark "SP 0/55" plate
        f[y0 + 8:y1 - 8, x0 + 10:x1 - 10] = (190, 235, 60)   # lime READY plate (RGB)
        self.assertTrue(skill_ready(f))

    def test_skill_ready_condition(self):
        r = Runner.__new__(Runner)
        c = dict(skill_ready=True)
        self.assertTrue(r.matches(dict(state(0), skill_ready=True), c))
        for v in (False, None):
            self.assertFalse(r.matches(dict(state(0), skill_ready=v), c))

    def test_clock_card_by_index(self):
        st = dict(state(0), cards=[{"x": 190}, {"x": 336}])
        self.assertEqual(Runner.card_x_of(st, {"card": 0}), 190)
        self.assertEqual(Runner.card_x_of(st, {"card": 1}), 336)
        self.assertIsNone(Runner.card_x_of(st, {"card": 2}))
        # From the right the x comes from the fixed layout, whatever was detected.
        self.assertEqual(Runner.card_x_of(st, {"card": -1}), 1546)
        self.assertEqual(Runner.card_x_of(st, {"card": -4}), 1110)
        self.assertEqual(Runner.card_x_of(st, {"card_x": 91}), 91)

    def run_timer_wait(self, before, sequence, spec=None):
        """until timer<=42.0 with the countdown reading `before` while paused, then `sequence` while running."""
        spec = spec or dict(card_x=91, le=42.0)
        r = Runner.__new__(Runner)
        r.game_t, r.alerts, r.log_rows, r.cfg, r.out_dir = 0, [], [], {}, BASE
        r.tap, r.frame, r.shot = Mock(), Mock(), Mock()
        r.state = Mock(side_effect=[state(0), state(0)])
        timers = [before] + list(sequence) + [sequence[-1] if sequence else before]
        with patch("play.card_timer.read_timer", side_effect=timers), \
             patch("play.state_detect.detect_state", side_effect=[state(0, False)] * len(sequence)), \
             patch("play.time.sleep"), patch("play.time.monotonic", side_effect=np.arange(0, 5, .01)):
            return r.execute_step(dict(id="t", op="until", timer=spec, timeout=2)), r

    def test_timer_wait_relative(self):
        # drop 1.6 from a first reading of 20.8: stops at 19.2, not at the first reading below 20.8.
        (row, err), r = self.run_timer_wait(20.8, [20.4, 19.6, 19.1], dict(card_x=91, drop=1.6))
        self.assertIsNone(err)
        self.assertEqual(row["timer_target"], 19.2)
        self.assertEqual(row["observed"]["timer"], 19.1)

    def test_timer_wait_runs_until_target(self):
        (row, err), r = self.run_timer_wait(45.0, [44.1, 43.0, 42.0])
        self.assertIsNone(err)
        self.assertEqual(row["timer_target"], 42.0)
        self.assertNotIn("late_s", row)
        self.assertEqual(r.tap.call_args_list[0].args, PAUSE_XY)

    def test_until_timeout_warn(self):
        r = Runner.__new__(Runner)
        r.game_t, r.alerts, r.log_rows, r.cfg, r.out_dir = 0, [], [], {}, BASE
        r.tap, r.frame, r.shot = Mock(), Mock(), Mock()
        r.state = Mock(side_effect=[state(0), state(0)])
        with patch("play.state_detect.detect_state", return_value=state(0, False)), \
             patch("play.time.sleep"), patch("play.time.monotonic", side_effect=np.arange(0, 5, .01)):
            row, err = r.execute_step(dict(id="t", op="until", enemies=43, timeout=.5, on_timeout="warn"))
        self.assertIsNone(err)
        self.assertIn("timed out", row["warns"][0])

    def test_timer_wait_reports_late(self):
        (row, err), r = self.run_timer_wait(40.5, [])
        self.assertIsNone(err)
        self.assertEqual(row["late_s"], 1.5)
        self.assertIn("past the timer target", row["warns"][0])
        r.tap.assert_not_called()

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
