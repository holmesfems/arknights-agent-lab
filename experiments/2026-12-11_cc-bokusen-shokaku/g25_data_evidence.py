"""Reproducible checks of conflicting visual evidence in two development recordings."""
import cv2
import numpy as np

import gauge
from g25_data import CACHE, OUT, dump
from g25_data_clock import replay


def contact(path, frames, columns, crop, destination):
    cap = cv2.VideoCapture(str(path))
    tiles = []
    try:
        for i in frames:
            cap.set(cv2.CAP_PROP_POS_FRAMES,i)
            ok,f = cap.read()
            if not ok:
                raise ValueError((path,i))
            tile = crop(f)
            cv2.putText(tile,str(i),(0,20),0,.6,(0,255,0))
            tiles.append(tile)
    finally:
        cap.release()
    image = np.vstack([np.hstack(tiles[j:j+columns]) for j in range(0,len(tiles),columns)])
    cv2.imwrite(str(OUT/destination),image)


def compare():
    path = CACHE/"water8.mp4"
    contact(CACHE/"film/E05/battle.mp4", [5247,5255,5268,5274,5281,5292,5293,5295], 2,
            lambda f:np.hstack([f[100:320,580:830],f[680:900,1200:1600]]),"E05-onset.jpg")
    contact(path, range(2035,2046), 1, lambda f:cv2.resize(
        f[38:57,215:585],(1110,57),interpolation=cv2.INTER_NEAREST),"water8-gauge.png")
    t, roi = gauge.extract(path)
    x = gauge.cursor(roi,t,path)
    telemetry, *_ = replay("water8")
    # The last cycle follows the fourth visually confirmed activation.
    cursor = 4*40 - 18 + (x-14)*38/555
    # Visible 1x interval immediately before damage text covers the orange bar.
    anchor = np.median(cursor[2037:2040]-t[2037:2040])
    rows = []
    for i in range(2020,2046):
        r = telemetry[i]
        rows.append(dict(frame=i,video_s=float(t[i]),mode=r["mode"],
                         orange_s=r["est_game_t"] or None,
                         cursor_s=round(float(cursor[i]),3) if np.isfinite(cursor[i]) else None,
                         extrapolated_1x_s=round(float(t[i]+anchor),3) if i>=2037 else None))
    dump(OUT/"water8-clock.json",rows)


if __name__ == "__main__":
    compare()

