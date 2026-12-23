"""Check the recorded IS5 results offline. Optionally pair local battle pictures."""
import argparse
import csv
import json
import sys
from statistics import median
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PREV = ROOT.with_name("2026-12-22_is5-sarkaz-d10")
SIZES = {
    "s": (578, 325), "b": (464, 261), "z": (365, 205), "m": (694, 390),
    "r": (504, 409), "o": (291, 415), "d": (380, 147), "f": (800, 450),
    "n": (0, 0),
}
PAIRS = [
    (341, 462, "緊急授業　手動撤退", "同じ高台に棺、手札の右端に再配置33秒。両方を1つ進めて、速射手を出した後の盤面とタイマーを見る。"),
    (615, 616, "緊急授業　シルバーアッシュのコスト交換", "左でブリキは左から2枚目。シュウの配置後、同じ位置からウィシャデルを出してしまった。右を1つ進めて隊員名を確認。"),
    (462, 618, "緊急授業　棺の位置", "左は防衛点寄り、右は中央。左を1つ、右を2つ進め、速射手とブリキの置き方を比べる。"),
    (471, 629, "緊急授業　撃破61", "1つ進めると、左はシナリオ、右は撃破64で空き枠増加により一時停止。"),
    (541, 545, "武勲を語らず　3人での防衛", "撃破3と撃破18の空き枠増加。フェンとブリキの再配置待ちと左下の装置を見る。"),
    (549, 550, "武勲を語らず　撃破30", "約4秒の進行指定を挟んだ2枚。耐久表示、左下の装置、ウィシャデルのスキル点灯が変わる。"),
    (343, 464, "緊急授業　強制移動の着地点", "エクシアは右上、寒芒クルースは左上。次の観測で空き枠が増えた。"),
    (345, 467, "緊急授業　再配置", "右の高台にウィシャデルを再配置した後。下段のフレモントの位置とスキル点灯を見る。"),
    (348, 470, "緊急授業　撃破51", "同じ撃破数に達した時の防衛線。2回進めると後半のS3を2回使った後まで比較できる。"),
    (278, 408, "存亡の戦い　撃破14", "医療なしでマツキリを追加した周と、医療とフェンの周。2体の位置を見て、S3を使った後の撃破18へ進める。"),
    (29, 52, "1層　空き枠の増加", "左はブリキ、右はフェンの撤退。ステージが異なる。空き枠が増えた時点と耐久が減る時点は一致しない。"),
]


def check_previews(run):
    start, stop = run["range"]
    meta = run["preview"]
    count = stop - start + 1
    if sum(meta["types"].values()) != meta["count"] or count <= 0:
        raise ValueError(f'{run["id"]} preview count')
    total = 0
    for key, n in meta["types"].items():
        width, height = SIZES[key]
        total += width * height * n
    for i, width, height in meta["extra"]:
        if not start <= i <= stop:
            raise ValueError(f"extra view outside run: {i}")
        total += width * height
    if total != meta["pixels"] or round(100 * (1 - total / (count * 360000)), 1) != meta["cut"]:
        raise ValueError(f'{run["id"]} preview area')
    return count, total


def check_wishes(runs):
    with (ROOT / "wishes.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    expected = [(r["id"], i, n) for r in runs for n, i in enumerate(r["wishes"], 1)]
    actual = [(r["run"], int(r["id"]), int(r["visit"])) for r in rows]
    if actual != expected:
        raise ValueError("wishes.csv disagrees with runs.json")
    kings = {"王様の新しき槍", "諸王の冠", "王様の甲冑", "王様の延伸"}
    eligible = [r for r in rows if r["hp"] == "1" and r["has_roaring_hand"] == "1"
                and int(r["kings_owned"]) < len(kings)]
    hits = sum(r["first"] in kings for r in eligible)
    print(f"{len(rows)} wishes, king relic first in {hits}/{len(eligible)} eligible observations")


def load_data():
    runs = json.loads((ROOT / "runs.json").read_text(encoding="utf-8-sig"))
    with (ROOT / "battle.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    observed = [(row["run"], row["stage"], int(row["id"])) for row in rows]
    expected = []
    if len({run["id"] for run in runs}) != len(runs):
        raise ValueError("duplicate run ids")
    prior_history = 71
    balance = 1
    prior_stop = 0
    for run in runs:
        rid = run["id"]
        start, stop = run["range"]
        if start <= prior_stop or not all(start <= i <= stop for i in run["source"]):
            raise ValueError(f"{rid} run or result range")
        if run["history"] != prior_history or run["difficulty"] != 10:
            raise ValueError(f"{rid} history or difficulty")
        balance += run["points"] - run["spent"]
        if run["balance"] != balance or run["history_after"] != prior_history + int(bool(run.get("unlock"))):
            raise ValueError(f"{rid} history balance")
        prior_history = run["history_after"]
        prior_stop = stop
        if run["result"] not in {"clear", "loss"} or sum(run["combat"]) + int(run["result"] == "loss") != len(run["battles"]):
            raise ValueError(f"{rid} battle count")
        check_previews(run)
        for i in run["wishes"]:
            if not start <= i <= stop:
                raise ValueError(f"{rid} wish outside run")
        for opening, (stage, first, last) in zip(run["openings"], run["battles"], strict=True):
            if opening:
                chart = json.loads((ROOT / f"{opening}.chart.json").read_text(encoding="utf-8-sig"))
                if chart["format"] != "chart/1" or chart["stage"] != stage.removesuffix("（緊急）"):
                    raise ValueError(f"{rid} opening chart")
            if not start <= first <= last <= stop:
                raise ValueError(f"{rid} {stage} interval")
            expected.extend((rid, stage, i) for i in range(first, last + 1))
    if observed != expected or len({i for _, _, i in observed}) != len(rows):
        raise ValueError("battle.csv disagrees with runs.json")
    lesson = json.loads((ROOT / "lesson-recovery.json").read_text(encoding="utf-8-sig"))
    for case in lesson["cases"]:
        for step in case["decisions"]:
            if (case["run"], lesson["stage"], step["id"]) not in observed:
                raise ValueError(f'unknown decision: {step["id"]}')
    ids = {i for _, _, i in observed}
    for a, b, *_ in PAIRS:
        if a not in ids or b not in ids:
            raise ValueError(f"unknown pair: {a}, {b}")
    return runs, rows


def build_page(rows):
    # Reuse the preceding session's standalone HTML without copying pictures.
    sys.path.insert(0, str(PREV))
    from compare import PAGE

    folder = ROOT.parents[1] / "tmp" / "is5-20261223" / "work" / "shots"
    missing = [row["id"] for row in rows if not (folder / f'{int(row["id"]):04d}.jpg').is_file()]
    if missing:
        raise FileNotFoundError(f"missing {len(missing)} local images, first id {missing[0]}")
    data = json.dumps({"rows": rows, "pairs": PAIRS}, ensure_ascii=False)
    target = folder / "index.html"
    target.write_text(PAGE.replace("__DATA__", data.replace("<", r"\u003c")), encoding="utf-8")
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="store_true", help="build a comparison page beside local images")
    args = parser.parse_args()
    runs, rows = load_data()
    wins = sum(run["result"] == "clear" for run in runs)
    sheets = sum(run["sheets"] for run in runs)
    print(f"{wins}/{len(runs)} cleared, {sheets} sheets, {len(rows)} battle observations")
    print("Median clear seconds", median(r["seconds"] for r in runs if r["result"] == "clear"))
    print("Free-slot stops", sum(r["check"].startswith("slots ") for r in rows))
    check_wishes(runs)
    counts, pixels = zip(*(check_previews(run) for run in runs))
    print(f"Approximate preview area reduction {100 * (1 - sum(pixels) / (sum(counts) * 360000)):.1f}%")
    for run in runs:
        n = sum(row["run"] == run["id"] for row in rows)
        print(run["id"], run["result"], run["score"], n, run["preview"]["cut"])
    if args.compare:
        print(build_page(rows))


if __name__ == "__main__":
    main()
