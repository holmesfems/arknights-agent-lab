"""Numerical regressions independent of the live client and optional Node smoke test."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import battle_view
from battle_ops import OPS, cost, profile
from lab_team import ROSTER, SEVEN


class Profiles(unittest.TestCase):
    def test_grid_and_sp(self):
        for name, ref in ROSTER.items():
            self.assertEqual(profile(name, 0)["grid"], ref["grid"])
            for i, (duration, grid, initial, need) in enumerate(ref["skills"], 1):
                with self.subTest(name=name, slot=i):
                    p = profile(name, i, True)
                    self.assertEqual((p["duration"], p["grid"], p["need"]), (duration, grid, need))
                    self.assertEqual(p["initial"], min(need, initial+p.get("self_sp", 0)))
                    for module in ["", *OPS[name]["modules"]]:
                        for active in (False, True):
                            self.assertGreater(profile(name, i, active, module)["interval"], 0)

    def test_costs_from_opening_squads(self):
        for name, (first, second, _) in SEVEN.items():
            self.assertEqual(cost(name, 0, "seven"), first)
            if second is not None:
                self.assertEqual(cost(name, 1, "seven"), second)
        self.assertEqual([cost("イネス", n) for n in range(4)], [8, 12, 16, 16])
        self.assertEqual([cost(n) for n in ["凛御シルバーアッシュ", "ミュルジス",
                                           "マントラ", "Lancet-2"]], [11, 9, 40, 3])

    def test_skill_layers_and_copy_isolation(self):
        p = profile("イネス", 2, True)
        self.assertAlmostEqual(p["interval"], 100/108)
        self.assertAlmostEqual(p["atk"], (639+35)*2.1)
        self.assertEqual((p["steal"], p["steal_speed"], p["dp_hit"]), (120, 7, 1))
        p["atk"] = 0
        self.assertGreater(profile("イネス", 2, True)["atk"], 0)
        self.assertEqual(profile("イネス", 2, False, "")["atk"], 639)
        self.assertEqual(profile("クロージャ", 2)["refund"], .4)
        self.assertEqual(profile("クロージャ", 2, True)["dp_total"], 15)
        self.assertTrue(profile("トラゴーディア", 3, True)["cage"])
        self.assertEqual(profile("マントラ", 3, True)["targets"], 2)
        self.assertEqual(profile("スズラン", 3, True)["fragile"], .44)
        self.assertEqual(profile("マゼラン", 1, True)["pulse_bind"], 2.5)
        self.assertEqual(profile("ウァン", 2)["stone_scale"], 5.8)
        self.assertEqual(profile("バグパイプ", 3, True)["hits"], 3)

    def test_illegal_inputs(self):
        for slot in (-1, 4, True, 1.5):
            with self.assertRaises(ValueError):
                profile("イネス", slot)
        with self.assertRaises(ValueError):
            profile("イネス", 2, module="Z")
        with self.assertRaises(ValueError):
            cost("イネス", -1)


class Viewer(unittest.TestCase):
    def test_standalone_replay(self):
        unit = dict(pos=[0, 0], hp=91, max_hp=100, sp=3, active=True)
        enemy = dict(pos=[1, 0], hp=99, max_hp=110, name="</script>", hidden=False)
        frame = dict(t=0, units={"a": unit}, enemies={1: enemy}, slots=2,
                     dp=3, life=1, kills=0, stage=dict(glyphs=[[2, 1, "Fish"]]))
        result = dict(valid=True, frames=[frame, dict(frame, t=1), dict(frame, t=2, kills=1, enemies={})],
                      log=[dict(t=1, event="hit", source="a", target=1, amount=11)])
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "view.html"
            battle_view.write(result, path)
            html = path.read_text(encoding="utf8")
        self.assertEqual(html.count("</script>"), 1)
        self.assertIn(r"\u003c/script>", html)
        self.assertNotIn("https://", html)
        if shutil.which("node"):
            script = html.split("<script>")[1].split("</script>")[0]
            harness = """
const noop=()=>{};
const cancelAnimationFrame=noop, requestAnimationFrame=noop;
const ctx=new Proxy({},{get:()=>noop});
const elements={};
const document={querySelector:k=>elements[k]??={
 value:1,getContext:()=>ctx,getBoundingClientRect:()=>({left:0,top:0,width:1600,height:900})
},addEventListener:noop};
"""
            checks = """
elements['#next'].onclick();
canvas.onclick({clientX:196,clientY:234});
if(selected!==1 || current!==1)throw Error('selection');
elements['#seek'].oninput({target:{value:2}});
if(current!==2)throw Error('slider');
toggle();pause();if(current!==0)throw Error('restart');
"""
            subprocess.run(["node", "-"], input=harness+script+checks,
                           encoding="utf8", check=True, timeout=10)


if __name__ == "__main__":
    unittest.main()
