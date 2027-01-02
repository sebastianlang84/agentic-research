#!/bin/sh
# Voller Test (2026-12-08): v-06..v-25 prüfen (Opus, Fable), anonym exportieren, zwei Richter, auswerten.
cd "$(dirname "$0")"
F=$(seq -f 'v-%02g' 6 25)
for f in $F; do for m in opus fable; do echo "$f $m"; done; done | xargs -P4 -L1 sh -c \
  'STUFE=4 LAUF_DATUM=2026-12-08 python3 lauf.py $0 $1 frisch gezielt 1 >/dev/null 2>&1; echo "lauf $0 $1 $?"'
python3 vortest-v.py export
for f in $F; do for r in opus fable; do echo "$f $r"; done; done | xargs -P4 -L1 sh -c 'f=$0; r=$1; case $r in opus) m=claude-opus-5-5;; fable) m=claude-fable-5-2;; esac; [ -s richter/$f/urteil-$r.json ] && exit 0; claude -p --output-format json --model $m --effort medium --allowedTools "Read,Write,Glob,Grep,Bash(git:*),Bash(rg:*)" -- "Lies ./richter-brief-v.md und führe ihn aus. Richter: $r. Fall: $f." > richter/$f/lauf-$r.json 2>&1; echo "richter $f $r $(ls richter/$f/urteil-$r.json 2>/dev/null)"'
python3 vortest-v.py auswerten > voll-v-2026-12-08.txt
echo FERTIG
