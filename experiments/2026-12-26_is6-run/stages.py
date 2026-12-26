"""JP IS6. Download only raw level definitions referenced by the pinned topic table."""
from functools import cache
from pathlib import Path
from urllib.request import urlopen
import sys
import json

HERE = Path(__file__).resolve().parent
FIRST = HERE.with_name('2026-12-26_is6-sui')
sys.path.insert(0, str(FIRST))
from extract import BASE, REV, load, write, values, tile

ROOT = HERE.parents[1]
RUN = 'sui-20261226-r01'
RAW = ROOT / 'tmp' / RUN / 'raw'


@cache
def table(stem):
    return load(RAW / (stem + '.json'))


@cache
def topic():
    return table("roguelike_topic_table")["details"]["rogue_5"]


def stage(sid):
    return topic()['stages'][sid]


def level(sid, alt=0, fetch=False):
    info = stage(sid)
    stem = ([info['levelId']] + list(info['levelReplaceIds'] or []))[alt].lower()
    assert stem.startswith("obt/roguelike/ro5/") and ".." not in stem
    dest = RAW / (Path(stem).name + '.json')
    if fetch and not dest.exists():
        with urlopen(BASE + 'levels/' + stem + '.json', timeout=50) as f:
            blob = f.read()
        assert 'waves' in json.loads(blob)
        with dest.open("xb") as f:
            f.write(blob)
    return load(dest)


def runes(sid, z):
    return [r for r in z.get('runes') or []
            if r['difficultyMask'] in ('ALL', stage(sid)['difficulty'])]


def constants():
    """Fetch the matching economy constants, only on explicit request."""
    dest = RAW / 'gamedata_const.json'
    if not dest.exists():
        with urlopen(BASE+'excel/gamedata_const.json', timeout=50) as f:
            blob = f.read()
        assert isinstance(json.loads(blob),dict)
        with dest.open('xb') as f:
            f.write(blob)
    print([k for k in load(dest) if any(a in k.lower() for a in ('deploy','cost','withdraw','retreat','respawn'))])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding='utf-8')
    for sid in sys.argv[1:]:
        if sid=='--constants':
            constants()
            continue
        for alt in range(1 + len(stage(sid)['levelReplaceIds'] or [])):
            z = level(sid, alt, True)
            print(sid, alt, stage(sid)['name'], stage(sid)['difficulty'], len(z['waves']))
