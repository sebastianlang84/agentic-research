"""Fable frisch gegen Opus frisch auf Fable-neutralen Fällen (Stufe 3, Auswertung Punkt 1–2).

Fable-neutral: brauchbar, `pruefer_familie` ohne fable und ohne opus. Je Fall Mittel über 3 Läufe
(Hauptbewerter Opus, 1 / 0,5 / 0). Spielraum: nicht alle 6 frischen Läufe treffen voll und nicht keiner.
Gepaarter t-Test (zweiseitig) und TOST ±0,2 (90-%-Intervall) über die Fälle mit Spielraum.
"""
import glob, json, math
from pathlib import Path
from statistics import mean, stdev
from statistics import NormalDist


def _betacf(a, b, x):
    # Kettenbruch der regularisierten unvollständigen Betafunktion (Numerical Recipes)
    qab, qap, qam, c, d = a + b, a + 1, a - 1, 1.0, 1 - (a + b) * x / (a + 1)
    d = 1 / (d if abs(d) > 1e-30 else 1e-30); h = d
    for m in range(1, 300):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1 + aa * d; d = 1 / (d if abs(d) > 1e-30 else 1e-30)
            c = 1 + aa / c; c = c if abs(c) > 1e-30 else 1e-30
            h *= d * c
    return h


def t_sf(t, df):
    # P(T > t) für t >= 0
    x = df / (df + t * t)
    bt = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2) - math.lgamma(0.5) + df / 2 * math.log(x) + 0.5 * math.log(1 - x))
    ib = bt * _betacf(df / 2, 0.5, x) / (df / 2) if x < (df / 2 + 1) / (df / 2 + 2.5) else 1 - bt * _betacf(0.5, df / 2, 1 - x) / 0.5
    return ib / 2


def t_ppf(q, df):
    lo, hi = 0.0, 50.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if 1 - t_sf(mid, df) < q else (lo, mid)
    return (lo + hi) / 2

HERE = Path(__file__).resolve().parent
W = {"treffer": 1.0, "halb": 0.5, "nein": 0.0}
L = HERE / "laeufe/2026-12-06-s3"


def arm(fall, a):
    s = [W[json.loads(Path(p).read_text())["urteil"]] for p in glob.glob(str(L / fall / f"{a}-frisch-gezielt-r*/score-opus.json"))]
    return s if len(s) == 3 else None


def main():
    faelle = []
    for d in sorted((HERE / "faelle3").glob("s3-*")):
        p = d / "grundwahrheit.json"
        if not p.exists(): continue
        g = json.loads(p.read_text()); fam = str(g.get("pruefer_familie")).lower()
        if g.get("verworfen") or "fable" in fam or "opus" in fam: continue
        o, f = arm(d.name, "opus"), arm(d.name, "fable")
        if o and f: faelle.append((d.name, o, f, str(g.get("fundweg"))))
    sp = [x for x in faelle if 0 < sum(x[1] + x[2]) < 6]
    print(f"Fable-neutrale Fälle mit 6 Läufen: {len(faelle)}, davon mit Spielraum: {len(sp)}")
    for n, o, f, w in faelle:
        print(f"  {n:7} {w:8} opus {mean(o):.2f}  fable {mean(f):.2f}{'  (Spielraum)' if (n, o, f, w) in sp else ''}")
    if len(sp) < 3:
        print("zu wenige Fälle mit Spielraum für einen Test"); return
    dif = [mean(f) - mean(o) for _, o, f, _ in sp]
    m, sd, n = mean(dif), stdev(dif), len(dif)
    se = sd / math.sqrt(n) if sd > 0 else 1e-9
    t = m / se; p = 2 * t_sf(abs(t), n - 1)
    q = t_ppf(0.95, n - 1); lo, hi = m - q * se, m + q * se
    print(f"Fable − Opus frisch: Mittel {m:+.3f}, SD {sd:.3f}, n {n}, t {t:.2f}, p {p:.4f}, 90-%-Intervall [{lo:+.3f}, {hi:+.3f}]")
    urteil = "Unterschied" if p < 0.05 else ("gleichwertig" if -0.2 < lo and hi < 0.2 else "unentschieden")
    print(f"Urteil (Plan Punkt 2, ohne Holm, da der zweite Kernvergleich nicht lief): {urteil}")
    bedarf = ((NormalDist().inv_cdf(0.975) + NormalDist().inv_cdf(0.8)) * max(sd, 0.286) / 0.2) ** 2 + 2
    print(f"Bedarf mit gemessener SD (α 5 %, Power 80 %, Effekt 0,2): {math.ceil(bedarf)} Fälle mit Spielraum")


if __name__ == "__main__":
    main()
