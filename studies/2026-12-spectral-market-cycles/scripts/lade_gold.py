"""Gold futures GC=F (Yahoo, unadjusted front-month series) daily from 2000 -> daten/gold_tag.csv.
Call: lade_gold.py daten/roh; downloads to roh/gold_yahoo_tag.json if it is not there."""
import json, sys, pathlib, datetime as dt, urllib.request
roh = pathlib.Path(sys.argv[1]); f = roh / "gold_yahoo_tag.json"
if not f.exists():
    url = "https://query1.finance.yahoo.com/v8/finance/chart/GC=F?period1=946684800&period2=1796256000&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    f.write_bytes(urllib.request.urlopen(req, timeout=60).read())
d = json.loads(f.read_text())["chart"]["result"][0]
from zoneinfo import ZoneInfo
ny = ZoneInfo(d["meta"].get("exchangeTimezoneName", "America/New_York"))  # daylight saving time
rows = [(dt.datetime.fromtimestamp(t, ny).date().isoformat(), x)
        for t, x in zip(d["timestamp"], d["indicators"]["quote"][0]["close"]) if x]
(roh.parent / "gold_tag.csv").write_text("datum,schluss\n" + "\n".join(f"{a},{x}" for a, x in rows) + "\n")
print(len(rows), rows[0], rows[-1])
