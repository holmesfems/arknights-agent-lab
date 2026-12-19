#!/bin/bash
# Usage: bash v2loop.sh <prefix> <max> <plan.json> <to-step-id> [start|retry]
# Replays the plan with film.py. A run that stops with "unlucky" (a random bad branch flagged in the
# plan) is retried at once with the in-battle retry; any other stop, or reaching <to-step-id>, ends the loop.
pre=$1; max=$2; plan=$3; to=$4; mode=${5:-retry}
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
for i in $(seq -w 1 "$max"); do
  name="$pre$i"
  py -B -X utf8 film.py "$name" "$plan" --$mode --to "$to" 2>&1 | grep -vE "nemu_connect|same day|after convert|rotation:|product:" > "../../tmp/cc/film/$name.log"
  last=$(tail -1 "../../tmp/cc/film/$name/index.jsonl")
  echo "$name: $(echo "$last" | py -X utf8 -c "import sys,json;d=json.loads(sys.stdin.read());print(d.get('id'),d.get('game_t'),d.get('enemies'),d.get('cost'),d.get('error'))")"
  case "$last" in
    *'"error": "unlucky'*) mode=retry ;;
    *'"error"'*) echo "STOP (not unlucky)"; exit 1 ;;
    *) echo "REACHED $to"; exit 0 ;;
  esac
done
echo "MAX reached"
