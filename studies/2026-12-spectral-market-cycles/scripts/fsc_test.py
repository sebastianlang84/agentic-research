"""Study 3: false alarms, sensitivity and usefulness of the rebuilt scanner (plan-scanner.md).
Call from the study folder: fsc_test.py [--schnell]  -> ergebnis_fsc.json (--schnell: small trial run)"""
import sys, json, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, pandas as pd
import fsc_scanner as S

SEED = 20261208
SCHNELL = "--schnell" in sys.argv
N_PFADE, N_URSPRUNG = (20, 5) if SCHNELL else (200, 20)
N_PFLANZ = 50 if SCHNELL else 500
A_WERTE, P_WERTE = (0.03, 0.06, 0.125, 0.25, 0.5, 1.0), (40, 120, 250)
D = pathlib.Path("daten")


def lade():
    R = {}
    m = pd.read_csv(D / "markt_tag.csv", parse_dates=["datum"]).set_index("datum")
    R["SP"] = (m.index, np.log1p(m["rendite"]).cumsum().values, (21, 63))
    for name, sym, h in (("GOLD", "GCF", (21, 63)), ("BTC", "BTCUSD", (30, 90)),
                         ("ERDGAS", "NGF", (21, 63)), ("HEIZOEL", "HOF", (21, 63)), ("MAIS", "ZCF", (21, 63))):
        y = pd.read_csv(D / f"yahoo_{sym}.csv", parse_dates=["datum"]).drop_duplicates("datum").set_index("datum")
        R[name] = (y.index, np.log(y["schluss"].values), h)
    # Condition 5: series without roll jumps (outside the decision)
    y = pd.read_csv(D / "yahoo_CORN.csv", parse_dates=["datum"]).drop_duplicates("datum").set_index("datum")
    R["MAIS_FONDS"] = (y.index, np.log(y["schluss"].values), (21, 63))
    for name in ("ERDGAS_KASSA", "HEIZOEL_KASSA"):   # EIA spot prices (scripts/lade_eia.py)
        y = pd.read_csv(D / f"eia_{name}.csv", parse_dates=["datum"]).drop_duplicates("datum").set_index("datum")
        R[name] = (y.index, np.log(y["schluss"].values), (21, 63))
    return R


def bootstrap_pfad(x, rng, block=20):
    """Stationary block bootstrap of the log returns (Politis/Romano), same length."""
    r = np.diff(x); n = len(r); out = np.empty(n); i = rng.integers(n)
    for k in range(n):
        out[k] = r[i]
        i = rng.integers(n) if rng.random() < 1 / block else (i + 1) % n
    return np.concatenate([[x[0]], x[0] + np.cumsum(out)])


def pfade(x, rng):
    return [bootstrap_pfad(x, rng) for _ in range(N_PFADE)]


def echt_stufen(kal):
    return {"fsc": lambda c: c["p"] < 0.51, "nominal": lambda c: c["p"] < 0.05,
            "kalibriert": lambda c: c["K"] > kal}


def kriterium1(PF, rng):
    """Condition 4: (a) share per candidate with p < 0.05 (Bartels on the detrended series; variant raw series);
    (b) share of windows with at least one genuine candidate; largest K per window for the calibration."""
    zeilen, kand_p, kand_p_roh, pfad = [], [], [], []
    for ip, y in enumerate(PF):
        for T in rng.integers(S.L, len(y), N_URSPRUNG):
            w = y[T - S.L:T]; k, _ = S.scan(w)
            kand_p += [c["p"] for c in k]
            kand_p_roh += [S.bartels(w - w.mean(), c["P"])[1] for c in k]
            zeilen.append(dict(maxK=max(c["K"] for c in k), p_min=min(c["p"] for c in k), n_kand=len(k),
                               P_staerkster=k[0]["P"], P_amp=max(k, key=lambda c: c["amp"])["P"]))
            pfad.append(ip)
    z = pd.DataFrame(zeilen); kal = float(np.quantile(z["maxK"], 0.95)); kp = np.array(kand_p)
    def quote(maske):
        je_pfad = pd.Series(np.asarray(maske, float)).groupby(np.array(pfad)).mean()
        return dict(quote=float(np.mean(maske)), se_pfade=float(je_pfad.std(ddof=1) / np.sqrt(len(je_pfad))))
    return dict(
        n_fenster=len(z), n_kandidaten=len(kp), kandidaten_je_fenster=float(z["n_kand"].mean()),
        je_kandidat_p_unter_005=float(np.mean(kp < 0.05)), je_kandidat_p_unter_051=float(np.mean(kp < 0.51)),
        je_kandidat_p_unter_005_rohreihe=float(np.mean(np.array(kand_p_roh) < 0.05)),
        K_kalibriert=kal, tor_k1_bestanden=bool(np.mean(kp < 0.05) <= 0.10),
        fenster_mind_ein_echt_nominal=quote(z["p_min"] < 0.05), fenster_mind_ein_echt_fsc=quote(z["p_min"] < 0.51),
        P_staerkster_quantile=[float(v) for v in np.quantile(z["P_staerkster"], [.1, .25, .5, .75, .9])],
        P_amp_quantile=[float(v) for v in np.quantile(z["P_amp"], [.1, .25, .5, .75, .9])],
        anteil_P_staerkster_unter_20=float(np.mean(z["P_staerkster"] < 20)),
        anteil_P_amp_ueber_250=float(np.mean(z["P_amp"] > 250))), kal


def kriterium2(x, PF, rng, kal):
    """Condition 3: detection over a grid of a, share of variance per cell; no pass mark."""
    sig = float(np.std(np.diff(x))); E = {}
    for P in P_WERTE:
        for a in A_WERTE:
            hit = 0; A = a * sig * np.sqrt(P)
            for _ in range(N_PFLANZ):
                y = PF[rng.integers(len(PF))]; T = int(rng.integers(S.L, len(y)))
                w = y[T - S.L:T] + A * np.sin(2 * np.pi * np.arange(S.L) / P + rng.uniform(0, 2 * np.pi))
                k, _ = S.scan(w); e = [c for c in k if c["K"] > kal]
                hit += bool(e) and abs(e[0]["P"] - P) <= 0.1 * P
            E[f"P{P}_a{a}"] = dict(quote=hit / N_PFLANZ, amplitude_log=A,
                                   varianzanteil=float(A ** 2 * 2 * np.sin(np.pi / P) ** 2 / sig ** 2))
        for g in (0.5, 0.8):
            ok = [a for a in A_WERTE if E[f"P{P}_a{a}"]["quote"] >= g]
            E[f"P{P}_kleinstes_a_ab_{int(g*100)}"] = min(ok) if ok else None
    return E


def kreis_p(pred, out, back):
    """One-sided p over all circular shifts of the forecast series (pred 0 = no forecast)."""
    m = pred != 0
    def stat(pr):
        mm = pr != 0
        return np.mean(pr[mm] == out[mm]) - np.mean(back[mm] == out[mm]) if mm.any() else np.nan
    s0 = stat(pred); n = len(pred)
    null = np.array([stat(np.roll(pred, k)) for k in range(1, n)])
    null = null[~np.isnan(null)]
    return float(s0), float((1 + np.sum(null >= s0 - 1e-12)) / (1 + len(null))), int(m.sum())


def block_iv(d, rng, block=5, n=2000):
    d = np.asarray(d, float); nb = int(np.ceil(len(d) / block)); st = np.arange(len(d) - block + 1)
    v = [np.mean(np.concatenate([d[s:s + block] for s in rng.choice(st, nb)])[:len(d)]) for _ in range(n)]
    return [float(np.percentile(v, 5)), float(np.percentile(v, 95))]


def kriterium3(x, h, rng, kal, art="hp", komposit=False, mit_drift=True):
    """Condition 1: forecast = sign(drift per bar * h + s(T+h) - s(T)); variant without drift.
    Look-back rule = sign of the drift. Measure: hit rate of the scanner minus that of the look-back rule."""
    stufen = echt_stufen(kal); T_all = np.arange(S.L, len(x) - h + 1, h)
    pred = {s: [] for s in ("ungefiltert", "fsc", "nominal", "kalibriert")}; out, back, P_dom = [], [], []
    for T in T_all:
        w = x[T - S.L:T]; k, r = S.scan(w, art); drift = (w[-1] - w[0]) / (S.L - 1)
        for st in pred:
            wahl = [c for c in k if st == "ungefiltert" or stufen[st](c)]
            if not wahl:
                pred[st].append(0); continue
            wahl = wahl[:3] if komposit else wahl[:1]
            ds = 0.0
            for c in wahl:
                a, b, TT = S.sinus_anpassung(r, c["P"]); om = 2 * np.pi / c["P"]
                ds += a * (np.cos(om * (TT + h)) - np.cos(om * TT)) + b * (np.sin(om * (TT + h)) - np.sin(om * TT))
            v = (drift * h if mit_drift else 0.0) + ds
            pred[st].append(1 if v > 0 else -1)
            if st == "ungefiltert": P_dom.append(wahl[0]["P"])
        out.append(1 if x[T - 1 + h] > x[T - 1] else -1)
        back.append(1 if drift > 0 else -1)
    out, back = np.array(out), np.array(back); E = {}
    for st, p in pred.items():
        p = np.array(p); m = p != 0; n = int(m.sum())
        if n < 3:
            E[st] = dict(n=n); continue
        dz, pv, _ = kreis_p(p, out, back)
        d = (p[m] == out[m]).astype(float) - (back[m] == out[m])
        E[st] = dict(n=n, treffer_scanner=float(np.mean(p[m] == out[m])),
                     treffer_rueckblick=float(np.mean(back[m] == out[m])),
                     uebereinstimmung_mit_rueckblick=float(np.mean(p[m] == back[m])),
                     diff=float(d.mean()), p_passung=pv, iv90=block_iv(d, rng) if n > 10 else None)
    E["n_zeitpunkte"] = len(T_all); E["anteil_steigend"] = float(np.mean(out == 1))
    E["P_dominant_quantile"] = [float(v) for v in np.quantile(P_dom, [.1, .5, .9])]
    return E


def holm(p):
    p = np.asarray(p); o = np.argsort(p); m = len(p); adj = np.empty(m); cur = 0
    for i, j in enumerate(o):
        cur = max(cur, (m - i) * p[j]); adj[j] = min(1, cur)
    return adj


def eine_reihe(arg):
    name, (idx, x, hs), seed = arg
    rng = np.random.default_rng(seed); t0 = time.time()
    PF = pfade(x, rng)
    e1, kal = kriterium1(PF, rng); print(name, "K1", round(time.time() - t0), e1["je_kandidat_p_unter_005"], flush=True)
    e2 = kriterium2(x, PF, rng, kal); print(name, "K2", round(time.time() - t0), flush=True)
    e3 = {f"h{h}": kriterium3(x, h, rng, kal) for h in hs}
    var = {f"h{hs[0]}_ohne_drift": kriterium3(x, hs[0], rng, kal, mit_drift=False)["ungefiltert"],
           f"h{hs[0]}_linear": kriterium3(x, hs[0], rng, kal, art="linear")["ungefiltert"],
           f"h{hs[0]}_komposit": kriterium3(x, hs[0], rng, kal, komposit=True)["ungefiltert"]}
    print(name, "K3", round(time.time() - t0), {k: (round(v["ungefiltert"]["diff"], 3), v["ungefiltert"]["p_passung"]) for k, v in e3.items()}, flush=True)
    return name, dict(von=str(idx[0].date()), bis=str(idx[-1].date()), n_bars=len(x), sekunden=round(time.time() - t0),
                      kriterium1=e1, kriterium2=e2, kriterium3=e3, varianten=var)


def entscheidung(sp):
    """Condition 2: decision on the S&P only, Holm over 2 horizons, equivalence bound 3 points."""
    hs = list(sp["kriterium3"]); u = [sp["kriterium3"][h]["ungefiltert"] for h in hs]
    adj = holm([z["p_passung"] for z in u])
    for z, a in zip(u, adj):
        z["p_holm_sp"] = float(a)
    traegt = any(a < 0.05 and z["diff"] > 0 and z["iv90"][0] > 0 for z, a in zip(u, adj))
    traegt_nicht = all(z["iv90"][1] < 0.03 for z in u)
    return "trägt" if traegt else ("trägt nicht" if traegt_nicht else "unentschieden")


def main():
    from multiprocessing import Pool
    R = lade(); ss = np.random.SeedSequence(SEED).spawn(len(R)); t0 = time.time()
    with Pool(min(4, len(R))) as pool:
        E = dict(pool.map(eine_reihe, [(n, R[n], s) for n, s in zip(R, ss)]))
    E["_entscheidung_kriterium3"] = entscheidung(E["SP"])
    E["_kriterium1_tor"] = {n: E[n]["kriterium1"]["tor_k1_bestanden"] for n in R if n in ("SP", "GOLD", "BTC", "ERDGAS", "HEIZOEL", "MAIS")}
    E["_meta"] = dict(seed=SEED, schnell=SCHNELL, N_PFADE=N_PFADE, N_URSPRUNG=N_URSPRUNG, N_PFLANZ=N_PFLANZ,
                      L=S.L, perioden=[S.P_MIN, S.P_MAX], hp_lambda=S.LAM, sekunden=round(time.time() - t0))
    pathlib.Path("ergebnis_fsc_schnell.json" if SCHNELL else "ergebnis_fsc.json").write_text(
        json.dumps(E, indent=1, ensure_ascii=False, default=float))
    print("Entscheidung K3:", E["_entscheidung_kriterium3"], "K1-Tor:", E["_kriterium1_tor"])


if __name__ == "__main__":
    main()
