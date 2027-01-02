"""Spread and number of cases for the sample-size estimate (no mean effects)."""
import pandas as pd, numpy as np
t = pd.read_csv("daten/markt_tag.csv", parse_dates=["datum"])
m = (1 + t.set_index("datum")["rendite"]).resample("ME").prod() - 1
j = (1 + m).resample("YE").prod() - 1
g = pd.read_csv("daten/gold_monat.csv")["rendite"]
print("Tage", len(t), "sd Tag %.3f%%" % (t.rendite.std()*100))
print("Monate", len(m), "sd Monat %.2f%%" % (m.std()*100))
print("Jahre", len(j), "sd Jahr %.1f%%" % (j.std()*100))
nov_apr = m[m.index.month.isin([11,12,1,2,3,4])]; mai_okt = m[m.index.month.isin(range(5,11))]
print("sd Halbjahr ~ %.1f%%" % (m.rolling(6).apply(lambda x: (1+x).prod()-1).std()*100))
print("Gold Monate", len(g), "sd %.2f%%" % (g.std()*100))
print("Zyklen 4J seit 1926:", (2026-1926)//4, "; Shiller 1871-1926:", (1926-1871)//4)
