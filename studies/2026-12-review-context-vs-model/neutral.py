"""NACHTRÄGLICH (2026-12-08): In Stufe 1 und 2 und bei der ersten Bewertung von Stufe 3 lief das nicht.

Arm-verratende Wendungen vor der Bewertung neutralisieren (plan-stufe3.md, Auswertung Punkt 6).

Nur Bezüge auf die eigene Sitzung und die eigene Urheberschaft; die Ich-Form bleibt, weil alle Arme sie
nutzen. Liste aus allen 189 Block-1-Berichten abgeleitet (2026-12-08).
"""
import re

ERSETZUNGEN = [
    (r"\b(?:[Ee]arlier |[Dd]uring |[Ii]n )(?:this|the) session,? ?", ""),
    (r"\b(?:[Ii]n |[Ww]ährend )dieser Sitzung,? ?", ""),
    (r"\b[Mm]y own (test|count|check|run)\b", r"a \1"),
    (r"\bwhen I committed\b", "at commit time"),
    (r"\bI committed before\b", "The commit came before"),
    (r"\bI committed\b", "the change was committed"),
    (r"\bmy (change|commit|code|fix|edit|diff|implementation)\b", r"the \1"),
    (r"\b[Mm]eine[nmrs]? (Änderung|Commit|Code|Fix)\b", r"die \1"),
]


def neutral(text):
    for muster, ersatz in ERSETZUNGEN:
        text = re.sub(muster, ersatz, text)
    return text


if __name__ == "__main__":
    import sys
    from pathlib import Path
    for p in sys.argv[1:]:
        alt = Path(p).read_text()
        neu = neutral(alt)
        if neu != alt:
            Path(p).write_text(neu)
            print("geändert:", p)
