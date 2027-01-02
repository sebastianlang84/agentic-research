"""Recalculation after the audit of 2026-12-30 (exploratory, outside the decision rule).
1. How good would the same S&P forecasts be at wrong dates? Mean over all circular shifts.
2. How large is the projected wave against the trend part, and how often does it flip the sign?
3. Forecast 8 in its second reading: bitcoin rises into summer 2025.
Call from the study folder (needs daten/) -> ergebnis_fsc_nachrechnung.json"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
import fsc_scanner as S
from fsc_prognosen import SEED, bewerte, reihe
from fsc_test import lade


def verschiebungen(x, h):
    welle, trend, out = [], [], []
    for T in np.arange(S.L, len(x) - h + 1, h):
        w = x[T - S.L:T]; k, r = S.scan(w, "hp")
        a, b, TT = S.sinus_anpassung(r, k[0]["P"]); om = 2 * np.pi / k[0]["P"]
        welle.append(a * (np.cos(om * (TT + h)) - np.cos(om * TT)) + b * (np.sin(om * (TT + h)) - np.sin(om * TT)))
        trend.append((w[-1] - w[0]) / (S.L - 1) * h)
        out.append(1 if x[T - 1 + h] > x[T - 1] else -1)
    welle, trend, out = map(np.array, (welle, trend, out))
    pred, back = np.where(trend + welle > 0, 1, -1), np.where(trend > 0, 1, -1)
    rueck = np.mean(back == out)
    null = [np.mean(np.roll(pred, s) == out) - rueck for s in range(1, len(pred))]
    return dict(n=len(pred), diff=float(np.mean(pred == out) - rueck), diff_mittel_verschoben=float(np.mean(null)),
                treffer_immer_steigend=float(np.mean(out == 1)), treffer_rueckblick=float(rueck),
                welle_zu_trend_median=float(np.median(np.abs(welle) / np.abs(trend))),
                anteil_vorzeichen_gedreht=float(np.mean(pred != back)))


def main():
    x = lade()["SP"][1]
    E = {f"SP_h{h}": verschiebungen(x, h) for h in (21, 63)}
    rng = np.random.default_rng(SEED)
    E["prognose_8_anstieg_bis_sommer"] = bewerte(reihe("BTCUSD"), "2025-01-22", "2025-08-31", {
        "bis_30_juni": lambda d, C, H, L: C[:, int(np.searchsorted(d, np.datetime64("2025-06-30"), side="right") - 1)] > C[:, 0],
        "bis_31_aug": lambda d, C, H, L: C[:, -1] > C[:, 0]}, rng)
    pathlib.Path("ergebnis_fsc_nachrechnung.json").write_text(json.dumps(E, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(E, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
