"""File-only regression checks for search, execution semantics and the first live evidence."""
from __future__ import annotations

from copy import deepcopy
import json
from random import Random
from unittest import TestCase, main

from ablation import alternatives
from audit import as_recorded, sign
from combat import Action, Combat, as_action
from diagnose import AFTER, FIRST, DiagnosticCombat, Mode, adjusted, calibrate, milestone_F
from extract import HERE, load
from field import Field, FPS
from replay import execute, export_chart, load_chart, sample_result, verify
from search import Pool
from seal import check
from study import BUDGET, SEEDS, run_one, shift, signature, worlds


class ResearchTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = Field()
        cls.pool = Pool(cls.b)
        cls.winner = load(FIRST/"winner.json")["best"]
        cls.actions = tuple(map(as_action, cls.winner["actions"]))
        cls.m = load(AFTER/"measurement.json")
        cls.n = load(AFTER/"landmarks.json")
        cls.real = as_recorded(cls.b, cls.m)

    def test_frozen_input_and_scope(self):
        self.assertEqual(check(FIRST), self.winner["plan"])
        c = self.b.case
        raw = load(HERE/"observed.json")
        source = load(HERE/"sources.json")
        self.assertEqual(c["id"],raw["stage_id"])
        self.assertNotEqual(c["id"],source["candidates"][c["id"]]["emergency_id"])
        self.assertEqual(c["enemy_hp_factor"],.7)
        self.assertEqual(raw["before"]["life"] + c["shield"], c["start"]["hud_life"])
        self.assertEqual(set(c["units"]),set(load(FIRST/"best.chart.json")["squad"]))

    def test_exposure_and_legality(self):
        self.assertEqual(set(self.pool.coverage), set(self.b.areas))
        self.assertEqual(len(self.b.areas),load(HERE/"pilot.json")["options"])
        self.assertTrue(all(len(c.per_enemy)==len(self.b.spawns) for c in self.pool.coverage.values()))
        for name, p, facing in self.pool.coverage:
            spec = self.b.case["units"][name]
            self.assertIn(p,self.b.legal[spec["position"]])
            self.assertNotEqual(p, self.b.goal)
            self.assertGreaterEqual(self.pool.coverage[name,p,facing].survival, 0)

    def test_greedy_uses_earliest_longest(self):
        actions = self.pool.build(self.pool.greedy())
        first = actions[0]
        affordable = [o for p,o in self.pool.coverage.items()
                      if self.pool.units[p.name]["cost"] <= self.b.case["start"]["cost"]]
        self.assertEqual(first.f,self.b.case["start"]["pause_F_est"])
        self.assertEqual(self.pool.coverage[first[2:]].length,max(o.length for o in affordable))
        self.assertEqual(signature(actions),load(FIRST/"comparison.json")["rows"][0]["best"]["plan"])

    def test_fixed_budget_and_warm_start(self):
        obj = load(FIRST/"comparison.json")
        self.assertEqual(obj["settings"]["seeds"],list(SEEDS))
        self.assertEqual(obj["settings"]["budget"],BUDGET)
        self.assertEqual(len(obj["rows"]),1+2*len(SEEDS))
        for row in obj["rows"]:
            n = BUDGET if row["seed"] is not None else 1
            self.assertEqual(row["simulations"],len(worlds(self.b))*n)
            self.assertEqual(row["proposals"],n)
        self.assertLessEqual(obj["stats"]["local"]["unique"],len(SEEDS)*(BUDGET-1)+1)
        self.assertLessEqual(obj["unique_win"],obj["unique"])

    def test_seed_reproduction_uses_equal_calls(self):
        cases = worlds(self.b)
        for arm in ("random","local"):
            a = run_one(arm, SEEDS[0], 3, self.pool, cases, log=None)
            b = run_one(arm, SEEDS[0], 3, self.pool, cases, log=None)
            a.pop("seconds")
            b.pop("seconds")
            self.assertEqual(a,b)
            self.assertEqual(a["simulations"],3*len(cases))

    def test_tail_is_reachable(self):
        rng=Random(323)
        name=self.actions[-1].name
        favored={opt.pick for opt in self.pool.options[name][:6]}
        self.assertTrue(any(self.pool.choose(rng,name,set()) not in favored for _ in range(300)))

    def test_simops_chart_round_trip(self):
        actual, acts = verify(self.b,FIRST/"best.chart.json",self.winner)
        self.assertEqual(actual["execution"]["status"],"done")
        self.assertEqual(acts,self.actions)
        self.assertEqual(json.loads(json.dumps(sample_result(self.b,acts))),load(FIRST/"prediction.json"))

    def test_bad_skill_loadout_rejected(self):
        c=export_chart(self.b.case,self.actions)
        unit=next(n for n,v in c["squad"].items() if "skill" in v)
        c["squad"][unit]["skill"]=3
        with self.assertRaisesRegex(ValueError,"skill mismatch"):
            execute(self.b,load_chart(c))

    def test_input_boundary_versus_trigger(self):
        f0=self.b.case["start"]["pause_F_est"]
        too_early=shift(self.actions,-7,f0)
        self.assertEqual(Combat(self.b,too_early).run()["reason"],"invalid")
        held, acts=execute(self.b,load_chart(export_chart(self.b.case,too_early)))
        self.assertEqual(held["status"],"done")
        self.assertEqual(acts,shift(self.actions,-6,f0))
        self.assertTrue(Combat(self.b,acts).run()["win"])

    def test_no_win_before_last_action(self):
        result=Combat(self.b,self.actions+(Action(239*FPS,"wait"),)).run()
        self.assertFalse(result["win"])
        self.assertEqual(result["reason"],"unused_steps")

    def test_projection_keeps_summons_in_battle(self):
        r=Combat(self.b,self.real).run()
        self.assertEqual(r["kills"],r["spawned"]+r["extra"])
        self.assertGreater(r["extra"],0)
        ticks=milestone_F(r,self.m)
        self.assertEqual(ticks[-1]["model"],max(v["F"] for v in r["resolved"] if v["route"]>=0))
        self.assertEqual(ticks[-1]["count"],r["spawned"])
        self.assertTrue(all(x["seen"]<y["seen"] for x,y in zip(ticks,ticks[1:])))

    def test_early_observations_isolated(self):
        base = deepcopy(self.b.case)
        fit=calibrate(self.b,self.real,self.n)
        after=adjusted(self.b,self.n,fit,Mode(durability=True,box=True))
        self.assertEqual(self.b.case,base)
        self.assertNotEqual(after.case["fences"],base["fences"])
        self.assertEqual(DiagnosticCombat(self.b,self.real,fit,Mode()).run(),Combat(self.b,self.real).run())
        self.assertEqual(fit,load(AFTER/"diagnosis.json")["fit"])

    def test_heal_and_ignition_numbers(self):
        obs=self.n["other_observations"]
        heal=obs["heal"]
        g=self.b.case["units"][heal["healer"]]
        self.assertEqual(round(g["atk"]*g["skill"]["params"]["heal_scale"]),heal["value"])
        c=self.b.case["units"][heal["target"]]
        splash=c["atk"]*(1+c["talent"]["atk"])*c["skill"]["params"]["atk_scale"]
        self.assertEqual(round(splash),obs["ignition"]["number"])

    def test_actual_and_counterfactual(self):
        report=load(AFTER/"ablation.json")
        original={row["label"]:tuple(map(as_action,row["actions"])) for row in report["comparisons"]}
        self.assertEqual(original,dict(alternatives(self.b,self.actions)))
        self.assertTrue(all(a[1:]==b[1:] for a,b in zip(self.actions,self.real,strict=True)))
        self.assertTrue(all(abs(a.f-b.f)<=2 for a,b in zip(self.actions,self.real,strict=True)))
        self.assertEqual(original["only_2"],(self.actions[1],))
        self.assertEqual(original["only_1"],(self.actions[0],))

    def test_evidence_indices(self):
        clips = {c["clip"]:c for c in self.m["clips"]}
        self.assertEqual(sum(c["frames"] for c in clips.values()),self.m["frames"])
        for mark in [*self.m["count_changes"],*(f["first_wound"] for f in self.n["fences"])]:
            i=mark.get("frame",mark.get("v"))
            self.assertTrue(0<=i<clips[mark["clip"]]["frames"])
        for name,marks in load(AFTER/"bookmarks.json").items():
            self.assertTrue(all(0<=i<clips[name]["frames"] for i,_ in marks["highlights"]))
        self.assertEqual(self.m["count_changes"][-1]["F"],self.n["other_observations"]["last"]["F"])
        self.assertEqual([sign(k) for k in [-.2,0,.2]],[-1,0,1])


if __name__ == "__main__":
    main()
