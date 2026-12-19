"""Lock prediction, measurement and selection code before extracting held-out logs."""
from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT = Path(__file__).resolve().parent
LOCK = ROOT/"g25_results/frozen.json"


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def verify():
    for directory, manifest in [(ROOT/"g25_old", ROOT/"g25_old/SHA256.json"), (ROOT,LOCK)]:
        for name, value in json.loads(manifest.read_text(encoding="utf-8-sig")).items():
            if digest(directory/name) != value:
                raise RuntimeError("hash mismatch "+str(directory/name))


if __name__=="__main__":
    if sys.argv[1:]==["seal"]:
        if (ROOT/"g25_data/holdout").exists():
            raise RuntimeError("holdout already opened")
        files=set()
        for pattern in ("*.py","*.json","battle_plans/*.json","battle_results/reduced.json",
                        "g25_data/split.json","g25_data/inventory.json","g25_old/SHA256.json",
                        "g25_data/validation/*.json","review_goal2_out/test_goal2_acceptance.py",
                        "review_goal2_out/audit_batch_top_plans.json","gemini_review_out/dataset/*.*"):
            files.update(f for f in ROOT.glob(pattern) if f.is_file())
        with LOCK.open("x",encoding="utf8") as f:
            json.dump({p.relative_to(ROOT).as_posix():digest(p) for p in sorted(files)},f,indent=1)
    verify()
    print("Hashes OK")
