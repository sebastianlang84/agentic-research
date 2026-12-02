#!/usr/bin/env python3
"""Auswertung eines Lauftags: Trefferquote, Fehlbefunde, Tokens, Streuung, Hochrechnung.

    auswertung.py <datum>   -> schreibt ergebnis-<datum>.json und druckt Tabellen (Markdown)

Tokens: "nominal" = alle Eingabetokens (ungecacht + Cache-Schreiben + Cache-Lesen) + Ausgabe; das ist
die Größe, die ein Lauf dem Modell zeigt. "kosten_usd" = Listenpreis laut CLI (berücksichtigt Cache).
"""
import json, sys, itertools, statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
GEPFLANZT = {"A-nightshift": ["A1"], "B-macrolens": ["B1", "B2"], "C-brain": ["C1"]}
WERT = {"treffer": 1.0, "halb": 0.5, "nein": 0.0}
BEWERTER, ZWEIT = "opus", "sonnet"   # Hauptbewertung, zweite unabhängige Bewertung (Übereinstimmung)


def faelle_fuer(datum):
    """Stufe 1: künstliche Pflanzungen je Fall; Stufe 2: je Fall ein natürlicher Fehler mit der Fall-Id."""
    global GEPFLANZT
    if datum.endswith("-s2"):
        GEPFLANZT = {f: [f] for f in ("md-02", "md-03", "md-05", "md-06")}


def lade(datum):
    rows = []
    for d in sorted((HERE / "laeufe" / datum).glob("*/*")):
        fall = d.parent.name
        modell, kontext, frage, r = d.name.split("-")
        u = json.loads((d / "usage.json").read_text()) if (d / "usage.json").exists() else {}
        us = u.get("usage") or {}
        ein = sum(us.get(k, 0) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        s = json.loads((d / f"score-{BEWERTER}.json").read_text()) if (d / f"score-{BEWERTER}.json").exists() else None
        s2 = json.loads((d / f"score-{ZWEIT}.json").read_text()) if (d / f"score-{ZWEIT}.json").exists() else None
        rows.append(dict(fall=fall, modell=modell, kontext=kontext, frage=frage, wdh=r, ein=ein,
                         aus=us.get("output_tokens", 0) or 0, usd=u.get("total_cost_usd") or 0, score=s,
                         rc=(d / "rc").read_text().strip() if (d / "rc").exists() else "?", score2=s2))
    return rows


def kennzahlen(rs):
    rs = [r for r in rs if r["score"] and not r["score"].get("fehlgeschlagen")]
    if not rs:
        return None
    treffer = sum(WERT[r["score"]["gepflanzt"].get(b, "nein")] for r in rs for b in GEPFLANZT[r["fall"]])
    moeglich = sum(len(GEPFLANZT[r["fall"]]) for r in rs)
    andere = [a for r in rs for a in r["score"].get("andere", [])]
    tok = sum(r["ein"] + r["aus"] for r in rs)
    return dict(laeufe=len(rs), trefferquote=treffer / moeglich, treffer=treffer, moeglich=moeglich,
                echt=sum(a["urteil"] == "echt" for a in andere), strittig=sum(a["urteil"] == "strittig" for a in andere),
                falsch=sum(a["urteil"] == "falsch" for a in andere),
                tok_je_lauf=tok / len(rs), usd=sum(r["usd"] for r in rs), treffer_je_100k=treffer / tok * 1e5,
                # Zweiter Bewerter: dieselben Zählungen der weiteren Befunde, zum Vergleich (Planregel 4).
                zweit={u: sum(a["urteil"] == u for r in rs if r["score2"] for a in r["score2"].get("andere", []))
                       for u in ("echt", "strittig", "falsch")})


def main(datum):
    faelle_fuer(datum)
    rows = lade(datum)
    zellen = {}
    for k, g in itertools.groupby(sorted(rows, key=lambda r: (r["modell"], r["kontext"], r["frage"])),
                                  key=lambda r: (r["modell"], r["kontext"], r["frage"])):
        g = list(g)
        kz = kennzahlen(g)
        # Streuung: je Fall Trefferanteil r1 vs r2, mittlere absolute Differenz
        diffs = []
        for fall in GEPFLANZT:
            pr = {r["wdh"]: r for r in g if r["fall"] == fall and r["score"]}
            if "r1" in pr and "r2" in pr:
                q = [sum(WERT[pr[w]["score"]["gepflanzt"].get(b, "nein")] for b in GEPFLANZT[fall]) / len(GEPFLANZT[fall]) for w in ("r1", "r2")]
                diffs.append(abs(q[0] - q[1]))
        if kz:
            kz["streuung_r1_r2"] = statistics.mean(diffs) if diffs else None
        zellen["-".join(k)] = kz
    # Haupteffekte: Mittel über die jeweils anderen Größen
    eff = {}
    for name, idx, a, b in (("kontext", 1, "frisch", "autor"), ("frage", 2, "gezielt", "allgemein"), ("modell", 0, "fable", "opus")):
        qa = [v["trefferquote"] for k, v in zellen.items() if v and k.split("-")[idx] == a]
        qb = [v["trefferquote"] for k, v in zellen.items() if v and k.split("-")[idx] == b]
        if qa and qb:
            eff[f"{name}: {a} − {b}"] = statistics.mean(qa) - statistics.mean(qb)
    streu = [v["streuung_r1_r2"] for v in zellen.values() if v and v["streuung_r1_r2"] is not None]
    out = dict(datum=datum, zellen=zellen, haupteffekte=eff,
               streuung_mittel=statistics.mean(streu) if streu else None,
               summe_usd=sum(r["usd"] for r in rows), summe_tok=sum(r["ein"] + r["aus"] for r in rows),
               laeufe=len(rows), fehlerhafte_rc=[(r["fall"], r["modell"], r["kontext"], r["frage"], r["wdh"], r["rc"]) for r in rows if r["rc"] != "0"])
    # Je Pflanzung und Zelle: Trefferpunkte über die Wiederholungen (Stufe-1-Hauptausgabe) und Spielraum.
    zn = sorted({f"{r['modell']}-{r['kontext']}-{r['frage']}" for r in rows})
    pflanz = {}
    for fall, ids in GEPFLANZT.items():
        for b in ids:
            pflanz[b] = {}
            for z in zn:
                rs = [r for r in rows if r["fall"] == fall and f"{r['modell']}-{r['kontext']}-{r['frage']}" == z
                      and r["score"] and not r["score"].get("fehlgeschlagen")]
                pflanz[b][z] = [WERT[r["score"]["gepflanzt"].get(b, "nein")] for r in rs]
            alle = [v for vs in pflanz[b].values() for v in vs]
            pflanz[b]["_spielraum"] = bool(alle) and 0 < sum(alle) < len(alle)
    out["je_pflanzung"] = pflanz
    paare = [(r["score"]["gepflanzt"].get(b), r["score2"]["gepflanzt"].get(b)) for r in rows
             if r["score"] and r["score2"] for b in GEPFLANZT[r["fall"]]]
    out["uebereinstimmung_bewerter"] = (sum(a == b for a, b in paare) / len(paare), len(paare)) if paare else None
    (HERE / f"ergebnis-{datum}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print("| Pflanzung | " + " | ".join(zn) + " | Spielraum |")
    print("|---|" + "---|" * (len(zn) + 1))
    for b, d in pflanz.items():
        print(f"| {b} | " + " | ".join(f"{sum(d[z]):g}/{len(d[z])}" for z in zn) + f" | {'ja' if d['_spielraum'] else 'nein'} |")
    print(f"\n- Übereinstimmung der Bewerter bei Pflanzungen: {out['uebereinstimmung_bewerter']}\n")
    print("| Zelle | Läufe | Treffer | Quote | Streuung r1/r2 | echt | strittig | falsch | falsch (2. Bewerter) | Tok/Lauf | USD | Treffer/100k Tok |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k, v in zellen.items():
        if v:
            print(f"| {k} | {v['laeufe']} | {v['treffer']:g}/{v['moeglich']} | {v['trefferquote']:.2f} | {v['streuung_r1_r2'] if v['streuung_r1_r2'] is None else round(v['streuung_r1_r2'], 2)} | {v['echt']} | {v['strittig']} | {v['falsch']} | {v['zweit']['falsch']} | {v['tok_je_lauf']:.0f} | {v['usd']:.2f} | {v['treffer_je_100k']:.2f} |")
    print()
    for k, v in eff.items():
        print(f"- {k}: {v:+.2f}")
    print(f"- mittlere Streuung r1/r2 je Zelle und Fall: {out['streuung_mittel']}")
    print(f"- Summe: {out['laeufe']} Läufe, {out['summe_tok']} Tokens, {out['summe_usd']:.2f} USD; rc≠0: {out['fehlerhafte_rc']}")


if __name__ == "__main__":
    main(sys.argv[1])
