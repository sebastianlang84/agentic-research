"""Calendar test H1-H8 (plan-calendar.md).

Call from the study folder:
  kalender_test.py --kontrolle   control on real returns with a shifted calendar
                                 and planted effects -> kontrolle_kalender.json
  kalender_test.py --feiertage   only print the scheduled and special closings
  kalender_test.py               one run on the real data -> ergebnis_kalender.json
"""
import json, sys, pathlib
import numpy as np, pandas as pd

ORDNER = pathlib.Path(__file__).resolve().parent.parent
N_PERM = 10_000
N_BOOT = 2_000
ENDE_MARKT = pd.Timestamp("2026-09-30")
ENDE_GOLD = pd.Timestamp("2026-11-30")


# ---------- series ----------
def lade():
    t = pd.read_csv(ORDNER / "daten/markt_tag.csv", parse_dates=["datum"]).set_index("datum")
    r = t["rendite"]
    m = (1 + r).resample("ME").prod() - 1
    j = jahre(m)
    s = pd.read_csv(ORDNER / "daten/shiller_monat.csv")
    s.index = pd.PeriodIndex(s["monat"], freq="M").to_timestamp(how="end").normalize()
    sm = s["rendite"]
    g = pd.read_csv(ORDNER / "daten/gold_tag.csv", parse_dates=["datum"]).set_index("datum")["schluss"]
    gm = g[g.index <= ENDE_GOLD].resample("ME").last().pct_change().dropna()
    wb = pd.read_csv(ORDNER / "daten/gold_monat.csv")
    wb.index = pd.PeriodIndex(wb["monat"], freq="M").to_timestamp(how="end").normalize()
    f = pd.to_datetime(pd.read_csv(ORDNER / "daten/fomc_termine.csv")["datum"])
    return dict(r=r, m=m, j=j, sm=sm, sj=jahre(sm), gm=gm, wb=wb["rendite"], fomc=f)


def jahre(m):
    n = m.groupby(m.index.year).size()
    j = (1 + m).groupby(m.index.year).prod() - 1
    return j[n == 12]


def zeit(x, a, b):
    return x[(x.index >= pd.Timestamp(a)) & (x.index <= pd.Timestamp(b))]


def jz(j, a, b):
    return j[(j.index >= a) & (j.index <= b)]


def pval(stat, null, richtung):
    """One-sided in the direction of the literature (+1 higher, -1 lower)."""
    return float((1 + np.sum(richtung * null >= richtung * stat)) / (1 + len(null)))


def holm(ps):
    k = len(ps); order = np.argsort(ps); adj = np.empty(k); run = 0.0
    for i, j in enumerate(order):
        run = max(run, min(1.0, (k - i) * ps[j])); adj[j] = run
    return adj


# ---------- H1/H2: phases of the presidential term ----------
def phasen_stats(x, ph):
    """a_k: phase k against the other three; b_k: phase k against the two that are neither k nor k+1."""
    mu = np.array([x[ph == k].mean() for k in range(4)])
    a = np.array([mu[k] - np.mean([mu[i] for i in range(4) if i != k]) for k in range(4)])
    b = np.array([mu[k] - np.mean([mu[i] for i in range(4) if i not in (k, (k + 1) % 4)]) for k in range(4)])
    return a, b


def h12(j, rng, n_perm=N_PERM):
    """H1 = a_3 (p from the maximum of a_k), H2 = b_2 (p from the minimum of b_k). Null: phases permuted."""
    x = j.values; ph = j.index.values % 4
    a, b = phasen_stats(x, ph)
    na = np.empty((n_perm, 4)); nb = np.empty((n_perm, 4))
    for i in range(n_perm):
        na[i], nb[i] = phasen_stats(x, rng.permutation(ph))
    return dict(H1=(a[3], pval(a[3], na.max(1), +1)), H2=(b[2], pval(b[2], nb.min(1), -1)), n=len(x))


def h12_punkt(j):
    a, b = phasen_stats(j.values, j.index.values % 4)
    return {"H1": a[3], "H2": b[2]}


# ---------- H3/H4/H7: months ----------
def resid(m):
    return m - m.groupby(m.index.year).transform("mean")


def monat_stats(res, mon):
    return np.array([res[mon == k].mean() if np.any(mon == k) else np.nan for k in range(1, 13)])


def monat_familie(m, rng, n_perm=N_PERM, block=500):
    """Monthly means adjusted for the year; null: values shuffled within each year over the months
    present (equivalent to shuffling the labels). Missing months only at the end of a year."""
    res = resid(m); mon = m.index.month.values
    stat = monat_stats(res.values, mon)
    ys = np.unique(m.index.year); R = np.full((len(ys), 12), np.nan)
    R[np.searchsorted(ys, m.index.year), mon - 1] = res.values
    fehlt = np.isnan(R)
    assert all((~fehlt[i]).sum() == 0 or fehlt[i, :(~fehlt[i]).sum()].sum() == 0 for i in range(len(ys))), "Lücke nicht am Jahresende"
    null = np.empty((n_perm, 12))
    for a in range(0, n_perm, block):
        b = min(n_perm, a + block)
        keys = rng.random((b - a, len(ys), 12)); keys[:, fehlt] = np.inf
        P = np.take_along_axis(np.broadcast_to(R, keys.shape), np.argsort(keys, axis=2), axis=2)
        null[a:b] = np.nanmean(P, axis=1)
    return stat, null


def h7_stat(stat):
    return np.nanmean([stat[8], stat[10]])


# ---------- H5: half-years ----------
def halbjahr_diff(m, ohne_sep_nov=False):
    """Per year y: winter Nov y to Apr y+1 minus summer May to Oct y (complete pairs only)."""
    out = {}
    so_m = [5, 6, 7, 8, 10] if ohne_sep_nov else list(range(5, 11))
    for y in np.unique(m.index.year):
        so = m[(m.index.year == y) & m.index.month.isin(so_m)]
        wi = m[((m.index.year == y) & (m.index.month >= (12 if ohne_sep_nov else 11)))
               | ((m.index.year == y + 1) & (m.index.month <= 4))]
        if len(so) == len(so_m) and len(wi) == (5 if ohne_sep_nov else 6):
            out[y] = (1 + wi).prod() - (1 + so).prod()
    return pd.Series(out, dtype=float)


def h5(d, rng, n_perm=N_PERM):
    x = d.values; stat = x.mean()
    null = (rng.choice([-1, 1], (n_perm, len(x))) * x).mean(1)
    return stat, pval(stat, null, +1)


# ---------- holidays ----------
def ostern(y):
    a = y % 19; b, c = divmod(y, 100); d, e = divmod(b, 4); f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30; i, k = divmod(c, 4); l = (32 + 2 * e + 2 * i - h - k) % 7
    mm = (a + 11 * h + 22 * l) // 451; mo, da = divmod(h + l - 7 * mm + 114, 31)
    return pd.Timestamp(y, mo, da + 1)


def beob(c, mo, d):
    """Fixed holiday with shift: Sunday -> Monday, Saturday -> Friday."""
    f = pd.Timestamp(c.year, mo, d)
    if f.weekday() == 6: f += pd.Timedelta(days=1)
    elif f.weekday() == 5: f -= pd.Timedelta(days=1)
    return c == f


def planmaessig(c):
    y, mo, d, wd = c.year, c.month, c.day, c.weekday()
    regeln = [
        beob(c, 1, 1),
        mo == 12 and d == 31 and wd == 4,                       # New Year falls on a Saturday
        mo == 1 and wd == 0 and 15 <= d <= 21 and y >= 1998,
        mo == 2 and y <= 1953 and beob(c, 2, 12),
        mo == 2 and y <= 1970 and beob(c, 2, 22),
        mo == 2 and wd == 0 and 15 <= d <= 21 and y >= 1971,
        c == ostern(y) - pd.Timedelta(days=2),
        mo == 5 and y <= 1970 and beob(c, 5, 30),
        mo == 5 and wd == 0 and d >= 25 and y >= 1971,
        mo == 7 and beob(c, 7, 4),
        mo == 9 and wd == 0 and d <= 7,
        mo == 10 and y <= 1953 and beob(c, 10, 12),
        mo == 11 and wd == 1 and 2 <= d <= 8 and y <= 1980,
        mo == 11 and y <= 1953 and beob(c, 11, 11),
        mo == 11 and wd == 3 and d >= 22,
        mo == 12 and beob(c, 12, 25),
        mo == 6 and y >= 2022 and beob(c, 6, 19),
    ]
    return any(regeln)


def schliessungen(r):
    tage = r.index; out = []
    for a, b in zip(tage[:-1], tage[1:]):
        for c in pd.bdate_range(a + pd.Timedelta(days=1), b - pd.Timedelta(days=1)):
            out.append((a, c, planmaessig(c)))
    return pd.DataFrame(out, columns=["vortag", "tag", "plan"])


# ---------- event days: Welch t against stratified random days ----------
def schichten(idx):
    s = pd.Series(np.arange(len(idx)), index=idx); mon = idx.to_period("M")
    pos = s.groupby(mon).cumcount().values
    rueck = s.groupby(mon).cumcount(ascending=False).values
    tom = (pos < 3) | (rueck == 0)
    return list(zip(idx.year, idx.day_of_week, tom)), tom


def welch(ms, vs, ns, mr, vr, nr):
    return (ms - mr) / np.sqrt(vs / ns + vr / nr)


def ereignis_test(r, ereignis, rng, richtung, n_perm=N_PERM):
    """Welch t of event days against the others; null: one random day of the same stratum per event
    (year, weekday, turn of the month), without real event days."""
    lab = r.index.isin(ereignis); x = r.values
    sch, _ = schichten(r.index)
    rest = x[~lab]; mr, vr, nr = rest.mean(), rest.var(ddof=1), len(rest)
    ev = x[lab]; n = len(ev)
    t_obs = welch(ev.mean(), ev.var(ddof=1), n, mr, vr, nr)
    pools, pools_jw = {}, {}
    for i in np.where(~lab)[0]:
        pools.setdefault(sch[i], []).append(i); pools_jw.setdefault(sch[i][:2], []).append(i)
    S = np.zeros(n_perm); Q = np.zeros(n_perm)
    keys = pd.Series([sch[i] for i in np.where(lab)[0]]).value_counts()
    for key, k in keys.items():
        pool = np.array(pools.get(key) or pools_jw.get(key[:2]) or np.where(~lab)[0])
        v = x[pool[rng.integers(len(pool), size=(n_perm, k))]]
        S += v.sum(1); Q += (v ** 2).sum(1)
    ms = S / n; vs = (Q - S ** 2 / n) / (n - 1)
    null = welch(ms, vs, n, mr, vr, nr)
    return dict(diff=float(ev.mean() - mr), t=float(t_obs), p=pval(t_obs, null, richtung), n=int(n),
                sd_verh=float(ev.std(ddof=1) / rest.std(ddof=1)))


# ---------- intervals ----------
def boot_jahre(werte, fn, rng, n=N_BOOT):
    """werte: series with the year (int) as index; draws whole years."""
    gruppen = {y: werte[werte.index == y] for y in np.unique(werte.index)}
    ys = np.array(list(gruppen)); out = np.empty(n)
    for i in range(n):
        out[i] = fn(pd.concat([gruppen[y] for y in rng.choice(ys, len(ys))]))
    return out


def iv(a):
    return [float(np.percentile(a, 5)), float(np.percentile(a, 95))]


def kosten(jahr):
    """Round-trip cost by era (assumption in the plan)."""
    return 0.010 if jahr < 1975 else 0.005 if jahr < 1993 else 0.001 if jahr < 2005 else 0.0005


# ---------- run ----------
def lauf(D, rng):
    r, m, j = D["r"], D["m"], D["j"]
    E = {}

    # H1/H2
    jn = jz(j, 1968, 2025); res = h12(jn, rng)
    for h, richt in (("H1", +1), ("H2", -1)):
        stat, p = res[h]
        bn = boot_jahre(pd.Series(jn.values, index=jn.index), lambda s, h=h: h12_punkt(s)[h], rng)
        jv = jz(j, 1927, 1967)
        bv = boot_jahre(pd.Series(jv.values, index=jv.index), lambda s, h=h: h12_punkt(s)[h], rng)
        sj = jz(D["sj"], 1871, 1925)
        E[h] = dict(nach=stat, p=p, iv_nach=iv(bn), vor=h12_punkt(jv)[h], iv_vor=iv(bv),
                    shiller_1871_1925=h12_punkt(sj)[h], diff_iv=iv(bn - bv), n=res["n"], richtung=richt,
                    netto_je_ereignis=richt * stat - np.mean([kosten(y) for y in jn.index[jn.index % 4 == (3 if h == "H1" else 2)]]),
                    sd_boot=float(np.std(bn)))

    # H3/H4
    mn = zeit(m, "1968-01-01", ENDE_MARKT); stat, null = monat_familie(mn, rng)
    mv = zeit(m, "1927-01-01", "1967-12-31"); stat_v = monat_stats(resid(mv).values, mv.index.month.values)
    for h, k, richt in (("H3", 9, -1), ("H4", 11, +1)):
        ext = null.min(1) if richt < 0 else null.max(1)
        bn = boot_jahre(pd.Series(mn.values, index=mn.index.year), lambda s, k=k: _mres(s, mn, k), rng)
        bv = boot_jahre(pd.Series(mv.values, index=mv.index.year), lambda s, k=k: _mres(s, mv, k), rng)
        E[h] = dict(nach=float(stat[k - 1]), p=pval(stat[k - 1], ext, richt), p_ohne_auswahl=pval(stat[k - 1], null[:, k - 1], richt),
                    iv_nach=iv(bn), vor=float(stat_v[k - 1]), iv_vor=iv(bv), diff_iv=iv(bn - bv),
                    n=int((mn.index.month == k).sum()), richtung=richt,
                    netto_je_ereignis=richt * float(stat[k - 1]) - np.mean([kosten(y) for y in range(1968, 2027)]),
                    sd_boot=float(np.std(bn)), monatsmittel_nach=[float(v) for v in stat],
                    monatsmittel_vor=[float(v) for v in stat_v])

    # H5
    d_all = halbjahr_diff(m); dn = d_all[(d_all.index >= 2003) & (d_all.index <= 2025)]
    dv = d_all[(d_all.index >= 1927) & (d_all.index <= 2002)]
    stat, p = h5(dn, rng)
    bn = boot_jahre(dn, lambda s: s.mean(), rng); bv = boot_jahre(dv, lambda s: s.mean(), rng)
    d2 = halbjahr_diff(m, True); d2n = d2[(d2.index >= 2003) & (d2.index <= 2025)]
    ds = halbjahr_diff(D["sm"]); ds = ds[(ds.index >= 1871) & (ds.index <= 1924)]
    E["H5"] = dict(nach=float(stat), p=p, iv_nach=iv(bn), vor=float(dv.mean()), iv_vor=iv(bv), diff_iv=iv(bn - bv),
                   shiller_1871_1924_verschmiert=float(ds.mean()), ohne_sep_nov_nach=float(d2n.mean()),
                   n=len(dn), richtung=+1, netto_je_ereignis=float(stat) - 2 * np.mean([kosten(y) for y in dn.index]),
                   sd_boot=float(np.std(bn)))

    # H6
    sl = schliessungen(r)
    plan = sl[sl.plan]; sonder = sl[~sl.plan]
    for h, ev, a, b, va, vb, richt in (
        ("H6", pd.DatetimeIndex(plan.vortag.unique()), "1989-01-01", ENDE_MARKT, "1927-01-01", "1988-12-31", +1),
        ("H8", pd.DatetimeIndex(D["fomc"]), "2012-01-01", ENDE_MARKT, "1994-01-01", "2011-12-31", +1)):
        rn = zeit(r, a, b); rv = zeit(r, va, vb)
        en = ev[(ev >= rn.index[0]) & (ev <= rn.index[-1])]; evv = ev[(ev >= rv.index[0]) & (ev <= rv.index[-1])]
        tn = ereignis_test(rn, en, rng, richt); tv = ereignis_test(rv, evv, rng, richt, n_perm=1000)
        bn = boot_jahre(_markiert(rn, en), _diff, rng); bv = boot_jahre(_markiert(rv, evv), _diff, rng)
        jahre_ev = en.year
        E[h] = dict(nach=tn["diff"], t=tn["t"], p=tn["p"], sd_verh=tn["sd_verh"], n=tn["n"], iv_nach=iv(bn),
                    vor=tv["diff"], t_vor=tv["t"], n_vor=tv["n"], iv_vor=iv(bv), diff_iv=iv(bn - bv), richtung=richt,
                    netto_je_ereignis=tn["diff"] - np.mean([kosten(y) for y in jahre_ev]), sd_boot=float(np.std(bn)))
    sn = pd.DatetimeIndex(sonder.vortag.unique()); rn = zeit(r, "1989-01-01", ENDE_MARKT)
    alle = pd.DatetimeIndex(sl.vortag.unique()); alle = alle[(alle >= rn.index[0])]
    E["H6"]["nebenrechnung_mit_sonderschliessungen"] = ereignis_test(rn, alle, rng, +1, n_perm=2000)
    E["H6"]["sonderschliessungen_nach_1989"] = [str(x.date()) for x in sonder.tag if x >= pd.Timestamp("1989-01-01")]

    # H7
    gm = D["gm"]; gn = zeit(gm, "2011-01-01", ENDE_GOLD); stat, null = monat_familie(gn, rng)
    s7 = h7_stat(stat); nul7 = np.nanmean(null[:, [8, 10]], 1)
    gv = zeit(gm, "2001-01-01", "2010-12-31"); sv = monat_stats(resid(gv).values, gv.index.month.values)
    wbv = zeit(D["wb"], "1972-01-01", "2010-12-31"); sw = monat_stats(resid(wbv).values, wbv.index.month.values)
    bn = boot_jahre(pd.Series(gn.values, index=gn.index.year), lambda s: _mres2(s, gn), rng)
    bv = boot_jahre(pd.Series(gv.values, index=gv.index.year), lambda s: _mres2(s, gv), rng)
    E["H7"] = dict(nach=float(s7), p=pval(s7, nul7, +1), iv_nach=iv(bn), vor=float(h7_stat(sv)), iv_vor=iv(bv),
                   diff_iv=iv(bn - bv), weltbank_1972_2010_info=float(h7_stat(sw)), vor_tor="Baur 2013 (nicht eigenständig geprüft)",
                   n=int(gn.index.month.isin([9, 11]).sum()), richtung=+1,
                   netto_je_ereignis=float(s7) - 0.0005, sd_boot=float(np.std(bn)),
                   monatsmittel_nach=[float(v) for v in stat])

    namen = ["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8"]
    adj = holm(np.array([E[h]["p"] for h in namen]))
    for h, a in zip(namen, adj):
        e = E[h]; e["p_holm"] = float(a)
        e["richtung_vor_gleich"] = bool(np.sign(e["vor"]) == e["richtung"]) if h != "H7" else None
        e["besteht_noch"] = bool(a < 0.05 and np.sign(e["nach"]) == e["richtung"]
                                 and (e["richtung_vor_gleich"] if h != "H7" else True))
        e["handelbar"] = bool(e["netto_je_ereignis"] > 0)
    return E


def _mres(s, ref, k):
    """Monthly mean k from year-adjusted returns; s has years as index, order as in ref per year."""
    v = _resid_mit_wdh(s, ref); return v[v.index == k].mean()


def _mres2(s, ref):
    v = _resid_mit_wdh(s, ref); return v[v.index.isin([9, 11])].groupby(level=0).mean().mean()


def _resid_mit_wdh(s, ref):
    """Residuals per drawn year; a year drawn twice counts twice."""
    parts = []
    zahl = s.index.value_counts()
    for y in pd.unique(s.index):
        mm = ref[ref.index.year == y]
        wdh = int(round(zahl[y] / len(mm)))
        parts += [pd.Series(resid(mm).values, index=mm.index.month)] * wdh
    return pd.concat(parts)


def _markiert(rr, ev):
    lab = rr.index.isin(ev)
    return pd.Series(list(zip(rr.values, lab)), index=rr.index.year)


def _diff(s):
    a = np.array([v for v, l in s.values if l]); b = np.array([v for v, l in s.values if not l])
    return a.mean() - b.mean() if len(a) else np.nan


# ---------- control ----------
def kontrolle(D, rng, reps=200, n_perm=1000):
    r, m, j = D["r"], D["m"], D["j"]
    out = {}
    # Months: real monthly returns shuffled within the year; without and with 2 points in September
    mn = zeit(m, "1968-01-01", ENDE_MARKT); jahr = mn.index.year.values
    fa, tr = [], []
    for _ in range(reps):
        x = mn.values.copy()
        for y in np.unique(jahr):
            g = np.where(jahr == y)[0]; x[g] = rng.permutation(x[g])
        ms = pd.Series(x, index=mn.index)
        st, nu = monat_familie(ms, rng, n_perm)
        fa.append(pval(st[8], nu.min(1), -1) < 0.05)
        ms2 = ms.copy(); ms2[ms2.index.month == 9] -= 0.02
        st2, nu2 = monat_familie(ms2, rng, n_perm)
        tr.append(pval(st2[8], nu2.min(1), -1))
    tr = np.array(tr)
    out["H3_fehlalarm_5pct"] = float(np.mean(fa)); out["H3_erkennung_2pkt_p05"] = float(np.mean(tr < 0.05))
    out["H3_erkennung_2pkt_holm_schlimmst"] = float(np.mean(tr < 0.05 / 8))
    # Years: phases shuffled, without and with 11 points in year 3
    jn = jz(j, 1968, 2025); fa, tr = [], []
    for _ in range(reps):
        x = rng.permutation(jn.values); js = pd.Series(x, index=jn.index)
        fa.append(h12(js, rng, n_perm)["H1"][1] < 0.05)
        js2 = js.copy(); js2[js2.index % 4 == 3] += 0.11
        tr.append(h12(js2, rng, n_perm)["H1"][1])
    tr = np.array(tr)
    out["H1_fehlalarm_5pct"] = float(np.mean(fa)); out["H1_erkennung_11pkt_p05"] = float(np.mean(tr < 0.05))
    out["H1_erkennung_11pkt_holm_schlimmst"] = float(np.mean(tr < 0.05 / 8))
    # Event days: real dates shifted by 5-15 random trading days
    sl = schliessungen(r); feier = pd.DatetimeIndex(sl[sl.plan].vortag.unique())
    for h, ev, a in (("H8", pd.DatetimeIndex(D["fomc"]), "2012-01-01"), ("H6", feier, "1989-01-01")):
        rn = zeit(r, a, ENDE_MARKT); pos = np.where(rn.index.isin(ev))[0]
        _, tom = schichten(rn.index)
        res = {"fehlalarm": [], "fehlalarm_streuung_x1_3": [], "fehlalarm_monatswechsel_0_1pct": [], "erkennung_0_35pct": []}
        for _ in range(reps):
            sh = pos + rng.choice([-1, 1]) * rng.integers(5, 16)
            sh = sh[(sh >= 0) & (sh < len(rn))]; pe = rn.index[sh]
            res["fehlalarm"].append(ereignis_test(rn, pe, rng, +1, n_perm)["p"] < 0.05)
            x = rn.copy(); mu = x.mean(); lab = x.index.isin(pe)
            x[lab] = mu + (x[lab] - mu) * 1.3
            res["fehlalarm_streuung_x1_3"].append(ereignis_test(x, pe, rng, +1, n_perm)["p"] < 0.05)
            y = rn.copy(); y[tom] += 0.001
            res["fehlalarm_monatswechsel_0_1pct"].append(ereignis_test(y, pe, rng, +1, n_perm)["p"] < 0.05)
            z = rn.copy(); z[lab] += 0.0035
            res["erkennung_0_35pct"].append(ereignis_test(z, pe, rng, +1, n_perm)["p"] < 0.05)
        for k, v in res.items():
            out[f"{h}_{k}"] = float(np.mean(v))
    return out


def main():
    rng = np.random.default_rng(20261208)
    D = lade()
    if "--feiertage" in sys.argv:
        sl = schliessungen(D["r"])
        print("planmäßig:", sl.plan.sum(), "Sonder:", (~sl.plan).sum())
        sl["jahrzehnt"] = sl.tag.dt.year // 10 * 10
        print(sl.groupby(["jahrzehnt", "plan"]).size().unstack(fill_value=0).to_string())
        print("Sonderschließungen:", ", ".join(str(d.date()) for d in sl[~sl.plan].tag))
        return
    if "--kontrolle" in sys.argv:
        reps = int(sys.argv[sys.argv.index("--reps") + 1]) if "--reps" in sys.argv else 200
        out = kontrolle(D, rng, reps=reps)
        (ORDNER / "kontrolle_kalender.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out, indent=1)); return
    E = lauf(D, rng)
    (ORDNER / "ergebnis_kalender.json").write_text(json.dumps(E, indent=1, default=float))
    for h, e in E.items():
        print(h, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in e.items()
                  if k in ("nach", "p", "p_holm", "vor", "n", "besteht_noch", "handelbar", "sd_verh")})


if __name__ == "__main__":
    main()
