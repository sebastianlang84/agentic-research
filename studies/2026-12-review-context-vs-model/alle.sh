#!/usr/bin/env bash
# Alle Opus-/Fable-Zellen für die drei Fälle, zwei Wiederholungen. Frische Läufe zuerst (sie liefern
# payload.md für die Autorenläufe). Bis zu PAR Läufe parallel; fertige Läufe werden übersprungen.
set -u
cd "$(dirname "$0")"
PAR=${PAR:-4}
FAELLE=${FAELLE:-"A-nightshift B-macrolens C-brain"}
jobs_frisch=(); jobs_autor=()
for f in $FAELLE; do for m in opus fable; do for q in allgemein gezielt; do for r in 1 2; do
  jobs_frisch+=("$f $m frisch $q $r"); jobs_autor+=("$f $m autor $q $r")
done; done; done; done
printf '%s\n' "${jobs_frisch[@]}" | xargs -P "$PAR" -L 1 python3 lauf.py
# Autorenläufe je Fall und Modell nacheinander, damit Wiederholungen den Cache des ersten Laufs lesen.
for f in $FAELLE; do for m in opus fable; do
  printf '%s\n' "${jobs_autor[@]}" | grep "^$f $m " | xargs -L 1 python3 lauf.py &
done; done
wait
python3 ~/.agents/scripts/show-quota.py 2>&1 | grep -A2 Claude-Abo
