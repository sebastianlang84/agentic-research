#!/bin/sh
# Stufe 3: blinde Bewertung je Fall mit zwei Bewertern (Opus Hauptbewerter, Sonnet Übereinstimmung).
# Aufruf: bewerte-s3.sh <datum-s3>   (vorher: blind.py export <datum-s3>)
# Überspringt Fälle, in denen jeder Bericht schon score-<bewerter>.json hat.
cd "$(dirname "$0")"
D="$1"; [ -n "$D" ] || { echo "Datum fehlt"; exit 1; }
python3 ~/.agents/scripts/show-quota.py
for f in bewertung/"$D"/s3-*; do for b in opus sonnet; do echo "$(basename "$f") $b"; done; done \
  | xargs -P4 -L1 sh -c '
f=$0; b=$1; dir=bewertung/'"$D"'/$f
n=$(ls "$dir"/*/out.md | wc -l); s=$(ls "$dir"/*/score-$b.json 2>/dev/null | wc -l)
[ "$n" = "$s" ] && { echo "schon da: $f $b"; exit 0; }
case $b in opus) m=claude-opus-5-5;; sonnet) m=claude-sonnet-5-5;; esac
claude -p --output-format json --model $m --effort medium --allowedTools "Read,Write,Glob,Grep,Bash(git show:*),Bash(git -C:*)" \
  -- "Lies ./bewertung-brief-s3.md und führe ihn aus. Bewerter: $b. Datum: '"$D"'. Fall: $f. Bewerte alle Berichte unter ./$dir/*/out.md, die noch keine score-$b.json haben." \
  >> "$dir/bewertung-$b.json" 2>&1
echo "fertig: $f $b $(ls "$dir"/*/score-$b.json 2>/dev/null | wc -l)/$n"'
python3 ~/.agents/scripts/show-quota.py
