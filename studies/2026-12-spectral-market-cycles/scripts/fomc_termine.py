"""Scheduled FOMC decision days (last day of the meeting) from the Fed pages in daten/roh/.
Call: fomc_termine.py daten/roh. Needs fomc/<year>.html (1994-2020) and fomc_aktuell.html.
Left out: unscheduled, cancelled, conference call, notation vote.
Two entries within 3 days: the later one stays (2003-09-15/16)."""
import re, glob, datetime as dt, pathlib, sys
roh = pathlib.Path(sys.argv[1])
M = {m: i for i, m in enumerate(["January","February","March","April","May","June","July",
     "August","September","October","November","December"], 1)}
K = {k[:3]: v for k, v in M.items()}
def mon(s): return M.get(s) or K.get(s[:3])
def eintrag(y, monate, tage, txt):
    if re.search(r'unscheduled|cancel|conference|notation', txt, re.I): return None
    t = re.findall(r'\d+', tage)
    if not t: return None
    ms = monate.split('/')
    m = mon(ms[-1]) if len(ms) > 1 and int(t[-1]) < int(t[0]) else mon(ms[0])
    return dt.date(y, m, int(t[-1]))
out = []
for f in sorted(glob.glob(str(roh / 'fomc/*.html'))):
    y = int(f[-9:-5])
    for h in re.findall(r'<h5[^>]*>([^<]+)</h5>', open(f).read()):
        h = re.sub(r'([A-Za-z]+)\s+(\d+)\s*-\s*([A-Za-z]+)\s+(\d+)', r'\1/\3 \2-\4', h)  # "July 31-August 1"
        a = re.match(r'\s*([A-Za-z/]+)\s+([\d\-]+)(.*)', h)
        if a and 'Meeting' in h and mon(a.group(1).split('/')[0]):
            d = eintrag(y, a.group(1), a.group(2), a.group(3)); d and out.append(d)
s = open(roh / 'fomc_aktuell.html').read()
for y, block in re.findall(r'(\d{4}) FOMC Meetings(.*?)(?=\d{4} FOMC Meetings|$)', s, re.S):
    for m, tage in re.findall(r'fomc-meeting__month[^>]*><strong>([A-Za-z/]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<', block, re.S):
        d = eintrag(int(y), m, tage, tage); d and out.append(d)
out = sorted(set(out))
out = [d for i, d in enumerate(out) if not (i + 1 < len(out) and (out[i+1] - d).days <= 3)]
(roh.parent / 'fomc_termine.csv').write_text('datum\n' + '\n'.join(map(str, out)) + '\n')
import collections; print(dict(collections.Counter(d.year for d in out)))
