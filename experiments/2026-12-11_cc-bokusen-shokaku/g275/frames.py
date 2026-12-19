"""Decode evidence frames offline, with no overlays or audio."""
from pathlib import Path
import cv2
out=Path(__file__).resolve().parent
cap=cv2.VideoCapture('../../tmp/cc/film/D02/battle.mp4')
for i in [315,350,421,840,1214,2220,2619]:
    cap.set(1,i)
    ok,frame=cap.read()
    assert ok and cap.get(1)==i+1
    cv2.imwrite(str(out/f'f{i}.png'),frame)

