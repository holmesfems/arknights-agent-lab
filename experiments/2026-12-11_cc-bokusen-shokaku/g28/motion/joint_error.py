"""Compare strict HUD prefixes across trial modes. No simulation changes."""
import json
import sys
from pathlib import Path


def compare(paths):
    data = [json.loads(Path(path).read_text("utf8")) for path in paths]
    if not data or any(d.keys() != data[0].keys() for d in data):
        raise ValueError("different or missing groups")
    rows = []
    for group, charts in data[0].items():
        if any(d[group].keys() != charts.keys() for d in data):
            raise ValueError(group)
        for chart in charts:
            series = [d[group][chart]["samples"] for d in data]
            indexes = [{r[0]: r for r in s} for s in series]
            if any(len(ix) != len(s) for ix, s in zip(indexes, series)):
                raise ValueError((group, chart, "duplicate time"))
            common = set.intersection(*(set(ix) for ix in indexes))
            for t in common:
                if any(ix[t][1:3] != indexes[0][t][1:3] for ix in indexes):
                    raise ValueError((group, chart, t))
            for j, key in enumerate(("kills", "dp", "slots")):
                times = [t for t in common if indexes[0][t][1][j] is not None]
                values = [sum(abs(ix[t][i][j]-ix[t][1][j]) for t in times)
                          for ix, i in [(indexes[0], 2)]+[(ix, 3) for ix in indexes]]
                rows.append(dict(group=group, chart=chart, metric=key, n=len(times), errors=values))
    return rows


if __name__ == "__main__":
    rows = compare(sys.argv[1:])
    for group in [None, *sorted({r["group"] for r in rows})]:
        for metric in ("kills", "dp", "slots"):
            active = [r for r in rows if r["metric"] == metric and r["n"]
                      and (group is None or group == r["group"])]
            cols = list(zip(*(r["errors"] for r in active)))
            print(group or "all", metric, sum(r["n"] for r in active), list(map(sum, cols)),
                  [(sum(a < b for a,b in zip(cols[-1], base)),
                    sum(a > b for a,b in zip(cols[-1], base))) for base in cols[:-1]])
