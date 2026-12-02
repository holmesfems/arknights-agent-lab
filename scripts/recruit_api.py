"""Query astesiabot.com/recruitment/ for Arknights Public Recruitment tag combinations.

Usage:
  python scripts/recruit_api.py 狙击干员 术师干员 新手 费用回复 群攻
"""

from __future__ import annotations

import argparse
import json
import urllib.request

API_URL = "https://astesiabot.com/recruitment/"


def query_tags(
    tags: list[str],
    pickup_operators: list[str] | None = None,
    shortcut_version: int = 2,
    timeout: float = 15.0,
) -> dict:
    payload = {
        "pickupOperators": pickup_operators or [],
        "shortcutVersion": shortcut_version,
        "text": "\n".join(tags),
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "arknights-agent-lab",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tags", nargs="*", help="Recruitment tags (JP/CN/EN supported by astesiabot)")
    parser.add_argument("--batch-file", help="JSON file mapping slot names to tag lists")
    parser.add_argument("--shortcut-version", type=int, default=2)
    args = parser.parse_args()
    if args.batch_file:
        from pathlib import Path
        data = json.loads(Path(args.batch_file).read_text(encoding="utf-8"))
        out = {
            slot: query_tags(tag_list, shortcut_version=args.shortcut_version)
            for slot, tag_list in data.items()
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return
    if not args.tags:
        parser.error("provide tags or --batch-file")
    res = query_tags(args.tags, shortcut_version=args.shortcut_version)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
