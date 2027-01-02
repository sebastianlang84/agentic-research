"""Calibration of the H8 test on random days of the same year (run before the real test).
Call from the study folder."""
import sys; sys.path.insert(0, "scripts")
import numpy as np, pandas as pd
import kalender_test as K
D = K.lade(); rng = np.random.default_rng(2)
rn = K.zeit(D["r"], "2012-01-01", K.ENDE_MARKT)
fomc = pd.DatetimeIndex(D["fomc"]); fomc = fomc[(fomc >= rn.index[0]) & (fomc <= rn.index[-1])]
jahr = rn.index.year.values
for name, versatz in (("zufällige Tage je Jahr", None), ("Versatz 21–29 Tage (zwischen Sitzungen)", (21, 30))):
    fa = []
    for _ in range(400):
        if versatz is None:
            pe = np.concatenate([rng.choice(np.where(jahr == y)[0], (fomc.year == y).sum(), replace=False) for y in np.unique(fomc.year)])
        else:
            pos = np.where(rn.index.isin(fomc))[0]; pe = pos + rng.integers(*versatz, len(pos)); pe = pe[pe < len(rn)]
        fa.append(K.ereignis_test(rn, rn.index[np.unique(pe)], rng, +1, 1000)["p"])
    fa = np.array(fa); print(name, "p<0,05:", np.mean(fa < .05), "p<0,10:", np.mean(fa < .1))
