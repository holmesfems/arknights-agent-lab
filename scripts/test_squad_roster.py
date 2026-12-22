"""Offline tests for squad_roster.py on real screenshots (MuMu CN, 17-2 practice, 2026-12-10):
the squad screen before battle (with an empty support slot), the home 编队 screen (scrolled), and
the battle's deploy bar paused with most cards dimmed (cost short) and with all cards ready."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cv_files import read_image
import squad_roster as sr

DATA = SCRIPTS_DIR / "testdata" / "squad_roster"
PREBATTLE = read_image(DATA / "squad_prebattle.jpg")
HOME = read_image(DATA / "squad.jpg")
PAUSED = read_image(DATA / "battle_paused.jpg")  # cost 11: only the first two cards ready
BRIGHT = read_image(DATA / "battle_bright.jpg")

# Squad order (top row, then bottom row) and deploy-bar order (left to right).
SQUAD = ["凛御银灰", "新约能天使", "蕾缪安", "维什戴尔", "斩业星熊", "怒潮凛冬",
         "忍冬", "予愿安洁莉娜", "焰狐龙梓兰", "塔露拉", "圣聆初雪", "赤刃明霄陈"]
BAR = ["忍冬", "新约能天使", "凛御银灰", "予愿安洁莉娜", "怒潮凛冬", "焰狐龙梓兰",
       "蕾缪安", "赤刃明霄陈", "塔露拉", "圣聆初雪", "维什戴尔", "斩业星熊"]
BAR_X = [85, 219, 352, 485, 619, 752, 885, 1019, 1152, 1285, 1419, 1552]  # state_detect's card x
SUPPORT_SLOT = 6  # pre-battle screen: the empty 助战 slot ends the top row


def roster_from(bgr, cards) -> sr.Roster:
    named = [(name, bgr[y0:y1, x0:x1]) for name, (x0, y0, x1, y1) in zip(SQUAD, (c.art_box for c in cards))]
    return sr.Roster.from_images(named)


class SquadCards(unittest.TestCase):
    def test_prebattle_has_support_slot(self) -> None:
        cards = sr.find_squad_cards(PREBATTLE)
        self.assertEqual([c.row for c in cards], [0] * 7 + [1] * 6)
        self.assertEqual([c.left for c in cards[:6]], [131, 325, 518, 712, 905, 1098])

    def test_home_scrolled(self) -> None:
        cards = sr.find_squad_cards(HOME)
        self.assertEqual([c.row for c in cards], [0] * 6 + [1] * 6)
        self.assertEqual(cards[0].left, 228)

    def test_name_images(self) -> None:
        cards = sr.find_squad_cards(PREBATTLE)
        self.assertEqual(len(sr.name_images(PREBATTLE, cards[0])), 1 + len(sr.PREFIXES))


class ManualNames(unittest.TestCase):
    def test_read_without_ocr(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            names = Path(temp) / "names.json"
            out = Path(temp) / "手札"
            names.write_text('{"7":"イネス","0":"マゼラン"}', encoding="utf-8-sig")
            args = ["squad_roster.py", "read", "--image", str(DATA / "squad_prebattle.jpg"),
                    "--names", str(names), "--out", str(out)]
            with patch.object(sys, "argv", args), patch.object(sr, "capture_rgb") as capture, \
                    patch.object(sr, "WinOcr") as ocr, patch("builtins.print"):
                sr.main()
            capture.assert_not_called()
            ocr.assert_not_called()
            roster = out / "roster.json"
            cards = json.loads(roster.read_text(encoding="utf-8"))["cards"]
            self.assertEqual([(c["slot"], c["row"]) for c in cards], [(0, 0), (7, 1)])
            self.assertEqual([name for name, _ in sr.Roster.load(roster).arts], ["マゼラン", "イネス"])

    def test_live_capture_lower_layout(self) -> None:
        # The CC layout lacks the squad tabs at the bottom.
        shifted = cv2.copyMakeBorder(PREBATTLE[:-29], 29, 0, 0, 0, cv2.BORDER_REPLICATE)
        with patch.object(sr, "capture_rgb", return_value=cv2.cvtColor(shifted, cv2.COLOR_BGR2RGB)) as capture:
            bgr = sr.load_image(None, "jp.json")
        capture.assert_called_once_with("jp.json")
        names = {0: "A", 5: "B", 7: "C", 12: "D"}
        cards = sr.manual_roster(bgr, names)
        self.assertEqual([c["slot"] for c in cards], list(names))
        self.assertEqual([c["art_box"][1] for c in cards], [162, 162, 523, 523])

    def test_reject_bad_slot_maps(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "names.json"
            for bad in ('{}', '[]', '{"13":"A"}', '{"0":5}', '{"0":" "}', '{"1":"A","1":"B"}'):
                path.write_text(bad, encoding="utf-8")
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    sr.load_names(path)

    def test_mismatched_layout(self) -> None:
        with self.assertRaisesRegex(ValueError, "pre-battle"):
            sr.manual_roster(HOME, {0: "A", 1: "B"})


class SnapName(unittest.TestCase):
    POOL = ["能天使", "新约能天使", "凛冬", "怒潮凛冬", "忍冬", "龙舌兰", "焰狐龙梓兰", "安洁莉娜", "予愿安洁莉娜", "塔露拉"]

    def test_longest_shared_run_wins(self) -> None:
        # Real Windows OCR reads of the cards: leading characters dropped, junk marks added.
        self.assertEqual(sr.snap_name(["约罷天使", "．狩新约能天使", "张新约能天使", "．能关使"], self.POOL)[0], "新约能天使")
        self.assertEqual(sr.snap_name(["潮冫禀冬", "", "", "亠潮凛冬"], self.POOL)[0], "怒潮凛冬")
        self.assertEqual(sr.snap_name(["龙", "龙梓兰", "龙梓兰", "龙梓兰"], self.POOL)[0], "焰狐龙梓兰")
        self.assertEqual(sr.snap_name(["刃夂", "．．“忍冬", "忍", "愆"], self.POOL)[0], "忍冬")

    def test_short_name_not_swallowed(self) -> None:
        self.assertEqual(sr.snap_name(["塔露拉", "塔露拉"], self.POOL), ("塔露拉", 1.0))
        self.assertEqual(sr.snap_name(["安洁莉娜", "安洁莉娜"], self.POOL)[0], "安洁莉娜")

    def test_support_slot_is_no_operator(self) -> None:
        # Windows OCR on the empty 助战干员 slot; no operator name shares two characters in a row.
        pool = list(sr.load_class_table())
        self.assertEqual(sr.snap_name(["0助战千", "助戬千", "干员", ""], pool), (None, 0.0))

    def test_nothing_read(self) -> None:
        self.assertEqual(sr.snap_name(["", ""], self.POOL), (None, 0.0))
        self.assertIsNone(sr.snap_name(["愆"], self.POOL)[0])


class DeployCards(unittest.TestCase):
    def check(self, squad_bgr, battle_bgr, skip_support: bool) -> None:
        cards = sr.find_squad_cards(squad_bgr)
        if skip_support:
            cards = cards[:SUPPORT_SLOT] + cards[SUPPORT_SLOT + 1:]
        res = sr.identify_cards(battle_bgr, BAR_X, roster_from(squad_bgr, cards))
        self.assertEqual([r["name"] for r in res], BAR)
        self.assertTrue(all(r["sure"] for r in res), res)

    def test_dimmed_cards_match(self) -> None:
        self.check(PREBATTLE, PAUSED, skip_support=True)

    def test_ready_cards_match(self) -> None:
        self.check(PREBATTLE, BRIGHT, skip_support=True)

    def test_roster_from_home_screen(self) -> None:
        self.check(HOME, PAUSED, skip_support=False)
        self.check(HOME, BRIGHT, skip_support=False)

    def test_name_cards_keeps_state_fields(self) -> None:
        cards = sr.find_squad_cards(HOME)
        state = [{"x": x, "ready": i < 2} for i, x in enumerate(BAR_X)]
        named = sr.name_cards(cv2.cvtColor(PAUSED, cv2.COLOR_BGR2RGB), state, roster_from(HOME, cards))
        self.assertEqual([(c["x"], c["ready"], c["name"]) for c in named[:2]], [(85, True, "忍冬"), (219, True, "新约能天使")])


if __name__ == "__main__":
    unittest.main()
