"""H8 test with the FOMC dates shifted by 5-15 trading days, each shift on its own.
Call from the study folder."""
import sys; sys.path.insert(0, "scripts")
import numpy as np, pandas as pd
import kalender_test as K
D = K.lade(); rng = np.random.default_rng(1)
rn = K.zeit(D["r"], "2012-01-01", K.ENDE_MARKT); pos = np.where(rn.index.isin(pd.DatetimeIndex(D["fomc"])))[0]
for o in list(range(-15, -4)) + list(range(5, 16)):
    sh = pos + o; sh = sh[(sh >= 0) & (sh < len(rn))]
    t = K.ereignis_test(rn, rn.index[sh], rng, +1, 2000)
    print(o, round(t["t"], 2), round(t["p"], 3))
fa = []
for _ in range(200):
    sh = pos + rng.choice([-1, 1], len(pos)) * rng.integers(5, 16, len(pos)); sh = sh[(sh >= 0) & (sh < len(rn))]
    fa.append(K.ereignis_test(rn, rn.index[np.unique(sh)], rng, +1, 1000)["p"] < .05)
print("je Ereignis eigener Versatz: Fehlalarm", np.mean(fa))
