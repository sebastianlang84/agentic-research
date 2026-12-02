#!/bin/sh
# Stufe 2, erster Block: 4 Fälle × 4 Zellen × 3 Wiederholungen (plan.md, Abschnitt Stufe 2).
export STUFE=2
cd "$(dirname "$0")"
F="md-02 md-03 md-05 md-06"
# frische Läufe parallel
for f in $F; do for m in opus fable gpt; do for r in 1 2 3; do echo "$f $m frisch gezielt $r"; done; done; done \
  | xargs -P4 -L1 sh -c 'python3 lauf.py $0 $1 $2 $3 $4'
# Selbstprüfung je Fall nacheinander (teilt das Cache)
for f in $F; do for r in 1 2 3; do python3 lauf.py $f opus selbst selbst $r; done; done
python3 ~/.agents/scripts/show-quota.py
