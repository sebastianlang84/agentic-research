#!/bin/sh
# Stufe 3, Block 1: brauchbare Fälle in faelle3/ × 3 Arme × 3 Läufe (plan-stufe3.md, Schritt 3).
# Aufruf: block-s3.sh <fall> ...   (ohne Argumente: alle Fälle ohne "verworfen")
export STUFE=3
cd "$(dirname "$0")"
F="$*"
[ -n "$F" ] || F=$(python3 -c "
import json,pathlib
for d in sorted(pathlib.Path('faelle3').glob('s3-*')):
    g=json.loads((d/'grundwahrheit.json').read_text())
    if not g.get('verworfen') and (d/'autor.json').exists(): print(d.name)")
echo "Fälle: $F"
python3 ~/.agents/scripts/show-quota.py
# frische Läufe parallel
for f in $F; do for m in opus fable; do for r in 1 2 3; do echo "$f $m frisch gezielt $r"; done; done; done \
  | xargs -P4 -L1 sh -c 'python3 lauf.py $0 $1 $2 $3 $4'
# Selbstprüfung je Fall direkt hintereinander (teilt das Cache)
for f in $F; do for r in 1 2 3; do python3 lauf.py $f opus selbst selbst $r; done; done
python3 ~/.agents/scripts/show-quota.py
