"""Vortest neuer Commits (2026-12-08): Berichte anonym als A/B ablegen, Richter-Urteile auswerten.

    vortest-v.py export   -> richter/<fall>/A.md, B.md; Schlüssel in richter-schluessel.json
    vortest-v.py auswerten -> echte Befunde je Modell, Übereinstimmung der Richter, Kosten
"""
import json, random, sys, glob
from pathlib import Path

HERE = Path(__file__).resolve().parent
L = HERE / "laeufe/2026-12-08-s4"
R = HERE / "richter"
KEY = HERE / "richter-schluessel.json"


def export():
    key = {}
    random.seed(20261208)
    for fd in sorted(L.glob("v-*")):
        o, f = fd / "opus-frisch-gezielt-r1/out.md", fd / "fable-frisch-gezielt-r1/out.md"
        if not (o.exists() and f.exists()):
            print("fehlt:", fd.name); continue
        ab = ["opus", "fable"]; random.shuffle(ab)
        (R / fd.name).mkdir(parents=True, exist_ok=True)
        for buchst, m in zip("AB", ab):
            (R / fd.name / f"{buchst}.md").write_text((fd / f"{m}-frisch-gezielt-r1/out.md").read_text())
        key[fd.name] = dict(zip("AB", ab))
    KEY.write_text(json.dumps(key, indent=1)); print(len(key), "Fälle exportiert")


def auswerten():
    key = json.loads(KEY.read_text())
    richter = sorted({p.stem.split("-", 1)[1] for p in R.glob("*/urteil-*.json")})
    for r in richter:
        tot = {"opus": [0, 0], "fable": [0, 0]}
        for fall, ab in key.items():
            p = R / fall / f"urteil-{r}.json"
            if not p.exists(): continue
            for b in json.loads(p.read_text())["befunde"]:
                for buchst in "AB":
                    if b.get(f"in_{buchst}") and b["urteil"] == "echt":
                        tot[ab[buchst]][0] += 1
                        tot[ab[buchst]][1] += b.get("schwere") == "hoch"
            urt = [b["urteil"] for b in json.loads(p.read_text())["befunde"]]
            print(f"  {r:7} {fall}: {len(urt)} Befunde, echt {urt.count('echt')}, nicht {urt.count('nicht_echt')}, unklar {urt.count('unklar')}")
        print(f"{r}: echte Befunde (davon hoch) Opus {tot['opus']}, Fable {tot['fable']}")
    kosten = {}
    for u in L.glob("*/*/usage.json"):
        m = u.parent.name.split("-")[0]
        kosten[m] = kosten.get(m, 0) + (json.loads(u.read_text()).get("total_cost_usd") or 0)
    print("Prüfkosten USD:", {k: round(v, 2) for k, v in kosten.items()})


if __name__ == "__main__":
    {"export": export, "auswerten": auswerten}[sys.argv[1]]()
