"""Offline regression checks for the real-time 920 replay runner."""
import unittest
from unittest.mock import Mock, patch

import numpy as np
import flag_budget
import play
import reenter


def frame(bar, cost, scene="battle_running"):
    return dict(bar=bar, cost=cost, scene=scene, speed="1x", life=1, enemies=[0, 57])


class LoopChecks(unittest.TestCase):
    def setUp(self):
        self.r = object.__new__(play.Runner)
        self.r.W, self.r.H = 1600, 900
        self.r.game_t = 5.2
        self.r.log_rows = []
        self.r.tap = Mock()
        self.r.frame = Mock()
        self.r.state = lambda f=None: f
        self.r.read_battle_state = lambda f, **kw: f
        self.r.add_timer = lambda st, f, cond: st
        self.r.be = Mock()
        timer = patch("play.time.sleep")
        timer.start()
        self.addCleanup(timer.stop)

    def opening(self, samples):
        self.r.frame.side_effect = [frame(5.3, -4, "battle_paused")] + samples
        step = dict(id="s21", fast_until_bar=16.3,
                    early_dp_cut={"from": 7.35, "to": 8.1, "min_cost": 6})
        return self.r.wait_condition(step, {"bar": {"cycle": 0, "ge": 17.5}})

    def test_low_pick_requires_confirmation(self):
        _, err = self.opening([frame(7.4, 5), frame(7.6, 5), frame(7.8, 5, "battle_paused")])
        self.assertTrue(err.startswith("unlucky:"))
        self.assertEqual(self.r.wait_log["early_dp"]["cost"], 5)
        self.assertEqual([c.args for c in self.r.tap.call_args_list],
                         [play.PAUSE_XY, play.SPEED_XY, play.PAUSE_XY, play.SPEED_XY])

    def test_late_tick_falls_back_to_original_check(self):
        _, err = self.opening([frame(7.4, 5), frame(7.6, 5), frame(7.8, 6, "battle_paused"),
                               frame(7.8, 6, "battle_paused"), frame(16.5, 17),
                               frame(17.6, 19), frame(17.7, 19, "battle_paused")])
        self.assertIsNone(err)
        self.assertNotIn("early_dp", self.r.wait_log)

    def test_one_low_read_or_outside_interval_does_not_cut(self):
        _, err = self.opening([frame(7.0, 4), frame(7.2, 4), frame(7.4, 5),
                               frame(7.6, 6), frame(7.8, 6), frame(16.4, 17),
                               frame(17.6, 19), frame(17.7, 19, "battle_paused")])
        self.assertIsNone(err)

    def selected_wait(self, end_frames):
        paused = frame(135.55, 5, "battle_paused")
        self.r.state = lambda f=None: paused if f is None else f
        self.r.select_unit = Mock()
        self.r.panel_visible = lambda f: f.get("panel", True)
        self.r.frame.side_effect = [paused, frame(136.3, 5), frame(136.37, 5)] + end_frames
        return self.r.wait_condition({"x": 1140, "y": 210, "stable_frames": 1},
                                     {"bar": {"cycle": 3, "ge": 136.25}}, selected=True)

    def test_missed_pause_while_selected(self):
        st, err = self.selected_wait([frame(136.37, 5), frame(136.37, 5, "battle_paused")])
        self.assertIsNone(err)
        self.assertEqual(st["scene"], "battle_paused")
        self.assertTrue(self.r.wait_log["selected_pause_recovered"])
        self.assertEqual([c.args for c in self.r.tap.call_args_list], [play.PAUSE_XY] * 3)

    def test_late_pause_not_toggled_again(self):
        _, err = self.selected_wait([frame(136.37, 5, "battle_paused")])
        self.assertIsNone(err)
        self.assertEqual(self.r.tap.call_count, 2)

    def test_no_second_tap_after_losing_unit(self):
        _, err = self.selected_wait([dict(frame(136.4, 5), panel=False)])
        self.assertEqual(err, "pause not confirmed")
        self.assertEqual(self.r.tap.call_count, 2)

    def held_wait(self, first, retry, enabled=True):
        paused = frame(3.77, -4, "battle_paused")
        states = [paused, first, retry, frame(4.3, 5, "battle_paused")]
        self.r.frame.side_effect = lambda: states[self.r.tap.call_count]
        ticks = iter(i / 20 for i in range(200))
        with patch("play.time.monotonic", side_effect=lambda: next(ticks)):
            return self.r.wait_condition({"timeout": 1.5, "retry_held_pause": enabled}, {"cost": 5})

    def test_unpause_once_after_confirmed_stall(self):
        _, err = self.held_wait(frame(3.77, -4, "battle_paused"), frame(4.3, 5))
        self.assertIsNone(err)
        self.assertTrue(self.r.wait_log["held_pause_retry"])
        self.assertEqual(self.r.tap.call_count, 3)
        self.assertLess(self.r.game_t, 5.7)

    def test_no_unpause_loop_if_both_taps_are_dropped(self):
        stalled = frame(3.77, -4, "battle_paused")
        _, err = self.held_wait(stalled, stalled)
        self.assertEqual(err, "condition timeout")
        self.assertEqual(self.r.tap.call_count, 2)

    def test_unpause_retry_requires_opt_in_and_same_dp(self):
        for dp, enabled in [(-4, False), (-3, True), (None, True)]:
            with self.subTest(dp=dp, enabled=enabled):
                self.r.tap.reset_mock()
                _, err = self.held_wait(frame(3.77, dp, "battle_paused"), frame(4.3, 5), enabled)
                self.assertEqual(err, "condition timeout")
                self.assertEqual(self.r.tap.call_count, 1)

    def test_loaded_outside_battle_does_not_retry(self):
        self.r.ensure_paused = Mock(return_value={"scene": "other"})
        self.assertEqual(self.r.start_battle("loaded")["scene"], "other")
        self.r.tap.assert_not_called()

    def test_skill_failure_on_loss_goes_through_reentry(self):
        step = dict(id="s154_kal2_s2", fail_unlucky=True)
        for state in ({"scene": "black"}, {"scene": "other"},
                      {"scene": "battle_running", "life": 0}):
            error = play.route_retry_error(step, state, "skill failed to activate at (640,345)")
            self.assertTrue(error.startswith("battle exited"))
        error = play.route_retry_error(step, frame(208.2, 2), "battle exited during wait")
        self.assertTrue(error.startswith("battle exited"))

    def test_retry_only_during_battle_and_before_clear_candidate(self):
        step = dict(id="s154_kal2_s2", fail_unlucky=True)
        st = frame(208.2, 2, "battle_paused")
        self.assertEqual(play.route_retry_error(step, st, "skill failed"),
                         "unlucky: s154_kal2_s2 skill failed")
        self.assertEqual(play.route_retry_error(step, st, "unlucky: bad roll"), "unlucky: bad roll")
        self.assertEqual(play.route_retry_error(dict(id="s00_start"), {"scene":"other"}, "unknown"), "unknown")
        for kills in (56, 57):
            final = dict(st, enemies=[kills, 57])
            self.assertTrue(play.route_retry_error(step, final, "unlucky: timeout").startswith("possible clear"))

    def test_stale_paused_battle_still_retries(self):
        self.r.ensure_paused = Mock(side_effect=[
            dict(scene="battle_paused", deploy_left=1, enemies=[11, 57]),
            dict(scene="battle_paused", deploy_left=5, enemies=[0, 57]),
        ])
        self.assertEqual(self.r.start_battle("loaded")["deploy_left"], 5)
        self.assertEqual(self.r.tap.call_count, 3)

    def test_knife_wait_consumes_part_of_run(self):
        self.r.log_rows = [{"id": "anchor", "game_t": 98.22}]
        self.r.run_ms = lambda ms, speed: dict(scene="battle_paused", life=1, ran=ms)
        for dt, expected in [(0, 2700), (.4, 2300), (1.21, 1490), (1.83, 1300)]:
            self.r.game_t = 98.22 + dt
            row, err = self.r.execute_step(dict(id="run", op="run", ms=2700,
                                                since_id="anchor", min_run_ms=1300))
            self.assertIsNone(err)
            self.assertEqual(row["ran"], expected)

    def test_missed_fast_deploy_uses_full_retry(self):
        st = dict(scene="battle_paused", deploy_left=5)
        self.r.state = Mock(side_effect=[st, st, dict(st, deploy_left=4)])
        _, ok = self.r.do_deploy(dict(id="open", card_x=200, tx=700, ty=300,
                                      dir="right", quick_paused=True))
        self.assertTrue(ok)
        calls = self.r.be.drag_rel.call_args_list
        self.assertEqual([c.kwargs["duration_ms"] for c in calls], [450, 160, 450, 250])
        self.assertEqual([c.kwargs["end_hold_ms"] for c in calls], [140, 90, 300, 300])

    def test_quick_opening_keeps_full_retry_and_left_edge(self):
        st = dict(scene="battle_paused", deploy_left=5)
        for cx, expected in [(300, [340, 160, 450, 250]), (67, [600, 160, 600, 250])]:
            self.r.be.reset_mock()
            self.r.state = Mock(side_effect=[st, st, dict(st, deploy_left=4)])
            _, ok = self.r.do_deploy(dict(id="open", card_x=cx, tx=700, ty=300,
                                          dir="right", quick_paused=True, quick_drag_ms=340))
            self.assertTrue(ok)
            calls = self.r.be.drag_rel.call_args_list
            self.assertEqual([c.kwargs["duration_ms"] for c in calls], expected)


class StoneRouteChecks(unittest.TestCase):
    def test_paused_cost_and_phase_change_the_budget_without_tapping(self):
        r = object.__new__(play.Runner)
        r.game_t, r.tap, r.alerts, r.log_rows = 279.2, Mock(), [], []
        gate = dict(id="v02b_stone_window", op="stone_budget", cost=0,
                    bar={"cycle": 7, "ge": 279.55, "window": 1.1})
        for cost, width, take in [(0, 131, True), (0, 42, False), (-1, 135, False),
                                  (1, 5, True), (None, 130, False)]:
            with self.subTest(cost=cost, width=width):
                f = np.zeros((900, 1600, 3), np.uint8)
                f[676:680, 1450:1450+width] = 255
                r.frame = lambda: f
                r.state = lambda image: frame(280.01, cost, "battle_paused")
                with patch.object(play.gauge, "read_fill", return_value=280.01):
                    row, err = r.execute_step(gate)
                self.assertEqual(err is None, take)
                self.assertEqual(row["dp_meter_px"], width)
        r.tap.assert_not_called()
        self.assertFalse(r.alerts)
        self.assertEqual(r.game_t, 279.2)

    def test_forecast_matches_filmed_budgets(self):
        for cost, px, at301, at306 in [(1, 129, 11, 17), (3, 123, 12, 18), (1, 45, 9, 16)]:
            result = flag_budget.estimate(cost, 275.49, px)
            self.assertEqual(result["dp301"], at301)
            self.assertEqual(result["dp306_with_income"], at306)
        self.assertFalse(flag_budget.estimate(1, 273.27, 41, followup=277.5)["fits"])
        self.assertTrue(flag_budget.estimate(2, 273.27, 99, followup=277.5)["fits"])

    def test_no_spending_with_ambiguous_dp_progress(self):
        f = np.zeros((900, 1600, 3), np.uint8)
        f[676:680, 1470:1500] = 255
        self.assertIsNone(flag_budget.progress_px(f))
        self.assertIsNone(flag_budget.progress_px(f[::2, ::2]))
        self.assertIsNone(flag_budget.estimate(0, 280.01, None))

    def test_only_confirmed_stones_skip_the_fallback(self):
        plan = {"steps": [
            dict(id="early", optional=True, skip_on_success=["late"], skip_on_fail=["third"]),
            dict(id="late"), dict(id="third"), dict(id="ethan")
        ]}
        for err, want in [(None, ["early", "third", "ethan"]),
                          ("no stone", ["early", "late", "ethan"]),
                          ("battle exited during wait", ["early"])]:
            runner = Mock(log_rows=[], alerts=[])
            runner.execute_step.side_effect = lambda step: (
                {"id": step["id"]}, err if step["id"] == "early" else None)
            with self.subTest(err=err), patch("sys.argv", ["play.py", "dummy.json"]), \
                    patch.object(play, "load_plan", return_value=plan), \
                    patch.object(play, "Runner", return_value=runner), \
                    patch.object(play, "archive_seven"), patch.object(play.Path, "write_text"), \
                    patch("builtins.print"):
                rc = play.main()
                self.assertEqual(rc, 2 if len(want) == 1 else 0)
                self.assertEqual([c.args[0]["id"] for c in runner.execute_step.call_args_list], want)
                runner.close.assert_called_once()


class SupportChecks(unittest.TestCase):
    def setUp(self):
        self.entry = np.random.default_rng(5).integers(256, size=(357, 152, 3), dtype=np.uint8)
        self.star = self.entry[199:240, 15:52].copy()
        self.screen = np.zeros((900, 1600, 3), dtype=np.uint8)
        self.screen[391:748, 332:484] = self.entry

    def test_verified_card_in_another_slot(self):
        for shift in (-174, 0, 174, 1044):
            f = np.roll(self.screen, shift, axis=1)
            self.assertEqual(reenter.locate_mantra(f, self.entry, self.star), (408 + shift, 560))

    def test_lower_potential_does_not_match(self):
        self.screen[590:631, 347:384] = 0
        self.assertIsNone(reenter.locate_mantra(self.screen, self.entry, self.star))

    def test_wrong_skill_does_not_match(self):
        self.screen[647:715, 411:480] = 0
        self.assertIsNone(reenter.locate_mantra(self.screen, self.entry, self.star))


if __name__ == "__main__":
    unittest.main()
