"""Daily series from Yahoo (close, high, low) -> daten/yahoo_<SYM>.csv.
Call: lade_yahoo.py daten/roh SYM [SYM ...]; raw answer to roh/yahoo_<SYM>.json if it is not there.
Date in the time zone of the exchange (daylight saving time respected)."""
import json, sys, pathlib, datetime as dt, urllib.request, urllib.parse
from zoneinfo import ZoneInfo
roh = pathlib.Path(sys.argv[1])
for sym in sys.argv[2:]:
    name = sym.replace("=", "").replace("^", "").replace("-", "")
    f = roh / f"yahoo_{name}.json"
    if not f.exists():
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}"
               "?period1=0&period2=1796256000&interval=1d")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        f.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    d = json.loads(f.read_text())["chart"]["result"][0]
    tz = ZoneInfo(d["meta"].get("exchangeTimezoneName", "America/New_York"))
    q = d["indicators"]["quote"][0]
    rows = [(dt.datetime.fromtimestamp(t, tz).date().isoformat(), c, h, l)
            for t, c, h, l in zip(d["timestamp"], q["close"], q["high"], q["low"]) if c]
    (roh.parent / f"yahoo_{name}.csv").write_text(
        "datum,schluss,hoch,tief\n" + "\n".join(f"{a},{c},{h},{l}" for a, c, h, l in rows) + "\n")
    print(sym, len(rows), rows[0][0], rows[-1][0])
