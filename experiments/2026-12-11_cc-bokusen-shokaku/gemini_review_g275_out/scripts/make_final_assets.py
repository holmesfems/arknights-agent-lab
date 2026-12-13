import cv2
import json
import csv
import numpy as np
from pathlib import Path
import sys

ROOT = Path(r"g:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab")
EXP = ROOT / "experiments" / "2026-12-11_cc-bokusen-shokaku"
G275 = EXP / "g275"
OUT = EXP / "gemini_review_g275_out"
P4_OUT = OUT / "phase4_sync"
P5_OUT = OUT / "phase5_tactics"
sys.path.insert(0, str(EXP))
sys.path.insert(0, str(G275))
from lab_routes import TILES as SIM_TILES

# 1. Phase 5 Range Comparison Diagram: Standard (Wang(1,1), Mantra(2,1)) vs Swapped bridge_wide (Mantra(1,1), Wang(2,1))
def make_phase5_diagram():
    # Two panels side-by-side: 640x400 each -> 1280x400
    def draw_panel(title, wang_pos, mantra_pos, show_stone02=False):
        W, H = 640, 410
        img = np.full((H, W, 3), 24, dtype=np.uint8)
        cv2.putText(img, title, (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 110), 1, cv2.LINE_AA)
        gx0, gy0 = 20, 45
        cw, ch = 60, 50

        # Mantra base range (3-1 facing right): dx in 0..2 for dy in -1..1, plus (3,0)
        mx, my = mantra_pos
        m_base = {(mx + dx, my + dy) for dx in range(3) for dy in (-1, 0, 1)} | {(mx + 3, my)}
        # Mantra S3 range (3-17 facing right): dx in 0..3 for dy in -1..1, plus dx in 1..3 for dy in (-2, 2)
        m_s3 = {(mx + dx, my + dy) for dx in range(4) for dy in (-1, 0, 1)} | {(mx + dx, my + dy) for dx in (1, 2, 3) for dy in (-2, 2)}
        # Wang range (3-3 facing right): dx in 0..3, dy in -1..1
        wx, wy = wang_pos
        w_rng = {(wx + dx, wy + dy) for dx in range(4) for dy in (-1, 0, 1)}

        for y in range(6):
            for x in range(10):
                x0, y0 = gx0 + x * cw, gy0 + y * ch
                t = SIM_TILES.get((x, y), {})
                tk = t.get("tileKey", "")
                ht = t.get("heightType", "")
                if tk == "tile_character":
                    col = (55, 45, 70)
                elif tk == "tile_start":
                    col = (35, 35, 110)
                elif tk == "tile_end":
                    col = (110, 50, 30)
                elif ht == "HIGHLAND":
                    col = (75, 75, 80)
                elif tk == "tile_telout":
                    col = (90, 70, 30)
                elif tk == "tile_fence_bound":
                    col = (40, 70, 85)
                else:
                    col = (45, 48, 52)
                cv2.rectangle(img, (x0, y0), (x0 + cw - 2, y0 + ch - 2), col, -1)

                # Highlight Mantra S3 & base
                if (x, y) in m_s3:
                    overlay = img[y0:y0+ch-2, x0:x0+cw-2].copy()
                    tint = np.full_like(overlay, (180, 70, 210))
                    alpha = 0.42 if (x, y) in m_base else 0.22
                    img[y0:y0+ch-2, x0:x0+cw-2] = cv2.addWeighted(overlay, 1 - alpha, tint, alpha, 0)

                # Highlight Stone (0,2) vertical beam (0,0..5) vs horizontal risk (0..3,2)
                if show_stone02 and x == 0:
                    cv2.rectangle(img, (x0+2, y0+2), (x0+cw-4, y0+ch-4), (0, 230, 255), 2)

                cv2.rectangle(img, (x0, y0), (x0 + cw - 2, y0 + ch - 2), (95, 95, 100), 1)
                cv2.putText(img, f"{x},{y}", (x0 + 3, y0 + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (170, 170, 180), 1)

                # Mark critical tiles
                if (x, y) == (4, 0):
                    lbl = "BLUE IN" if (x,y) in m_base else "LOST BASE!"
                    c = (100, 255, 140) if (x,y) in m_base else (80, 80, 255)
                    cv2.putText(img, lbl, (x0+2, y0+ch-6), cv2.FONT_HERSHEY_SIMPLEX, 0.30, c, 1)
                elif (x, y) == (5, 3):
                    lbl = "CAGE IN S3" if (x,y) in m_s3 else "LOST S3!"
                    c = (100, 255, 140) if (x,y) in m_s3 else (80, 80, 255)
                    cv2.putText(img, lbl, (x0+2, y0+ch-6), cv2.FONT_HERSHEY_SIMPLEX, 0.30, c, 1)
                elif (x, y) == (4, 2):
                    lbl = "FISH BASE" if (x,y) in m_base else "NO BASE"
                    c = (100, 255, 140) if (x,y) in m_base else (80, 150, 255)
                    cv2.putText(img, lbl, (x0+2, y0+ch-6), cv2.FONT_HERSHEY_SIMPLEX, 0.30, c, 1)
                elif show_stone02 and (x, y) == (0, 2):
                    cv2.putText(img, "STN 45.3", (x0+2, y0+ch-6), cv2.FONT_HERSHEY_SIMPLEX, 0.31, (0, 255, 255), 1)
                elif show_stone02 and (x, y) == (0, 1):
                    cv2.putText(img, "TELOUT?", (x0+2, y0+ch-6), cv2.FONT_HERSHEY_SIMPLEX, 0.31, (0, 200, 255), 1)

        # Draw operators
        for name, (ox, oy), col in [
            ("WANG", wang_pos, (80, 220, 255)),
            ("MANTRA", mantra_pos, (230, 110, 255)),
            ("TRAGO", (4, 1), (120, 255, 160)),
            ("MAG", (2, 2), (255, 210, 100)),
            ("CLOS", (2, 3), (180, 220, 180)),
        ]:
            px = int(gx0 + (ox + 0.5) * cw)
            py = int(gy0 + (oy + 0.5) * ch)
            cv2.circle(img, (px, py), 14, col, -1)
            cv2.putText(img, name[:4], (px - 15, py + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.34, (0, 0, 0), 1)

        # Legend
        cv2.putText(img, "Purple(bright)=Mantra Base | Purple(light)=Mantra S3 | Cyan box=Stone(0,2) vert beam",
                    (12, H - 36), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (210, 210, 220), 1, cv2.LINE_AA)
        if show_stone02:
            cv2.putText(img, "LOSS: Mantra@(1,1) drops (5,3) from S3 and (4,0)/(4,2) from Base; (0,1) auto-stone unverified",
                        (12, H - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (90, 120, 255), 1, cv2.LINE_AA)
        else:
            cv2.putText(img, "D02 Standard: Mantra@(2,1) covers (5,3) cage in S3 & (4,0)+(4,2) in Base range",
                        (12, H - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (120, 255, 150), 1, cv2.LINE_AA)
        return img

    p1 = draw_panel("Standard D02: Wang@(1,1) + Mantra@(2,1)", (1, 1), (2, 1), False)
    p2 = draw_panel("bridge_wide: Mantra@(1,1) + Wang@(2,1) + Stone@(0,2)", (2, 1), (1, 1), True)
    cv2.imwrite(str(P5_OUT / "phase5_wang_mantra_swap_diagram.png"), np.hstack([p1, p2]))
    print("Saved phase5_wang_mantra_swap_diagram.png")

make_phase5_diagram()

# 2. Save Phase 3 Cross-check JSON
p3_cross = {
    "summary": "Independent fish verification across unused 30fps HD G01, water8, and run50 cross-checked against g275/shoal.py (Q) and HUMAN_RULINGS.md.",
    "cases": [
        {
            "id": "F-IND-01",
            "recording": "G01 (unused 30fps HD)",
            "frames": "f=6470..6530 (128.0..130.0s)",
            "observed": "Submerged fish at (4,3) -> (4,2) when (4,2) Empty",
            "matches_Q": True,
            "note": "Normal upward swim on open character tile."
        },
        {
            "id": "F-IND-02",
            "recording": "G01 (unused 30fps HD)",
            "frames": "f=7470..7882 (146.63..154.34s)",
            "observed": "Submerged Fish2 at (4,2) jumps BACKWARD to (4,3) at f=7666 (150.04s) despite NO glyph on (3,2) (only Magallan S1 drone + frozen physical fish); then at f=7870 (153.90s), while (4,2) is 100% visually EMPTY, Fish2 on (4,3) SURFACES LEFT onto (3,3) instead of jumping back up to (4,2).",
            "matches_Q": False,
            "counterexample_severity": "CRITICAL_MATHEMATICAL_COUNTEREXAMPLE",
            "proof": "Because column x=2 is all HIGHLAND, every ground path from (4,2) and (4,3) to goal (4,-1) satisfies weight((4,2)) <= weight((3,3)) regardless of (3,2) or (3,1) state. Because (4,2) is visibly Empty while (3,3) is road (None), Q's tie-breaker (weight, glyph is None, order, q) MUST strictly choose (4,2) over (3,3) and can NEVER surface onto (3,3) at f=7870. Also Q ignores ally/drone occupancy on (3,2) at f=7666.",
            "candidate_mechanisms": [
                "Previous-tile / anti-backtrack exclusion (Fish2 just left (4,2) at 150.04s, so (4,2) is excluded on next hop at 153.90s)",
                "No Empty-over-road priority tie-break (direction order left (3,3) beats up (4,2) on equal path weight)",
                "Ally unit / Magallan drone occupancy on (3,2) blocks submerged fish entry at 150.04s"
            ],
            "evidence": ["phase3_fish/G01_FIND02_superzoom_lifecycle.png", "phase3_fish/G01_FIND02_micro_7572_7688.png", "phase3_fish/G01_FIND02_micro_7780_7895.png", "phase3_fish/G01_FIND02_before_after.png"]
        },
        {
            "id": "F-IND-03",
            "recording": "G01 (unused 30fps HD)",
            "frames": "f=7485..7530 (147.12..148.61s)",
            "observed": "Submerged fish on (4,3) surfaces left onto (3,3) at f=7500 (147.62s) while (4,2) is occupied by another Fish glyph (Fish2).",
            "matches_Q": True,
            "note": "Consistent with D02-20/21, W8-15/16, and Q."
        },
        {
            "id": "F-IND-04",
            "recording": "water8 (8fps)",
            "frames": "f=1982..2001 (153.0..155.7s)",
            "observed": "Submerged fish at (4,2) moves backward to (4,3) when (3,2)/(3,1) blocked.",
            "matches_Q": True,
            "note": "Matches Q backward detour rule."
        },
        {
            "id": "F-IND-05",
            "recording": "water8 (8fps)",
            "frames": "f=1944..2044 (149.49..156.72s)",
            "observed": "SELF-CORRECTION: High-resolution 3-frame strip (water8_upper_micro_1944_2044.png) confirms TWO separate upper-lane fish: (1) surfaced fish appearing at (3,0) during f=1980..1983 (152.7..155.0s) and leaking at f=2044 (156.72s), matching HUMAN_RULINGS W8-03 & W8-05; (2) trailing upper-lane fish walking (7,0)->(6,0)->(5,0) without submerging on isolated (6,0), still at (5,0) at f=2044.",
            "matches_Q": True,
            "note": "Confirms W8-03/W8-05 and corrects earlier GEMINI_OBSERVATION conflation; also confirms fish do NOT submerge on isolated post-mountain (6,0)."
        },
        {
            "id": "F-IND-06",
            "recording": "run50 (4fps)",
            "frames": "f=670..685 (~108..112s)",
            "observed": "Fish reaches checkpoint (5,3) and turns upward/left; does not enter (4,3) prematurely.",
            "matches_Q": True,
            "note": "Consistent with route 20/21/33 checkpoint geometry."
        }
    ]
}
with open(OUT / "phase3_crosscheck.json", "w", encoding="utf-8") as f:
    json.dump(p3_cross, f, indent=2, ensure_ascii=False)

# 3. Save Phase 4 Divergence Catalog JSON
p4_div = {
    "divergences": [
        {
            "id": "DIV-01",
            "case": "Run 50 (13-op clear) — 0/384 collapse in C+ & Q",
            "first_divergence_t": "33.7s - 38.0s (run50 f=314..329)",
            "real_video_fact": "Initial (9,2) Camp spawns 2 Caoge at 21.4s. They walk (9,2)->(9,5)->(7,5)->(7,4) and are killed around (7,4) by ~34.4s (f=317, 3498 dmg). Meanwhile Tragodia (8,2) attacks Tidal Writer #7 on (9,2) at 33.67s, bursts Nervous Impairment at 34.39s/35.44s, and all 3 Tidal Writers (#7,#9,#11) die by 41.55s (f=375) with ZERO Camp written on (9,3) or (9,4) (both tiles remain visibly empty red-X through 110.43s f=679).",
            "sim_behavior": "In C+ (seed 27597) and Q, (9,2) Caoge #60/#61 reach (7,3)/(7,2) at 36.9s/38.5s and steal Tragodia's target priority away from #7/#9. Tidal Writers survive until 48.1s-49.7s, writing Camp on (9,3) at 38.0s and (9,4) at 48.0s -> 60s/100s print spawns 8 Caoge instead of 4 -> 2 Caoge leak at 110.5s across all 384 seeds.",
            "evidence": ["phase4_sync/run50_20_36s_caoge_trace.png", "phase4_sync/run50_right_lane_zoom_20_110s.png", "phase4_sync/run50_t20_110s_overview.png"]
        },
        {
            "id": "DIV-02",
            "case": "Flying Enemy (Cloud Thief) Deceleration & Detonation Delay",
            "first_divergence_t": "22.5s - 41.0s (D02/H01) and 124s - 139s (D02 Wave 3)",
            "real_video_fact": "Across all 9 altitude-calibrated tracks (D02x3, H01x3, D02 Wave 3x3), Cloud Thieves move at a razor-constant 0.04977 +- 0.0016 tiles/s (= Arknights minimum floor 0.10 x 0.50 = 0.0500 tiles/s, R2=0.9995, RMSE=0.0070 tiles) even during 2-stone-only non-overlapping windows (32.65-34.95s: 0.0506/0.0510; 37.00-39.15s: 0.0477/0.0514 tiles/s). Stone detonation delay is 1.35-1.40s.",
            "sim_behavior": "Model B (pure 1-layer multiplicative 0.5^n) predicts 0.1625 tiles/s during 2-stone windows (RMSE=0.68 tiles) and collapses all dev trials. Models C/C+/P/Q introduce an ad-hoc air-only cap 0.075 (0.075x0.65=0.04875) while keeping stone_delay=1.25s and treating 0.075 as unverified.",
            "evidence": ["phase2_flying/phase2_altitude_calibrated_plot.png", "phase2_flying/D02_stones_22_42s.png", "phase2_flying/phase2_piecewise_windows.json"]
        },
        {
            "id": "DIV-03",
            "case": "D02 & water8 Fish Invasion Timing & 112-122s Paralysis/Cage Cluster",
            "first_divergence_t": "116.5s - 119.7s (same kill count = 15, completely different board!)",
            "real_video_fact": "D02: Right cage (6,3) holds 5 enemies including a fish (BLK 6) at 119.68s; (3,1) is empty at 133.01s; both fish held at (5,3) until 140.46s; leak at 169.37s. water8: All 3 Tidal Writers paralyzed at 119.6s (W8-10), right cage holds fish at 122.05s, Muelsyse water clone alive; leak at 156.72s (surfaced fish from (3,1)->(3,0)->(4,0)).",
            "sim_behavior": "Q under-models Tidal Writer paralysis (1 vs 2-3), letting #7/#9 destroy right cage (6,3) prematurely at 117.3s/119.7s. D02 fish #19 escapes at 116.5s, surfaces at (3,0) at 132.5s, leaks at 157.5s (-11.9s). water8 loses water clone at 119.98s -> INVALID no free clone at 122.33s, Tragodia/Closure die at 125.5-125.8s, #76 leaks at 134.0s (-22.7s).",
            "evidence": ["phase4_sync/sync_D02_video_vs_Q.png", "phase4_sync/sync_water8_video_vs_Q.png"]
        },
        {
            "id": "DIV-04",
            "case": "SilverAsh-first Strategy Early Death (33.1s in Q vs Alive past 39s in silver7)",
            "first_divergence_t": "29.1s - 33.1s (silver7 f=545..660)",
            "real_video_fact": "In silver7.mp4, SilverAsh on (3,0) takes minor damage under Closure S2 (f=545, f=558), gains blue shield/heal at f=560, takes ~737-757 dmg after Closure S2 ends (f=620), and survives past f=660 (~39s).",
            "sim_behavior": "P & Q switched Caoge ATK transfer to base_transfer=False (buffed ATK), inflating Quhitsum ATK from 1200 to ~1740 and killing SilverAsh at 33.1s in all 6 long silver_* trials (INVALID absent at 67.51s).",
            "evidence": ["phase4_sync/silver7_silverash_28_38s.png"]
        },
        {
            "id": "DIV-05",
            "case": "New 8 Reserved Trials (ice cohort) — 0/8 Valid in Q (1/8 in C)",
            "first_divergence_t": "116.12s - 120.54s (6/8 trials), 133.3s (2/8 trials)",
            "real_video_fact": "All 8 ice trials share the same 5-slot Muelsyse water-clone archetype and continued past 120s on real device.",
            "sim_behavior": "Q fails 8/8: 3x missing right cage @(6,3) at 119.55-119.66s, 3x no free clone at 116.12-120.54s, 2x early fish #19 leak at 133.3s — identical root cause to DIV-03 (112-120s Tidal Writer paralysis & right cage survival).",
            "evidence": ["g275/eval/FINAL.md"]
        },
        {
            "id": "DIV-06",
            "case": "Tragodia Cage Suppression of Fortune (Run 50 Prints #5-6 vs #7-8)",
            "first_divergence_t": "260.2s & 300.1s in Run 50",
            "real_video_fact": "Run 50 (6,0) Fortune activated on Prints #5 (180.2s) and #6 (220.2s) when unoccupied (+5 DP, extra fish from (5,5)), and was SUPPRESSED on BOTH Prints #7 (260.2s) and #8 (300.1s) when Tragodia's cage occupied (6,0).",
            "sim_behavior": "Low-op simulator (g275/SPEC.md) keeps cage suppression OFF by default (only enabled conditionally in 13-op C/C+).",
            "evidence": ["run50_evidence/run50_p5_p6_wealth_cage_zoom.png", "run50_evidence/run50_p7_p8_wealth_cage_zoom.png"]
        },
        {
            "id": "DIV-07",
            "case": "Fish Movement Rule Q Counterexample (Unused HD G01)",
            "first_divergence_t": "150.04s & 153.90s (G01 f=7666..7882)",
            "real_video_fact": "Submerged fish on (4,2) backtracked to (4,3) when (3,2) had only Magallan drone + frozen physical fish, then surfaced left to (3,3) at 153.90s despite (4,2) being 100% empty.",
            "sim_behavior": "Q's (weight, glyph is None, order, q) tie-breaker mathematically forces (4,3)->(4,2) loop and cannot reproduce (4,3)->(3,3) surfacing; Q also fails G01 as DEFEAT @ 144.8s (#18 leak) vs real survival to 161.95s.",
            "evidence": ["phase3_fish/G01_FIND02_superzoom_lifecycle.png"]
        }
    ]
}
with open(OUT / "phase4_divergences.json", "w", encoding="utf-8") as f:
    json.dump(p4_div, f, indent=2, ensure_ascii=False)
print("Saved phase3_crosscheck.json and phase4_divergences.json")
