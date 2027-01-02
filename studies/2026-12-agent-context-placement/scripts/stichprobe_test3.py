#!/usr/bin/env python3
"""Third sample (test3): draw with SEED=3 via stichprobe.py, drop units already in dev/holdout,
keep 15 per stratum, shuffle with seed 3, append to daten/stichprobe.json as "test3".

Usage: SEED=3 python3 stichprobe.py > daten/stichprobe-seed3.json && python3 stichprobe_test3.py
"""
import json, random
old = json.load(open('daten/stichprobe.json'))
used = {u['text'] for p in ('dev', 'holdout') for u in old[p]}
new = json.load(open('daten/stichprobe-seed3.json'))
pool = [u for p in ('dev', 'holdout') for u in new[p] if u['text'] not in used]
out = []
for s in ('global', 'repo', 'skill'):
    out += [u for u in pool if u['stratum'] == s][:15]
random.Random(3).shuffle(out)
for i, u in enumerate(out, 1):
    u['id'] = f't{i:02d}'
old['test3'] = out
json.dump(old, open('daten/stichprobe.json', 'w'), indent=1, ensure_ascii=False)
json.dump([{k: u[k] for k in ('id', 'file', 'text')} for u in out], open('daten/test3-eingabe.json', 'w'), indent=1, ensure_ascii=False)
