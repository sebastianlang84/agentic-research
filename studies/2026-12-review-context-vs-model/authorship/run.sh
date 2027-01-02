#!/bin/sh
# Stage-4 authorship check (post hoc, 2026-12-10; repaired 2027-01-02: Python moved out of the shell
# quotes, model names kept per case, time window explicit). It reads the private stage-4 cases, their
# commit dates (read-only git), the local Claude session logs and the local Codex logs. Intermediates
# go to a temporary folder because they hold commit subjects of private services.
# usage: run.sh [minutes ...]   The window opens 14 days before the author timestamp and closes this many
# minutes after it; default: 0 and 10 (the saved run of 2026-12-10 used 10).
# FAELLE = folder with the cases (default: ../../faelle4), REPOS = folder with the repositories.
set -eu
D=$(cd "$(dirname "$0")" && pwd)
FAELLE=${FAELLE:-$D/../../faelle4}; FAELLE=$(cd "$FAELLE" && pwd); export FAELLE
REPOS=${REPOS:-$HOME/dev}; [ $# -gt 0 ] || set -- 0 10
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
cp "$D"/*.py "$W"; cd "$W"
for d in "$FAELLE"/v-*; do
  r=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["repo"])' "$d/quelle.json")
  h=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["commit"])' "$d/quelle.json")
  echo "$(basename "$d") $r $(git -C "$REPOS/$r" show -s --format='%aI %cI' "$h")"
done > dates.txt
python3 scan_claude.py > /dev/null
python3 codex_sess.py > /dev/null
python3 attribute.py 336 "$@"
for after in "$@"; do
  echo "window: 336 h before to $after min after the author timestamp"
  python3 classify.py < "counts-$after.jsonl"
done
