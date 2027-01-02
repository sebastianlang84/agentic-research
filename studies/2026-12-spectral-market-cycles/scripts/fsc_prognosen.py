"""Study 4: dated forecasts scored by fixed rules (plan-scanner.md).
Call from the study folder -> ergebnis_fsc_prognosen.json. Chance: 10 000 stationary block-bootstrap
paths (block 20) of the daily rows (return, high/close, low/close) of the 5 years before publication,
starting at the last close on or before the date."""
import json, pathlib
import numpy as np, pandas as pd

SEED, N_PFADE = 20261208, 10000
D = pathlib.Path("daten")


def reihe(sym):
    y = pd.read_csv(D / f"yahoo_{sym}.csv", parse_dates=["datum"]).drop_duplicates("datum").set_index("datum")
    return y[["schluss", "hoch", "tief"]].astype(float)


def start_pos(y, datum):
    return int(np.searchsorted(y.index, pd.Timestamp(datum), side="right") - 1)


def pfade(y, i0, i_end, rng):
    """Paths over the real trading days i0..i_end; row 0 = real starting close."""
    tage = 5 * 365 if (y.index.day_of_week >= 5).any() else 5 * 252   # bitcoin also trades at weekends
    hist = y.iloc[max(0, i0 - tage):i0 + 1]
    r = np.diff(np.log(hist["schluss"].values)); hi = np.log(hist["hoch"] / hist["schluss"]).values[1:]
    lo = np.log(hist["tief"] / hist["schluss"]).values[1:]
    n = i_end - i0; m = len(r); c0 = y["schluss"].iloc[i0]
    idx = np.empty((N_PFADE, n), int); cur = rng.integers(m, size=N_PFADE)
    for k in range(n):
        idx[:, k] = cur
        neu = rng.random(N_PFADE) < 1 / 20
        cur = np.where(neu, rng.integers(m, size=N_PFADE), (cur + 1) % m)
    C = c0 * np.exp(np.cumsum(r[idx], axis=1))
    H = C * np.exp(np.maximum(hi[idx], 0)); L = C * np.exp(np.minimum(lo[idx], 0))
    C = np.column_stack([np.full(N_PFADE, c0), C])
    H = np.column_stack([np.full(N_PFADE, y["hoch"].iloc[i0]), H]); L = np.column_stack([np.full(N_PFADE, y["tief"].iloc[i0]), L])
    return C, H, L


def bewerte(y, pub, ende, regeln, rng, vorlauf=None):
    """regeln: dict name -> f(dates, C, H, L) -> bool array per path (row). dates: index i0..ende.
    vorlauf: real data from this date up to pub are put in front (for rules that use known earlier values)."""
    i0 = start_pos(y, pub); i_end = start_pos(y, ende)
    dat = y.index[i0:i_end + 1]
    echt = y.iloc[i0:i_end + 1]
    C, H, L = pfade(y, i0, i_end, rng)
    if vorlauf is not None:
        iv = start_pos(y, vorlauf); v = y.iloc[iv:i0]
        dat = y.index[iv:i_end + 1]
        C = np.column_stack([np.tile(v["schluss"].values, (N_PFADE, 1)), C])
        H = np.column_stack([np.tile(v["hoch"].values, (N_PFADE, 1)), H]); L = np.column_stack([np.tile(v["tief"].values, (N_PFADE, 1)), L])
        echt = y.iloc[iv:i_end + 1]
    E = dict(start=str(y.index[i0].date()), startkurs=float(y["schluss"].iloc[i0]), ende=str(dat[-1].date()))
    for name, f in regeln.items():
        treffer = bool(f(dat, echt["schluss"].values[None], echt["hoch"].values[None], echt["tief"].values[None])[0])
        E[name] = dict(treffer=treffer, zufall=float(np.mean(f(dat, C, H, L))))
    return E


def zw(dat, a, b):
    return (dat >= pd.Timestamp(a)) & (dat <= pd.Timestamp(b))


def arg_in(dat, C, von, bis, fn, a, b):
    m = zw(dat, von, bis); sub = dat[m]; j = fn(C[:, m], axis=1)
    return zw(sub[j], a, b)


def lokal_in(dat, C, a, b, tief=True, fenster=30):
    """A local extreme (extreme over +-fenster calendar days) lies in [a, b]."""
    m = zw(dat, a, b); out = np.zeros(C.shape[0], bool); t = dat.values
    for j in np.where(m)[0]:
        w = (t >= t[j] - np.timedelta64(fenster, "D")) & (t <= t[j] + np.timedelta64(fenster, "D"))
        ext = C[:, w].min(axis=1) if tief else C[:, w].max(axis=1)
        out |= C[:, j] == ext
    return out


def wert(dat, C, d):
    return C[:, int(np.searchsorted(dat, pd.Timestamp(d), side="right") - 1)]


def teil_b(rng):
    sp, btc = reihe("GSPC"), reihe("BTCUSD"); E = {}
    E["1"] = bewerte(btc, "2022-02-14", "2022-08-31", {
        "streng": lambda d, C, H, L: arg_in(d, C, "2022-02-14", "2022-08-31", np.argmin, "2022-02-14", "2022-03-31") & (C[:, -1] > C[:, 0]),
        "wohlwollend": lambda d, C, H, L: C[:, -1] > C[:, 0]}, rng)
    E["3"] = bewerte(btc, "2023-01-31", "2023-08-31", {
        "streng": lambda d, C, H, L: arg_in(d, C, "2023-02-01", "2023-08-31", np.argmin, "2023-04-01", "2023-05-31"),
        "wohlwollend": lambda d, C, H, L: lokal_in(d, C, "2023-04-01", "2023-05-31", tief=True)}, rng)
    E["4"] = bewerte(sp, "2023-02-27", "2023-08-31", {
        "streng": lambda d, C, H, L: C[:, -1] < C[:, 0],
        "wohlwollend": lambda d, C, H, L: wert(d, C, "2023-05-31") < wert(d, C, "2023-03-31")}, rng)
    E["5"] = bewerte(sp, "2024-03-25", "2025-03-31", {
        "streng": lambda d, C, H, L: (C.max(axis=1) >= 5141) & (C.max(axis=1) <= 5459),
        "wohlwollend": lambda d, C, H, L: C.max(axis=1) >= 5300}, rng)
    E["8"] = bewerte(btc, "2025-01-22", "2025-12-31", {
        "streng": lambda d, C, H, L: arg_in(d, C, "2025-02-01", "2025-12-31", np.argmax, "2025-05-01", "2025-06-30"),
        "wohlwollend": lambda d, C, H, L: lokal_in(d, C, "2025-05-01", "2025-06-30", tief=False)}, rng)
    ath = float(btc["schluss"][:pd.Timestamp("2026-01-22")].max())
    E["9"] = bewerte(btc, "2026-01-23", "2026-12-08", {
        "streng_zwischenstand": lambda d, C, H, L: C[:, 1:].max(axis=1) <= ath}, rng)
    E["9"]["allzeithoch_vorher"] = ath
    E["2"] = bewerte(sp, "2022-10-17", "2022-11-30", {
        "streng": lambda d, C, H, L: C[:, zw(d, "2022-10-21", "2022-11-30")].min(axis=1) <= 0.90 * wert(d, C, "2022-10-21"),
        "wohlwollend": lambda d, C, H, L: C[:, zw(d, "2022-10-21", "2022-11-30")].min(axis=1) <= 0.95 * wert(d, C, "2022-10-21")}, rng)

    def dd(X, Y):
        return np.max(1 - Y / np.maximum.accumulate(X, axis=1), axis=1)
    E["10"] = bewerte(sp, "2025-01-11", "2025-09-30", {
        "streng": lambda d, C, H, L: dd(C, C) >= 0.20,
        "wohlwollend": lambda d, C, H, L: dd(H, L) >= 0.20}, rng)
    E["11"] = bewerte(btc, "2025-01-22", "2025-12-31", {
        "streng": lambda d, C, H, L: arg_in(d, C, "2025-01-01", "2025-12-31", np.argmax, "2025-01-22", "2025-05-31"),
        "wohlwollend": lambda d, C, H, L: arg_in(d, C, "2025-01-22", "2025-07-31", np.argmax, "2025-01-22", "2025-05-31")},
        rng, vorlauf="2025-01-01")
    E["17"] = bewerte(sp, "2025-01-22", "2025-02-28", {
        "wohlwollend_bis_0702": lambda d, C, H, L: arg_in(d, C, "2025-01-06", "2025-02-07", np.argmax, "2025-01-20", "2025-01-24"),
        "wohlwollend_bis_2802": lambda d, C, H, L: arg_in(d, C, "2025-01-06", "2025-02-28", np.argmax, "2025-01-20", "2025-01-24")},
        rng, vorlauf="2025-01-06")
    E["17"]["streng"] = "nicht bewertbar (bedingtes Szenario)"
    return E


def regeln():
    m = pd.read_csv(D / "markt_tag.csv", parse_dates=["datum"]).set_index("datum")
    lvl = np.exp(np.log1p(m["rendite"]).cumsum()); E = {}

    def k(d):
        return lvl.iloc[int(np.searchsorted(lvl.index, pd.Timestamp(d), side="right") - 1)]
    # 13: long 26 Oct to 16 Jan
    r = {y: k(f"{y + 1}-01-16") / k(f"{y}-10-26") - 1 for y in range(1960, 2026)}
    ein = [r[y] > 0 for y in range(1960, 2023)]
    n_tage = int(np.mean([((lvl.index > pd.Timestamp(f"{y}-10-26")) & (lvl.index <= pd.Timestamp(f"{y+1}-01-16"))).sum() for y in range(1960, 2023)]))
    sub = lvl[(lvl.index >= "1960-01-01") & (lvl.index <= "2023-12-31")].values
    alle = sub[n_tage:] / sub[:-n_tage] - 1
    E["13"] = dict(trefferquote_1960_2022=float(np.mean(ein)), n=len(ein), handelstage=n_tage,
                   basis_alle_strecken_steigend=float(np.mean(alle > 0)),
                   nachprobe={f"{y}/{y + 1}": float(r[y]) for y in (2024, 2025)},
                   info_2023_24_innerhalb=float(r[2023]))
    # 14: years with two successive monthly closes above the January high
    mon = lvl.resample("ME").last(); res = {}
    for y in range(1927, 2026):
        jh = lvl[f"{y}-01"].max(); mm = mon[f"{y}-02":f"{y}-11"]
        ueber = (mm > jh).values; ausl = None
        for i in range(1, len(ueber)):
            if ueber[i] and ueber[i - 1]:
                ausl = mm.index[i]; break
        if ausl is not None:
            res[y] = float(lvl[:f"{y}-12-31"].iloc[-1] / lvl[:ausl].iloc[-1] - 1)
    fuenf = {y: res.get(y) for y in range(1935, 2026, 10)}
    E["14"] = dict(jahre_auf_5=fuenf,
                   jahre_auf_5_ausgeloest_positiv=f"{sum(1 for v in fuenf.values() if v is not None and v > 0)} von {sum(1 for v in fuenf.values() if v is not None)} (1935–2015 innerhalb, 2025 Nachprobe)",
                   alle_jahre_ausgeloest=len(res), alle_jahre_positiv=float(np.mean([v > 0 for v in res.values()])),
                   alle_jahre_ohne_5_positiv=float(np.mean([v > 0 for y, v in res.items() if y % 10 != 5])),
                   ersatz="S&P-Gesamtmarkt (French, mit Dividenden) statt Dow")
    return E


def main():
    rng = np.random.default_rng(SEED)
    E = dict(teil_b=teil_b(rng), regelpruefungen=regeln(),
             _meta=dict(seed=SEED, pfade=N_PFADE, hinweis="nicht blind, nachträglich; Stichprobe 18 von 170 Videos"))
    pathlib.Path("ergebnis_fsc_prognosen.json").write_text(json.dumps(E, indent=1, ensure_ascii=False, default=float))
    for k, v in E["teil_b"].items():
        print(k, {a: b for a, b in v.items() if isinstance(b, dict)})
    print(json.dumps(E["regelpruefungen"], ensure_ascii=False, default=float))


if __name__ == "__main__":
    main()
