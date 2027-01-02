"""Data for the method figures: spectrum of the S&P against a random path, decomposition into waves.
Window: the last S&P window whose 63-day outcome is known (fixed rule, no selection).
Random path: first block-bootstrap path with the seed of the study.
Call from the study folder: python3 scripts/fsc_bilder.py -> paper/fig_verfahren.json"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
import fsc_scanner as S
import fsc_test as F

H, ZEIGEN = 63, 500


def fenster(x, T):
    w = x[T - S.L:T]
    k, r = S.scan(w)
    amp = S.spektrum(w)
    return w, k, r, amp


def kandidaten(k):
    return [dict(P=c["P"], amp=c["amp"], p=c["p"], rang=i + 1) for i, c in enumerate(k)]


def main():
    idx, x, _ = F.lade()["SP"]
    T = len(x) - H
    w, k, r, amp = fenster(x, T)
    rng = np.random.default_rng(F.SEED)
    xz = F.bootstrap_pfad(x, rng)
    _, kz, _, ampz = fenster(xz, T)
    # Decomposition: three strongest candidates, sine fit as in the forecast
    t_alt = np.arange(S.L - ZEIGEN, S.L); t_neu = np.arange(S.L - 1, S.L + H)
    wellen, summe_alt, summe_neu = [], np.zeros(ZEIGEN), np.zeros(H + 1)
    for c in k[:3]:
        a, b, _ = S.sinus_anpassung(r, c["P"]); om = 2 * np.pi / c["P"]
        f = lambda t: a * np.cos(om * t) + b * np.sin(om * t)
        wellen.append(dict(P=c["P"], p=c["p"], alt=f(t_alt).tolist(), neu=f(t_neu).tolist()))
        summe_alt += f(t_alt); summe_neu += f(t_neu)
    drift = (w[-1] - w[0]) / (S.L - 1)
    w1 = np.array(wellen[0]["neu"])               # main forecast: strongest wave only
    proj = (w[-1] + drift * np.arange(H + 1) + (w1 - w1[0])).tolist()
    komposit = int(np.sign(drift * H + summe_neu[-1] - summe_neu[0]))
    out = dict(
        ende=str(idx[T - 1].date()), ende_plus=str(idx[T - 1 + H].date()), H=H,
        perioden=S.PERIODEN.tolist(),
        sp=dict(amp=amp.tolist(), kand=kandidaten(k)),
        zufall=dict(amp=ampz.tolist(), kand=kandidaten(kz)),
        zerlegung=dict(r=r[-ZEIGEN:].tolist(), wellen=wellen, summe=summe_alt.tolist(),
                       kurs=x[T - ZEIGEN:T + H].tolist(), projektion=proj, drift=drift,
                       richtung_prognose=int(np.sign(proj[-1] - proj[0])), richtung_komposit=komposit,
                       richtung_ist=int(np.sign(x[T - 1 + H] - x[T - 1])),
                       richtung_rueckblick=int(np.sign(drift))))
    (pathlib.Path("paper") / "fig_verfahren.json").write_text(json.dumps(out))
    for n in ("sp", "zufall"):
        kk = out[n]["kand"]
        print(n, len(kk), "Kandidaten,", sum(c["p"] < .51 for c in kk), "FSC-echt,", sum(c["p"] < .05 for c in kk), "p<0.05; Top3",
              [(c["P"], round(c["p"], 2)) for c in kk[:3]])
    z = out["zerlegung"]; print("Ende", out["ende"], "Prognose", z["richtung_prognose"], "Komposit", z["richtung_komposit"], "Ist", z["richtung_ist"], "Rückblick", z["richtung_rueckblick"])


if __name__ == "__main__":
    main()
