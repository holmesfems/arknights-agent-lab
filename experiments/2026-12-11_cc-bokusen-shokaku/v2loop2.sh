#!/bin/bash
# Usage: bash v2loop2.sh <prefix> <max> <plan.json> <to-step-id> [start|retry|loaded]
# Like v2loop.sh, but a run that stops "unlucky" presses retry itself before exiting (--pre-retry), so the
# next battle loads while the recorder and the next process start; the next run then waits (--loaded).
pre=$1; max=$2; plan=$3; to=$4; mode=${5:-retry}
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
for i in $(seq -w 1 "$max"); do
  name="$pre$i"
  py -B -X utf8 film.py "$name" "$plan" --lead 0.5 --$mode --pre-retry --to "$to" 2>&1 | grep -vE "nemu_connect|same day|after convert|rotation:|product:" > "../../tmp/cc/film/$name.log"
  last=$(tail -1 "../../tmp/cc/film/$name/index.jsonl")
  echo "$name: $(echo "$last" | py -X utf8 -c "import sys,json;d=json.loads(sys.stdin.read());print(d.get('id'),d.get('game_t'),d.get('enemies'),d.get('cost'),d.get('error'))")"
  case "$last" in
    *'"error": "unlucky'*) mode=loaded ;;
    *'"error"'*) echo "STOP (not unlucky)"; exit 1 ;;
    *) echo "REACHED $to"; exit 0 ;;
  esac
done
echo "MAX reached"
