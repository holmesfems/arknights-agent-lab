import sys,os,time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import picker as P
names=sys.argv[1].split(",")
with P.open_backend(P.cfg) as be:
    f,m=P.pick_filtered(be,names)
    print("found",list(f),"missing",m,flush=True)
    if not m and "--confirm" in sys.argv:
        time.sleep(1); be.click_rel(1475/1600,845/900,force=True); time.sleep(1.5); print("confirmed")
