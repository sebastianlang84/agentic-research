"""Window length: does the strongest cycle of the scanner depend on the width of the window?
Rules fixed before this run, which came after the results of Study 3 (exploratory):
- Windows L = 250, 750, 2000, 7500 trading days (about 1, 3, 8, 30 years), periods 10 ... L/6,
  HP cut-off period 2*(L//6), averaged spectrum as in the scanner (windows with the same end).
- Ends: last trading day of each year 1960-2025.
- Per window: strongest candidate (rank by strength, as in the forecast) and candidate with the largest amplitude.
- Stability: share of successive ends (one year apart) whose period stays within +-10%.
- Comparison: the same measures on 20 block-bootstrap paths of the S&P returns (seed of the study).
Call from the study folder: python3 scripts/fsc_fenster.py -> paper/fig_fenster.json"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np
import fsc_scanner as S
import fsc_test as F

LAENGEN = (250, 750, 2000, 7500)
N_PFADE = 20
_HP = S.hp_trend


def setze(L):
    S.L = L; S.P_MAX = L // 6; S.PC = 2 * S.P_MAX
    S.LAM = 1.0 / (4 * (1 - np.cos(2 * np.pi / S.PC)) ** 2)
    S.PERIODEN = np.arange(S.P_MIN, S.P_MAX + 1); S._BASIS.clear()
    S.hp_trend = lambda y, lam=None: _HP(y, S.LAM)


def oben(x, T):
    k, _ = S.scan(x[T - S.L:T])
    if not k:
        return None, None, None
    amp = max(k, key=lambda c: c["amp"])
    return k[0]["P"], amp["P"], k[0]["p"] < 0.51


def stabil(ps):
    paare = [(a, b) for a, b in zip(ps, ps[1:]) if a and b]
    return float(np.mean([abs(a - b) <= 0.1 * a for a, b in paare]))


def main():
    idx, x, _ = F.lade()["SP"]
    jahre = range(1960, 2026)
    enden = [int(np.where(idx.year == j)[0][-1]) + 1 for j in jahre]
    rng = np.random.default_rng(F.SEED)
    pfade = [F.bootstrap_pfad(x, rng) for _ in range(N_PFADE)]
    out = dict(jahre=list(jahre), laengen={})
    for L in LAENGEN:
        setze(L)
        sp = [oben(x, T) for T in enden]
        zf = [[oben(p, T) for T in enden] for p in pfade]
        e = dict(P_max=S.P_MAX,
                 sp_stark=[s[0] for s in sp], sp_amp=[s[1] for s in sp], sp_echt=[bool(s[2]) for s in sp],
                 zufall0_stark=[s[0] for s in zf[0]],
                 stab_sp_stark=stabil([s[0] for s in sp]), stab_sp_amp=stabil([s[1] for s in sp]),
                 stab_zf_stark=float(np.mean([stabil([s[0] for s in z]) for z in zf])),
                 stab_zf_amp=float(np.mean([stabil([s[1] for s in z]) for z in zf])),
                 stab_zf_amp_q95=float(np.quantile([stabil([s[1] for s in z]) for z in zf], 0.95)),
                 sp_amp_median=float(np.median([s[1] for s in sp if s[1]])),
                 stab_zf_stark_q95=float(np.quantile([stabil([s[0] for s in z]) for z in zf], 0.95)),
                 anteil_echt_sp=float(np.mean([s[2] for s in sp])))
        out["laengen"][str(L)] = e
        print(L, "P bis", S.P_MAX, "| stabil stark S&P %.2f Zufall %.2f (95%% %.2f) | amp S&P %.2f Zufall %.2f (95%% %.2f, Median-P S&P %.0f) | FSC-echt %.2f"
              % (e["stab_sp_stark"], e["stab_zf_stark"], e["stab_zf_stark_q95"], e["stab_sp_amp"], e["stab_zf_amp"], e["stab_zf_amp_q95"], e["sp_amp_median"], e["anteil_echt_sp"]),
              "| Perioden S&P", sorted(set(e["sp_stark"]))[:12], flush=True)
    # same end, different windows: strongest cycle 2025
    print("Ende 2025, stärkster Zyklus je Fenster:", {L: out["laengen"][str(L)]["sp_stark"][-1] for L in LAENGEN})
    (pathlib.Path("paper") / "fig_fenster.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main()
