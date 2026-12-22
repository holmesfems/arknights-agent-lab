"""After a lost battle, go from the result / contract screen back into battle with the support Mantra.

Taps: skip result screens -> contract screen -> squad (1430,850) -> support list (1380,260) ->
Mantra (locate the verified portrait, potential and S3) -> confirm (1120,750).
Checks the contract screen and the squad support slot against templates in tmp/cc/reenter/.
Exit 0 when the squad screen shows the expected support, 1 otherwise (then stop and look by hand).
"""
import argparse
import sys, time
from pathlib import Path
import cv2
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import play
from cv_files import read_image, write_image

ROOT = HERE.parents[1]
TPL = ROOT / "tmp/cc/reenter"


def score(f, tpl, y0, y1, x0, x1):
    crop = f[y0:y1, x0:x1]
    return float(cv2.matchTemplate(crop, tpl, cv2.TM_CCOEFF_NORMED).max())


def locate_mantra(f, entry, potential):
    # The daily reset moved the support from slot 3 to slot 2. A different
    # 21-DP Mantra can appear in that same slot; check the star separately.
    matches = cv2.matchTemplate(f[380:760, 136:], entry, cv2.TM_CCOEFF_NORMED)
    _, confidence, _, (dx, dy) = cv2.minMaxLoc(matches)
    if confidence < .90:
        return None
    x, y = dx + 136, dy + 380
    if score(f, potential, y+196, y+243, x+12, x+55) < .88:
        return None
    # Independent checks of the selected module and mastery badge.
    if score(f, entry[251:327, 1:149], y+248, y+330, x-2, x+152) < .90:
        return None
    return (x + entry.shape[1] // 2, 560)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence", type=Path, nargs="?")
    parser.add_argument("--profile", type=Path, default=play.DEFAULT_PROFILE, help="MuMu profile JSON (1600x900)")
    args = parser.parse_args()
    contracts = [read_image(p) for p in (TPL / "contract.png", TPL / "contract900.png") if p.is_file()]
    support = [read_image(p) for p in TPL.glob("squad_support*.png")]
    if not contracts or not support or any(img is None for img in contracts + support):
        print(f"reenter: missing or unreadable contract or squad_support templates in {TPL}, no input")
        return 1
    entry = read_image(TPL / "mantra_max_entry.png")
    potential = read_image(TPL / "mantra_max_pot.png")
    if entry is None or potential is None:
        print(f"reenter: missing or unreadable Mantra templates in {TPL}, no input")
        return 1
    evidence = args.evidence
    guarded_finish = evidence and (evidence / "finish.json").is_file()
    if guarded_finish:
        from finish_watch import load_templates, result_scene
        templates = load_templates(TPL.parent)
    r = play.Runner(args.profile.resolve(), evidence or TPL)
    try:
        t0 = time.time()
        frame_number = 0
        while True:
            f = r.frame()
            if evidence:
                # Save the transitions before advancing through a possible clear.
                write_image(evidence / f"result_{frame_number:02d}.png", cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
                frame_number += 1
            s = max(score(f, tpl, 720, 910, 820, 1110) for tpl in contracts)
            if s >= 0.85:
                write_image(TPL / "last_contract.png", cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
                break
            # A 56-kill run can still be paused at the last deployment check.
            # Never dismiss a unit or touch the board while looking for results.
            if r.state(f).get("scene") in ("battle_paused", "battle_running"):
                print("reenter: battle still on screen, leaving it untouched")
                return 1
            if guarded_finish:
                name = result_scene(cv2.cvtColor(f, cv2.COLOR_RGB2BGR), templates)
                if name not in ("new_record", "objectives", "result"):
                    print("reenter: unverified screen after handoff, no input")
                    return 1
            if time.time() - t0 > 60:
                print(f"reenter: contract screen not found (score {s:.3f})")
                return 1
            if guarded_finish and name in ("new_record", "objectives"):
                r.tap(1474, 820)
            else:
                r.tap(800, 450)
            time.sleep(4.5 if guarded_finish else 2.0)
        time.sleep(1.0)
        for xy, w in (((1430, 850), 3.0), ((1380, 260), 3.0)):
            r.tap(*xy)
            time.sleep(w)
        f = r.frame()
        xy = locate_mantra(f, entry, potential)
        if xy is None:
            write_image(TPL / "check_list.png", cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
            print("reenter: verified Mantra missing, check support list")
            return 1
        for xy, w in ((xy, 2.5), ((1120, 750), 4.0)):
            r.tap(*xy)
            time.sleep(w)
        f = r.frame()
        s = max(score(f, tpl, 90, 500, 1260, 1500) for tpl in support)
        if evidence:
            write_image(evidence / "return_squad.png", cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
        print(f"reenter: squad support score {s:.3f}")
        return 0 if s >= 0.85 else 1
    finally:
        r.close()


if __name__ == "__main__":
    raise SystemExit(main())
