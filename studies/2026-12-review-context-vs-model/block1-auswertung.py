"""Stufe 3, Block 1 und Tor 2 (plan-stufe3.md, Schritt 3): nur Streuungen und Spielraum-Anteil.

    block1-auswertung.py <datum-s3>   z. B. 2026-12-06-s3

Liest laeufe/<datum>/<fall>/<arm>-r<n>/score-opus.json (Hauptbewerter) und score-sonnet.json
(Übereinstimmung) sowie usage.json. Gibt keine mittleren Unterschiede zwischen Armen aus (Plan:
Block 1 zeigt nur Streuung und Spielraum; die Unterschiede bleiben bis zum Hauptblock verdeckt).
"""
import json
import math
import statistics as st
import sys
from pathlib import Path
from statistics import NormalDist

HIER = Path(__file__).parent
WERT = {"treffer": 1.0, "halb": 0.5, "nein": 0.0}
ARME = {"opus-selbst-selbst": "selbst", "opus-frisch-gezielt": "opus", "fable-frisch-gezielt": "fable"}
VERGLEICHE = [("selbst", "opus"), ("fable", "opus"), ("fable", "selbst")]
DELTA, POWER, SD_MIN = 0.2, 0.8, math.sqrt(0.2 ** 2 + 2 * 0.25 ** 2 / 3)


def n_bedarf(sd, alpha):
    z = NormalDist().inv_cdf(1 - alpha / 2) + NormalDist().inv_cdf(POWER)
    return math.ceil((z * sd / DELTA) ** 2 + 2)


def main(datum):
    tab, usd, einig, gesamt, fehl = {}, {a: [] for a in ARME.values()}, 0, 0, []
    for d in sorted((HIER / "laeufe" / datum).glob("*/*")):
        arm_r = d.name.rsplit("-r", 1)
        arm = ARME.get(arm_r[0])
        if arm is None:
            continue
        u = json.loads((d / "usage.json").read_text()) if (d / "usage.json").exists() else {}
        usd[arm].append(u.get("total_cost_usd") or 0)
        s1, s2 = d / "score-opus.json", d / "score-sonnet.json"
        if not s1.exists():
            fehl.append(f"{d.parent.name}/{d.name}")
            continue
        a = json.loads(s1.read_text())
        if a.get("fehlgeschlagen"):
            fehl.append(f"{d.parent.name}/{d.name} (fehlgeschlagen)")
            continue
        tab.setdefault(d.parent.name, {}).setdefault(arm, []).append(WERT[a["urteil"]])
        if s2.exists():
            gesamt += 1
            einig += json.loads(s2.read_text())["urteil"] == a["urteil"]
    voll = {f: t for f, t in tab.items() if all(len(t.get(a, [])) == 3 for a in ARME.values())}
    spiel = {f: t for f, t in voll.items() if 0 < sum(sum(v) for v in t.values()) < 9}
    print(f"Fälle vollständig: {len(voll)}, mit Spielraum: {len(spiel)} "
          f"(Anteil {len(spiel) / max(len(voll), 1):.0%}); Bewerter einig {einig}/{gesamt}")
    if fehl:
        print("ohne Bewertung:", ", ".join(fehl))
    print("Kosten je Lauf (USD, Mittel):", {a: round(st.mean(v), 2) for a, v in usd.items() if v},
          "Summe", round(sum(sum(v) for v in usd.values()), 1))
    # Wiederholungsstreuung: SD innerhalb derselben Zelle (Fall × Arm), gepoolt.
    var_r = st.mean(st.variance(v) for t in spiel.values() for v in t.values())
    print(f"Wiederholungs-SD (gepoolt): {math.sqrt(var_r):.2f}")
    anteil = len(spiel) / max(len(voll), 1)
    for a, b in VERGLEICHE:
        d = [st.mean(t[a]) - st.mean(t[b]) for t in spiel.values()]
        sd = st.stdev(d) if len(d) > 1 else float("nan")
        sd_a = max(sd, SD_MIN)
        n = n_bedarf(sd_a, 0.025)
        print(f"  {a} − {b}: SD Fallunterschied {sd:.2f} (angesetzt {sd_a:.2f}); Bedarf mit Spielraum "
              f"α5% {n_bedarf(sd_a, .05)}, α2,5% {n}; laufend ≈ {math.ceil(n / anteil) if anteil else '–'}")


if __name__ == "__main__":
    main(sys.argv[1])
