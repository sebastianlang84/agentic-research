"""Neubewertung Pilot Stufe 2 (2026-12-06): geschärfte Trefferregel, Fallzahl neu.

Methode wie plan-stufe3.md Abschnitt 3: SD der Fallunterschiede (Mittel je Fall und Arm),
mindestens sqrt(0,2² + 2·0,25²/3); n = ((z_{1-α/2} + z_{0,8}) · SD / δ)² + 2, δ = 0,2.
"""
import json
import math
import statistics
from pathlib import Path
from statistics import NormalDist

HIER = Path(__file__).parent
BEW = HIER / "bewertung/2026-12-02-s2"
SCHLUESSEL = json.loads((HIER / "schluessel-2026-12-02-s2.json").read_text())
WERT = {"treffer": 1.0, "halb": 0.5, "nein": 0.0}
ARME = ["opus-selbst-selbst", "fable-frisch-gezielt", "opus-frisch-gezielt", "gpt-frisch-gezielt"]
VERGLEICHE = [("opus-selbst-selbst", "opus-frisch-gezielt"), ("fable-frisch-gezielt", "opus-frisch-gezielt"),
              ("fable-frisch-gezielt", "opus-selbst-selbst"), ("gpt-frisch-gezielt", "opus-frisch-gezielt")]
SD_MIN = math.sqrt(0.2 ** 2 + 2 * 0.25 ** 2 / 3)


def urteile(version: str, bewerter: str) -> dict:
    """{fall: {arm: [r1, r2, r3]}} aus score-Dateien."""
    tab: dict = {}
    for kurz, voll in SCHLUESSEL.items():
        fall, ident = kurz.split("/")
        _, arm_r = voll.split("/")
        arm, r = arm_r.rsplit("-r", 1)
        datei = BEW / fall / ident / (f"score-v2-{bewerter}.json" if version == "v2" else f"score-{bewerter}.json")
        daten = json.loads(datei.read_text())
        u = daten["urteil"] if version == "v2" else daten["gepflanzt"][fall]
        tab.setdefault(fall, {}).setdefault(arm, [None] * 3)[int(r) - 1] = WERT[u]
    return tab


def mittel(tabs: list) -> dict:
    return {f: {a: [statistics.mean(t[f][a][i] for t in tabs) for i in range(3)] for a in ARME} for f in tabs[0]}


def n_bedarf(sd: float, alpha: float) -> int:
    z = NormalDist().inv_cdf(1 - alpha / 2) + NormalDist().inv_cdf(0.8)
    return math.ceil((z * sd / 0.2) ** 2 + 2)


def auswerten(name: str, tab: dict) -> None:
    print(f"\n## {name}")
    print("Treffer je 12:", {a: sum(sum(tab[f][a]) for f in tab) for a in ARME})
    for f in sorted(tab):
        print(" ", f, {a.split("-")[0] + "-" + a.split("-")[1]: tab[f][a] for a in ARME})
    for a, b in VERGLEICHE:
        d = [statistics.mean(tab[f][a]) - statistics.mean(tab[f][b]) for f in sorted(tab)]
        sd_roh = statistics.stdev(d)
        sd = max(sd_roh, SD_MIN)
        print(f"  {a[:11]} − {b[:11]}: Mittel {statistics.mean(d):+.2f}, SD {sd_roh:.2f} (angesetzt {sd:.2f}),"
              f" n α5% {n_bedarf(sd, .05)}, α2,5% {n_bedarf(sd, .025)}, α1,25% {n_bedarf(sd, .0125)}")


def main() -> None:
    alt = urteile("v1", "opus")
    o, s = urteile("v2", "opus"), urteile("v2", "sonnet")
    einig = sum(o[f][a][i] == s[f][a][i] for f in o for a in ARME for i in range(3))
    print(f"Übereinstimmung v2 opus/sonnet: {einig}/48")
    for f in sorted(o):
        for a in ARME:
            for i in range(3):
                if o[f][a][i] != s[f][a][i] or o[f][a][i] != alt[f][a][i]:
                    print(f"  {f} {a} r{i+1}: alt {alt[f][a][i]}, opus {o[f][a][i]}, sonnet {s[f][a][i]}")
    auswerten("alt (Opus-Bewerter, alte Regel)", alt)
    auswerten("neu Opus-Bewerter", o)
    auswerten("neu Sonnet-Bewerter", s)
    auswerten("neu Mittel beider Bewerter", mittel([o, s]))


if __name__ == "__main__":
    main()
