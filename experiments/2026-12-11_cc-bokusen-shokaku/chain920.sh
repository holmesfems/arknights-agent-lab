#!/bin/bash
# Usage: bash chain920.sh <run number> <segment...>
# Runs roster check, the opening with --start, then each later segment (work/<name>.json)
# as V8JP<n>b, c, ... and stops at the first segment whose player exits non-zero.
set -e -o pipefail
n=$1; shift
W="C:/Users/holmesfems/Documents/Codex/2026-12-18/920/work"
HERE="$(cd "$(dirname "$0")" && pwd)"
filter() { grep -vE "nemu_connect|same day|after convert|rotation:|product:" || true; }
(cd "$W" && PYTHONPATH="$HERE/../../scripts" py -B -X utf8 roster.py "$n" 2>&1 | filter)
cd "$HERE"
py -B -X utf8 film.py "V8JP$n" "$W/e161_80.json" --start 2>&1 | filter | tail -4
case "$(tail -1 ../../tmp/cc/film/V8JP$n/index.jsonl)" in *'"error"'*) echo "STOP in opening"; exit 1;; esac
suffix=bcdefghij
i=1
for seg in "$@"; do
  s=$(echo $suffix | cut -c$i)
  echo "== V8JP$n$s $seg"
  py -B -X utf8 film.py "V8JP$n$s" "$W/$seg.json" 2>&1 | filter
  last=$(tail -1 "../../tmp/cc/film/V8JP$n$s/index.jsonl")
  case "$last" in *'"error"'*) echo "STOP at $seg"; exit 1;; esac
  i=$((i+1))
done
echo "chain done"
