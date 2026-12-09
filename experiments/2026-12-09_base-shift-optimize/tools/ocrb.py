import json, subprocess, sys, os
PS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr_boxes.ps1")
def ocr_boxes(paths, lang="zh-Hans-CN"):
    ps = [os.path.abspath(p).replace("/", "\\") for p in paths]
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS, "-Lang", lang],
                       input="\n".join(ps), capture_output=True, text=True, encoding="utf-8", timeout=120)
    out = json.loads(r.stdout) if r.stdout.strip() else []
    if isinstance(out, dict): out = [out]
    return out
if __name__ == "__main__":
    for im in ocr_boxes(sys.argv[1:]):
        lines = im.get("lines") or []
        if isinstance(lines, dict): lines = [lines]
        print(os.path.basename(im["path"]), [[(w["t"], int(w["x"])) for w in (l["words"] if isinstance(l["words"], list) else [l["words"]])] for l in lines])
