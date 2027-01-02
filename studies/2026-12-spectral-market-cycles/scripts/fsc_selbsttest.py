"""Self-test of the rebuild on textbook cases (no effect on price data)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, fsc_scanner as S
rng = np.random.default_rng(7); t = np.arange(S.L)
# 1 pure sine on a trend
for P in (40, 120, 250):
    x = 0.0003 * t + 0.05 * np.sin(2 * np.pi * t / P + 1.0)
    k, r = S.scan(x); c = k[0]
    print(f"Sinus P={P}: dominant P={c['P']} p={c['p']:.2e} amp={c['amp']:.4f}")
# 2 white noise: is the Bartels p uniform at a fixed period?
for P in (40, 120, 250):
    ps = [S.bartels(rng.standard_normal(S.L), P)[1] for _ in range(4000)]
    print(f"Rauschen P={P}: Anteil p<0,05 = {np.mean(np.array(ps) < .05):.3f}, p<0,51 = {np.mean(np.array(ps) < .51):.3f}")
# 3 sine + noise
for P, a in ((120, 0.3), (120, 0.1)):
    hit = hit_amp = 0
    for _ in range(200):
        x = a * np.sin(2 * np.pi * t / P + rng.uniform(0, 6.3)) + rng.standard_normal(S.L)
        k, r = S.scan(x, art="linear"); hit += abs(k[0]["P"] - P) <= 0.1 * P and k[0]["p"] < .05
        ka = max(k, key=lambda c: c["amp"]); hit_amp += abs(ka["P"] - P) <= 0.1 * P and ka["p"] < .05
    # White noise has a flat amplitude spectrum; strength = amplitude/period then prefers short
    # periods. This is a property of the FSC ranking, not an error; price series are not white noise.
    print(f"Sinus a={a} + weißes Rauschen: gefunden nach Stärke {hit/200:.2f}, nach Amplitude {hit_amp/200:.2f}")
# 4 direction: pure sine, the forecast over h must be right
P, h = 120, 21; ok = 0
for ph in np.linspace(0, 6.2, 50):
    full = 0.05 * np.sin(2 * np.pi * np.arange(S.L + h) / P + ph)
    k, r = S.scan(full[:S.L]); d, _ = S.prognose(k, r, h)
    ok += d == np.sign(full[S.L - 1 + h] - full[S.L - 1])
print(f"Richtung reiner Sinus: {ok}/50 richtig")
print("lambda", f"{S.LAM:.3e}")
