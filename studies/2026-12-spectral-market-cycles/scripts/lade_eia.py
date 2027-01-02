"""EIA spot prices (Excel) -> daten/eia_<name>.csv. Call: lade_eia.py daten/roh/eia/<xls> <name>.
RNGWHHDd.xls ERDGAS_KASSA (Henry Hub); EER_EPD2F_PF4_Y35NY_DPGd.xls HEIZOEL_KASSA (heating oil, NY Harbor No. 2)."""
import sys, pathlib, pandas as pd
f, name = pathlib.Path(sys.argv[1]), sys.argv[2]
d = pd.read_excel(f, sheet_name="Data 1", skiprows=2).iloc[:, :2].dropna()
d.columns = ["datum", "schluss"]; d = d[d["schluss"] > 0]
d["datum"] = pd.to_datetime(d["datum"]).dt.date
out = f.parent.parent.parent / f"eia_{name}.csv"; d.to_csv(out, index=False)
print(name, len(d), d.iloc[0].tolist(), d.iloc[-1].tolist())
