#!/bin/bash
# Usage: bash v2loop2.sh <prefix> <max> <plan.json> <to-step-id> [start|retry|loaded]
# Like v2loop.sh, but a run that stops "unlucky" presses retry itself before exiting (--pre-retry), so the
# next battle loads while the recorder and the next process start; the next run then waits (--loaded).
pre=$1; max=$2; plan=$3; to=$4; mode=${5:-retry}
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
for i in $(seq -w 1 "$max"); do
  name="$pre$i"
  py -B -X utf8 film.py "$name" "$plan" --lead 0.5 --record-finish --$mode --pre-retry --to "$to" 2>&1 |
    grep --line-buffered -vE "nemu_connect|same day|after convert|rotation:|product:" |
    tee "../../tmp/cc/film/$name.log" | grep --line-buffered '^FINISH '
  last=$(tail -1 "../../tmp/cc/film/$name/index.jsonl")
  echo "$name: $(echo "$last" | py -X utf8 -c "import sys,json;d=json.loads(sys.stdin.read());print(d.get('id'),d.get('game_t'),d.get('enemies'),d.get('cost'),d.get('error'))")"
  # A run that got to the last steps (Bagpipe at 342.9 s and after) or to 56+ kills may have cleared
  # On a clear, advance through the result to the squad screen and stop there.
  deep=$(py -X utf8 -c "
import json,sys
from finish_watch import is_deep
print(int(any(is_deep(json.loads(l)) for l in open(sys.argv[1],encoding='utf8'))))
" "../../tmp/cc/film/$name/index.jsonl")
  if [ "$deep" = 1 ]; then
    # An interrupted recording or an unknown screen never grants permission to tap.
    if ! py -B -X utf8 -c "
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
ok=p.is_file() and json.loads(p.read_text(encoding='utf8')).get('reason')=='confirmed'
sys.exit(0 if ok else 1)
" "../../tmp/cc/film/$name/finish.json"; then
      echo "STOP (deep run: check handoff.png and finish.json, no game input)"; exit 2
    fi
    py -B -X utf8 reenter.py "../../tmp/cc/film/$name" > "../../tmp/cc/film/$name.reenter.log" 2>&1
    grep "^reenter:" "../../tmp/cc/film/$name.reenter.log"
    echo "STOP (deep run: possible clear, check end_screen.png)"; exit 2
  fi
  case "$last" in
    *'"error": "unlucky'*) mode=loaded ;;
    # A missed pause tap (own1213, own1644) leaves the timing unreliable but the battle is fine: retry it.
    *'pause delayed'*|*'pause not confirmed'*)
      # own42018: "pause not confirmed" at 199 s was a lost battle (back on the contract screen), and
      # --retry then hung. Re-enter when the battle is gone; retry only when it is still on screen.
      sleep 4
      scene=$(py -B -X utf8 -c "
import sys
from pathlib import Path
sys.path.insert(0,'.')
import play
r=play.Runner(Path('../../knowledge/profiles/mumu-cn.json'),Path('../../tmp/cc/film/$name'))
print('SCENE=' + str(r.state().get('scene'))); r.close()
" 2>/dev/null | grep '^SCENE=' | tail -1 | sed 's/^SCENE=//')
      echo "  scene after '$name': $scene"
      case "$scene" in
        battle_*) mode=retry ;;
        *)
          py -B -X utf8 reenter.py > "../../tmp/cc/film/$name.reenter.log" 2>&1
          rc=$?
          grep "^reenter:" "../../tmp/cc/film/$name.reenter.log"
          [ "$rc" = 0 ] || { echo "STOP (re-entry failed)"; exit 1; }
          mode=start ;;
      esac ;;
    # A lost battle (fish leak after the cage / Ethan RNG, user 2026-12-20) ends on the contract screen:
    # go back in with the support Mantra and start again.
    *'battle exited'*)
      py -B -X utf8 reenter.py > "../../tmp/cc/film/$name.reenter.log" 2>&1
      rc=$?
      grep "^reenter:" "../../tmp/cc/film/$name.reenter.log"
      [ "$rc" = 0 ] || { echo "STOP (re-entry failed)"; exit 1; }
      mode=start ;;
    *'"error"'*) echo "STOP (not unlucky)"; exit 1 ;;
    *) echo "REACHED $to"; exit 0 ;;
  esac
done
echo "MAX reached"
