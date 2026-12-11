"""Extract the cyclic orange gauge with the white cursor below the kill count."""
from pathlib import Path
import cv2
import numpy as np

BASE = Path(__file__).resolve().parent
REF = Path("F:/home/downloads/39479869860-1-192.mp4")
REC = BASE.parents[1] / "tmp/cc/rec/run24.mp4"


def extract(path):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise FileNotFoundError(path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    rows = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        scale = frame.shape[1] / 1280
        roi = frame[round(65*scale):round(87*scale), round(350*scale):round(935*scale)]
        rows.append(cv2.resize(roi, (585, 22)))
    cap.release()
    return np.arange(len(rows))/fps, np.array(rows)


def read_fill(rgb, cycle):
    """Paused normal view, known forward phase. Caller checks expected range."""
    scale = rgb.shape[1]/1280
    crop = rgb[round(65*scale):round(87*scale), round(350*scale):round(935*scale), ::-1]
    roi = cv2.resize(crop, (585,22))
    x = cursor(roi[None], np.array([0]), None)[0]
    return 40*cycle - 18 + (x-14)*38/555


def cursor(rows, t, path):
    """Locate a narrow vertical white line with orange fill on its left."""
    out = []
    start = 0
    for a in np.array_split(rows, max(1, len(rows)//180)):
        lum = a[:, 5:17, :, :2].mean(axis=(1,3))
        red = a[:, 8:14, :, 2].mean(axis=1) - a[:, 8:14, :, 0].mean(axis=1)
        score = lum - (np.roll(lum, 4, 1) + np.roll(lum, -4, 1))/2
        left = np.roll(red, 5, 1)
        score += 0.32*(left - np.roll(red, -5, 1))
        score[(left < 16) | (lum < 42)] = 0
        score[:, :14] = score[:, 572:] = 0
        # Near empty, bright UI effects can dominate the nearly invisible cursor.
        seconds = t[start:start+len(a)]
        for low in BOUNDS.get(path, [])[2::2]:
            limit = 22 + np.maximum(0, seconds-low)*31 + np.maximum(0, low-seconds)*570
            score[np.arange(585)[None,:] > limit[:,None]] = 0
        start += len(a)
        x = score.argmax(axis=1)
        out.extend(np.where(score.max(axis=1) > 35, x, np.nan))
    return np.array(out)



# Manually checked video seconds for the first visible frame, each reversal
# (full, empty), and the final readable frame. Specific to these two files.
BOUNDS = {
    REF: [52.90,91.10,96.47,147.73,151.30,172.25,173.27,275.07,281.70,
          372.37,378.0,551.60,553.60,622.07,627.17,691.07,692.07,697.96],
    REC: [30.50,81.15,83.15,132.88,134.88,175.02,177.02,227.15,229.15,266.25],
}


def timeline(path, t, x):
    """Unwrap the 38 s fill and 2 s drain. Reject implausible cursor jumps."""
    bounds = BOUNDS[path]
    keep = (t >= bounds[0]-.001) & (t <= bounds[-1]+.001)
    t, x = t[keep], x[keep]
    phase = np.searchsorted(bounds[1:-1], t)
    ratio = np.clip((x-14)/555, 0, 1)
    g = 40*(phase//2) - 18 + np.where(phase%2, 40-2*ratio, 38*ratio)
    # Anchor full/empty transitions and constrain both sides by playback speed.
    max_speed = 2.05 if path == REF else 1.05
    anchors = [0] + [20+40*(i//2)+2*(i%2) for i in range(len(bounds)-2)]
    valid = np.isfinite(g)
    for sec, value in zip(bounds, anchors):
        delta = (t-sec)*max_speed
        valid &= (g >= value+np.minimum(0, delta)-.22) & (g <= value+np.maximum(0, delta)+.22)
    # Find a long consistent subsequence. Allow quantization and compression noise.
    idx = np.flatnonzero(valid)
    scores = np.ones(len(idx), dtype=int)
    prev = np.full(len(idx), -1)
    for k, i in enumerate(idx):
        j = max(0,k-180)
        a = idx[j:k]
        diff = g[i]-g[a]
        ok = (diff >= -.09) & (diff <= (t[i]-t[a])*max_speed+.12)
        if ok.any():
            best = j+np.argmax(scores[j:k]*ok)
            scores[k], prev[k] = scores[best]+1, best
    k = scores.argmax()
    used = np.zeros(len(t), bool)
    while k >= 0:
        used[idx[k]] = True
        k = prev[k]
    # Suppress one-frame jitter before imposing monotonicity.
    values = np.interp(t,t[used],g[used])
    smooth = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(values,2,mode='edge'),5), axis=1)
    smooth[0] = 0
    return t, np.maximum.accumulate(np.maximum(0,smooth)), used


def lookup(t, g, sec):
    """Return the video interval for the nearest observed game time."""
    if not g[0] <= sec <= g[-1]:
        raise ValueError(f"outside {g[0]:.2f}..{g[-1]:.2f}")
    v = g[np.argmin(abs(g-sec))]
    a, b = np.searchsorted(g,v), np.searchsorted(g,v,side='right')-1
    return round(float(t[a]),3), round(float(t[b]),3)



# Seconds at the end of each action panel, manually matched by operator to
# Run 24, in execution order. Approximate within the panel transition.
ACTIONS = [
    ('s001_deploy_saileach', 54.9, 33.75),
    ('s002_deploy_ines_shadow', 56.2, 35.5),
    ('s004_saileach_s1', 61.2, 41),
    ('s006_deploy_closure', 67.8, 47.75),
    ('s007_deploy_cmd_center', 69.3, 49.25),
    ('s008_closure_s2', 70.2, 50),
    ('s010_deploy_ines', 71.6, 53),
    ('s012_deploy_silverash', 73.9, 56),
    ('s013_silverash_s3', 74.5, 57),
    ('s015_deploy_mantra', 76.3, 60),
    ('s017_knife_mountain', 80.8, 67.5),
    ('s019_place_mountain', 82.5, 70),
    ('s021_retreat_ines', 92.7, 77),
    ('s023_deploy_tragodia', 94.1, 79.5),
    ('s024_mantra_s3', 95.6, 80),
    ('s026_tragodia_s3_107', 107.5, 89.25),
    ('s027_knife_wealth', 110.7, 91.5),
    ('s029_saileach_s1_122', 122.3, 106),
    ('s030_retreat_closure', 123.8, 107),
    ('s032_deploy_hoshiguma', 133, 112),
    ('s034_retreat_silverash', 137.9, 118),
    ('s035_deploy_suzuran', 138.8, 120.5),
    ('s037_suzuran_s3_150', 150.6, 138),
    ('s039_saileach_s1_157', 156.7, 151),
    ('s175_hoshiguma_s3', 175.5, 182),
    ('s192_mantra_s3', 192.3, 189),
    ('s199_tragodia_s3', 199.5, 190),
    ('s203_saileach_s1', 202, 192),
    ('s250_hoshiguma_stop', 256.6, 213),
    ('s263_retreat_saileach', 263.2, 218.5),
    ('s264_deploy_exusiai', 264.5, 221.5),
    ('s266_deploy_delivery', 266.4, 224),
    ('s296_exusiai_s3', 296.6, 233.25),
    ('s302_retreat_exusiai', 302.9, 235.25),
    ('s305_suzuran_s3', 293.1, 239.75),
    ('s307_deploy_ines', 307.2, 242.5),
    ('s326_retreat_ines', 326.3, 251),
    ('s327_deploy_ascalon', 327.8, 254),
    ('s329_place_wealth', 329.6, 255.75),
    ('s335_hoshiguma_s3', 335.1, 260),
]


def generate(cache=False, reference_only=False):
    import json
    tracks = []
    for path in ([REF] if reference_only else [REF, REC]):
        if cache:
            with np.load(REC.parent / (path.stem + ".npz")) as a:
                t, rows = a["t"], a["rows"]
        else:
            t, rows = extract(path)
        tracks.append(timeline(path,t,cursor(rows,t,path)))
        del rows
    t,g,used = tracks[0]
    gaps = lambda times,mask: [[round(float(a),3),round(float(b),3)]
                               for a,b in zip(times[mask][:-1],times[mask][1:]) if b-a>.5]
    index = {"source":REF.name, "fps":30, "columns":["game_s","first_video_s","last_video_s"],
             "interpolated_over_0.5s":gaps(t,used), "intervals":[]}
    starts = np.flatnonzero(np.r_[True,np.diff(g)>0])
    for i,j in zip(starts, np.r_[starts[1:],len(g)]):
        index["intervals"].append([round(float(g[i]),5),round(float(t[i]),3),round(float(t[j-1]),3)])
    (BASE/"game_time.json").write_text(json.dumps(index,separators=(',',':')).replace('],[','],\n[')+'\n')
    if reference_only:
        return
    rt,rg,ru = tracks[1]
    report = []
    for sid,ref,rec in ACTIONS:
        a,b = np.interp(ref,t,g),np.interp(rec,rt,rg)
        report.append(dict(id=sid,ref_video_s=ref,run24_video_s=rec,ref_game_s=round(float(a),2),
                           run24_game_s=round(float(b),2),late_s=round(float(b-a),2),
                           reference_at_run24_s=lookup(t,g,b)))
    (BASE/"run24_delta.json").write_text(json.dumps({"run24_gaps":gaps(rt,ru),"actions":report},indent=2)+'\n')
    print(len(g), len(index["intervals"]),g[-1],index["interpolated_over_0.5s"], gaps(rt,ru))


if __name__ == "__main__":
    import argparse, json
    parser = argparse.ArgumentParser()
    parser.add_argument("--at", type=float, help="look up game seconds in game_time.json")
    parser.add_argument("--cache", action="store_true", help="read previously extracted ROI arrays")
    parser.add_argument("--reference-only", action="store_true", help="only rebuild game_time.json")
    args = parser.parse_args()
    if args.at is None:
        generate(args.cache, args.reference_only)
    else:
        a = np.array(json.loads((BASE/"game_time.json").read_text())["intervals"])
        if not a[0,0] <= args.at <= a[-1,0]:
            parser.error("outside indexed battle time")
        print("game_s, first_video_s, last_video_s:", *a[np.argmin(abs(a[:,0]-args.at))])

