import cv2, sys, os
cap = cv2.VideoCapture(sys.argv[1]); o = sys.argv[2]; os.makedirs(o, exist_ok=True)
for t in [float(x) for x in sys.argv[3:]]:
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = cap.read()
    if ok: cv2.imwrite(f"{o}/t{t:.1f}.jpg", f)
print("done")
