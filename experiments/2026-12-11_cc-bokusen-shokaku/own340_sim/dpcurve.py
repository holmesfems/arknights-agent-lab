import sys, json, cv2
sys.path.insert(0, r"G:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab\scripts")
import state_detect
prof = json.load(open(r"G:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab\knowledge\profiles\mumu-cn.json", encoding="utf8"))
D = r"G:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab\tmp\cc\film"
for run in sys.argv[1:]:
    rows = {json.loads(l)["id"]: json.loads(l) for l in open(f"{D}/{run}/index.jsonl", encoding="utf8")}
    w0, g0 = rows["s20_knife1"]["wall_s"], rows["s20_knife1"]["game_t"]
    w1 = rows["s21_wait_17"]["wall_s"]
    v = cv2.VideoCapture(f"{D}/{run}/battle.mp4")
    last = None; out = []
    t = w0 + 0.3
    while t < w1:
        v.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = v.read()
        if not ok: break
        st = state_detect.detect_state(cv2.cvtColor(f, cv2.COLOR_BGR2RGB), prof, with_cards=False, fields={"cost"})
        c = st.get("cost")
        if c is not None and c != last:
            out.append((round(g0 + (t - w0), 2), c)); last = c
        t += 0.1
    jumps = [(out[i][0], out[i][1] - out[i-1][1]) for i in range(1, len(out)) if out[i][1] - out[i-1][1] >= 3]
    print(run, "curve", out)
    print(run, "jumps>=3", jumps)
