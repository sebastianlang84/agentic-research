"""Reads the three raw sources and writes cleaned series as CSV (daten/). Call: lade_reihen.py daten/roh
Shiller: S&P Composite monthly with dividends -> total return per month.
Ken French: market excess return + interest daily -> total return per day.
World Bank: gold price monthly (from 1972, free market)."""
import sys, zipfile, io, pathlib
import pandas as pd, numpy as np
roh = pathlib.Path(sys.argv[1]); aus = roh.parent

# Shiller
s = pd.read_excel(roh / "shiller_ie_data.xls", sheet_name="Data", skiprows=7)
s = s.rename(columns={s.columns[0]: "Date", s.columns[1]: "P", s.columns[2]: "D"})
s = s[pd.to_numeric(s["Date"], errors="coerce").notna()].copy()
s["Date"] = s["Date"].astype(float)
yr = s["Date"].astype(int); mo = ((s["Date"] - yr) * 100).round().astype(int)
s["monat"] = pd.PeriodIndex.from_fields(year=yr, month=mo, freq="M")
s["P"] = pd.to_numeric(s["P"], errors="coerce"); s["D"] = pd.to_numeric(s["D"], errors="coerce")
s = s.dropna(subset=["P"]).set_index("monat")
r = (s["P"] + s["D"].ffill() / 12).div(s["P"].shift(1)) - 1   # total return, dividend pro rata
pd.DataFrame({"rendite": r.dropna()}).to_csv(aus / "shiller_monat.csv")

# Ken French daily
z = zipfile.ZipFile(roh / "ff_daily.zip"); name = z.namelist()[0]
txt = z.read(name).decode("latin-1").splitlines()
rows = [l.split(",") for l in txt if l[:8].strip().isdigit() and len(l.split(",")) >= 5]
f = pd.DataFrame(rows).iloc[:, :5]; f.columns = ["d", "mktrf", "smb", "hml", "rf"]
f["datum"] = pd.to_datetime(f["d"].str.strip(), format="%Y%m%d")
f["rendite"] = (f["mktrf"].astype(float) + f["rf"].astype(float)) / 100
f["rf"] = f["rf"].astype(float) / 100
f[["datum", "rendite", "rf"]].to_csv(aus / "markt_tag.csv", index=False)

# World Bank gold
w = pd.read_excel(roh / "wb_cmo_monthly.xlsx", sheet_name="Monthly Prices", header=None)
hdr = w.index[w.iloc[:, 0].astype(str).str.match(r"^\d{4}M\d{2}$")][0]
namen = w.iloc[4]; gi = [i for i, v in enumerate(namen) if str(v).strip().lower() == "gold"][0]
g = w.iloc[hdr:, [0, gi]].copy(); g.columns = ["m", "gold"]
g = g[g["m"].astype(str).str.match(r"^\d{4}M\d{2}$")]
g["monat"] = pd.PeriodIndex(g["m"].str.replace("M", "-"), freq="M")
g["gold"] = pd.to_numeric(g["gold"], errors="coerce")
g = g.set_index("monat")["gold"].dropna()
g = g[g.index >= pd.Period("1972-01", "M")]
pd.DataFrame({"rendite": g.pct_change().dropna()}).to_csv(aus / "gold_monat.csv")

for n in ["shiller_monat", "markt_tag", "gold_monat"]:
    d = pd.read_csv(aus / f"{n}.csv")
    print(n, len(d), d.iloc[0, 0], "bis", d.iloc[-1, 0])
