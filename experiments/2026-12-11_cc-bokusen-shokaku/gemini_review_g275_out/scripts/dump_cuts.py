"""Compare D02, E05, G01 cuts.csv around prints 20/60/100/140s to find what toggles (0,0) 餉事 spawning!"""
import csv

for tr in ["D02", "E05", "G01"]:
    print(f"=== {tr} ===")
    for row in csv.DictReader(open(f"tmp/cc/film/{tr}/cuts.csv", encoding="utf-8-sig")):
        t = float(row["戦闘秒"])
        op = row["操作"]
        print(f"  vt={float(row['録画秒目安']):6.2f}s t={t:6.2f}s op={op:20s} kills={row['撃破']:>2s} cost={row['コスト']:>3s} dl={row['残枠']}")
