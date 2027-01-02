#!/usr/bin/env python3
"""Berichte für die blinde Bewertung anonymisieren und Bewertungen zurückführen.

    blind.py export <datum>   -> bewertung/<datum>/<fall>/<id>/out.md, Schlüssel in schluessel-<datum>.json (außerhalb des Bewertungsordners)
    blind.py import <datum>   -> score-<bewerter>.json zurück in laeufe/<datum>/<fall>/<lauf>/
"""
import json, random, shutil, sys
from neutral import neutral
from pathlib import Path

HERE = Path(__file__).resolve().parent


def export(datum):
    src, dst = HERE / "laeufe" / datum, HERE / "bewertung" / datum
    kf = HERE / f"schluessel-{datum}.json"
    key = json.loads(kf.read_text()) if kf.exists() else {}
    schon = set(key.values())
    for out in sorted(src.glob("*/*/out.md")):
        lauf = f"{out.parent.parent.name}/{out.parent.name}"
        if lauf in schon or not out.read_text().strip():
            continue
        bid = f"{random.randrange(16**6):06x}"
        ziel = dst / out.parent.parent.name / bid
        ziel.mkdir(parents=True)
        (ziel / "out.md").write_text(neutral(out.read_text()))  # erst seit 2026-12-08, nachträglich
        key[f"{out.parent.parent.name}/{bid}"] = lauf
    kf.write_text(json.dumps(key, indent=1))
    print(len(key), "Berichte im Schlüssel")


def imp(datum):
    dst = HERE / "bewertung" / datum
    key = json.loads((HERE / f"schluessel-{datum}.json").read_text())
    n = 0
    for bid, lauf in key.items():
        for s in (dst / bid).glob("score-*.json"):
            shutil.copy(s, HERE / "laeufe" / datum / lauf / s.name); n += 1
    print(n, "Bewertungen übernommen")


if __name__ == "__main__":
    {"export": export, "import": imp}[sys.argv[1]](sys.argv[2])
