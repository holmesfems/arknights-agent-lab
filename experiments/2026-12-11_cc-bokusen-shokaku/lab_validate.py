"""Predict the next stone price from the preceding measurement, never from its result."""

import json
from lab_ice import HERE, read
from seven_sim import spend


def check(rows):
    mismatches = []
    count = 0
    for prev, r in zip(rows, rows[1:]):
        if r["op"] != "device" or not r["id"].startswith(
            ("stone", "wave2", "foot", "horse", "central", "mid154")
        ):
            continue
        if prev["game_t"] != r["game_t"] or prev.get("cost") is None:
            continue
        before = prev["cost"]
        try:
            expected = spend(before, 2)
        except ValueError:
            expected = "halt"
        actual = "halt" if r.get("error") else r.get("cost")
        count += 1
        if expected != actual:
            mismatches.append(
                dict(
                    step=r["id"],
                    t=r["game_t"],
                    before=before,
                    expected=expected,
                    actual=actual,
                )
            )
    return dict(total=count, matches=count - len(mismatches), mismatches=mismatches)


if __name__ == "__main__":
    files = [
        "lab_double126",
        "lab_auto130",
        "lab_pb145",
        "ice_trace",
        "lab_left_trace",
        "lab_mid_trace",
    ]
    print(
        json.dumps(
            {label: check(read(HERE / (label + ".json"))) for label in files},
            ensure_ascii=False,
            indent=2,
        )
    )
