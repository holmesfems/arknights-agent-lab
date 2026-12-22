"""Keep the current game-only recorder alive during a manual finish. No input."""

import json
from pathlib import Path
import shutil
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from cv_files import read_image, write_image


def is_deep(row):
    kills = row.get("enemies")
    return row.get("id") in {"x10_bagpipe2", "v16_to_end", "u09_shot"} or (
        isinstance(kills, list) and len(kills) == 2
        and isinstance(kills[0], int) and kills[0] >= 56
    )


# Compare stable UI elements, avoiding names, the central operator and the score.
_REGIONS = {
    "new_record": [(1040, 230, 1390, 486), (1418, 794, 1542, 847)],
    "objectives": [(648, 368, 960, 435), (1418, 794, 1542, 847)],
    "result": [(1292, 88, 1506, 310), (1280, 804, 1557, 875)],
    "contract": [(1300, 792, 1570, 882), (637, 24, 831, 86)],
}


def load_templates(cc):
    import cv2
    templates = []
    for name, boxes in _REGIONS.items():
        for folder in ("clear920", "clear900"):
            file = cc / folder / (name + ".png")
            if not file.is_file():
                continue
            image = read_image(file)
            if image is None or image.shape[:2] != (900, 1600):
                continue
            regions = []
            for x0, y0, x1, y1 in boxes:
                patch = image[y0:y1, x0:x1].copy()
                if cv2.meanStdDev(patch)[1].max() < 8:
                    break  # a flat crop would match every screen
                regions.append(((x0, y0, x1, y1), patch))
            if len(regions) == len(boxes):
                templates.append((name, regions))
    return templates


def result_scene(bgr, templates):
    import cv2
    if bgr.shape[:2] != (900, 1600):
        return None
    for name, regions in templates:
        if all(cv2.matchTemplate(bgr[y0:y1, x0:x1], patch, cv2.TM_CCOEFF_NORMED)[0, 0] >= .89
               for (x0, y0, x1, y1), patch in regions):
            return name
    return None


def wait_for_result(sample, must_stop, *, clock=time.monotonic, sleep=time.sleep):
    """Only accept a known end screen after 3 s. A pause or black frame is inconclusive."""
    previous = since = None
    while True:
        reason = must_stop()
        if reason:
            return None, reason
        current = sample()
        if current != previous:
            previous, since = current, clock()
        elif current and clock() - since >= 3:
            return current, "confirmed"
        sleep(.25)


def record_finish(out: Path, recorder, recording_start, *, profile: Path | None = None):
    import cv2
    import play

    cc = out.parents[1]
    stop = out / "stop"
    start = time.perf_counter()
    # The recorder itself has a 30 minute hard cap, including the original battle.
    deadline = min(start + 900, recording_start + 1795)
    print(f"FINISH {out.name}: recording continues, waiting for the result (no input)", flush=True)
    templates = load_templates(cc)
    runner = play.Runner(profile or play.DEFAULT_PROFILE, out)
    last = None

    def sample():
        nonlocal last
        last = cv2.cvtColor(runner.frame(), cv2.COLOR_RGB2BGR)
        if not (out / "handoff.png").exists():
            write_image(out / "handoff.png", last)
        return result_scene(last, templates)

    def must_stop():
        if stop.exists():
            return "stop-file"
        if recorder.poll() is not None:
            return "recorder-exited"
        if time.perf_counter() >= deadline:
            return "timeout"
        if shutil.disk_usage(out).free < 5 * 1024**3:
            return "low-disk"

    try:
        scene, reason = wait_for_result(sample, must_stop)
        if last is not None:
            write_image(out / "end_screen.png", last)
        info = dict(scene=scene, reason=reason, extra_seconds=round(time.perf_counter() - start, 3))
        (out / "finish.json").write_text(json.dumps(info) + "\n", encoding="utf8")
        print(f"FINISH {out.name}: {reason} {scene or ''}", flush=True)
    finally:
        runner.close()
