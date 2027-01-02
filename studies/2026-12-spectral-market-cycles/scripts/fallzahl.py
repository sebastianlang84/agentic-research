"""Sample-size estimate for Study 2: spread of the after-periods only; effects assumed from the literature."""
import pandas as pd, numpy as np
from scipy.stats import norm
K = 8  # Holm over H1-H8, worst case alpha/K
t = pd.read_csv("daten/markt_tag.csv", parse_dates=["datum"]).set_index("datum")["rendite"]
m = (1 + t).resample("ME").prod() - 1
j = (1 + m).groupby(m.index.year).prod() - 1; j = j[(j.index >= 1927) & (j.index <= 2025)]
g = pd.read_csv("daten/gold_tag.csv", parse_dates=["datum"]).set_index("datum")["schluss"].resample("ME").last().pct_change().dropna()
g = g[g.index <= "2026-11-30"]
f = pd.to_datetime(pd.read_csv("daten/fomc_termine.csv")["datum"])
def zeile(name, n, sd, e, se, k=K):
    """k: Holm divisor in the worst case; H3/H4 additionally x12 (selection over months), H1/H2 x4 (phases)."""
    p1 = norm.cdf(e/se - norm.ppf(.95)); ph = norm.cdf(e/se - norm.ppf(1-.05/k))
    mde = (norm.ppf(1-.05/k) + norm.ppf(.8)) * se
    print(f"| {name} | {n} | {sd*100:.2f} % | {e*100:.2f} % | {se*100:.2f} % | {e/se:.1f} | {p1:.0%} | {ph:.0%} | {mde*100:.2f} % |")
print("| Test | n | Streuung | Effekt (Annahme) | Standardfehler | t erwartet | Power 5 % | Power Holm (8) | 80 %-Effekt nach Holm |")
print("|---|---|---|---|---|---|---|---|---|")
jp = j[j.index >= 1968]; ph = jp.index % 4
n3 = (ph == 3).sum(); zeile("H1 Jahr 3 gegen Rest, 1968–2025", len(jp), jp.std(), .11, jp.std()*np.sqrt(1/n3+1/(len(jp)-n3)), K*4)
n2 = (ph == 2).sum(); n14 = ph.isin([1, 0]).sum()
zeile("H2 Jahr 2 gegen Jahre 1 und 4, 1968–2025", n2+n14, jp.std(), .06, jp.std()*np.sqrt(1/n2+1/n14), K*4)
mp = m[(m.index.year >= 1968)]; res = mp - mp.groupby(mp.index.year).transform("mean"); n = (mp.index.month == 9).sum()
se = res.std()*np.sqrt(1/n+1/(len(mp)-n))
zeile("H3 September, 1968–2026", len(mp), res.std(), .015, se, K*12)
zeile("H4 November, 1968–2026", len(mp), res.std(), .010, se, K*12)
d = []
for y in range(2003, 2026):
    so = m[(m.index.year == y) & m.index.month.isin(range(5, 11))]
    wi = m[((m.index.year == y) & (m.index.month >= 11)) | ((m.index.year == y+1) & (m.index.month <= 4))]
    d.append((1+wi).prod() - (1+so).prod())
d = np.array(d); zeile("H5 Winter minus Sommer, 2003–2025", len(d), d.std(ddof=1), .04, d.std(ddof=1)/np.sqrt(len(d)))
tp = t[t.index.year >= 1989]; nh = 9*37; zeile("H6 vor Feiertag, 1989–2026", len(tp), tp.std(), .0015, tp.std()*np.sqrt(1/nh))
gp = g[g.index.year >= 2011]; gr = gp - gp.groupby(gp.index.year).transform("mean"); ng = (gp.index.month == 9).sum()
zeile("H7 Gold Sep+Nov gegen Rest, 2011–2026", len(gp), gr.std(), .02, gr.std()*np.sqrt(1/(2*ng)+1/(len(gp)-2*ng)))
fp = f[(f >= "2012-01-01") & (f <= t.index.max())]; tq = t[t.index >= "2012-01-01"]
zeile("H8 FOMC-Entscheidtag, 2012–2026", len(fp), tq.std(), .003, tq.std()*np.sqrt(1/len(fp)))
