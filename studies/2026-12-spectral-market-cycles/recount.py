"""Print the main numbers of the report from results.tsv and apply the decision rules. Standard library only."""

import csv
import sys
from math import prod
from pathlib import Path


def num(x):
    return float(x) if x else None


def pct(x, sign=False):
    return f"{100 * x:{'+' if sign else ''}.1f}"


def holm(ps):
    """Holm-corrected p-values in the order given."""
    order, out, run = sorted(range(len(ps)), key=ps.__getitem__), [0.0] * len(ps), 0.0
    for i, j in enumerate(order):
        run = max(run, min(1.0, (len(ps) - i) * ps[j]))
        out[j] = run
    return out


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "results.tsv"
    with path.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))

    def pick(study, **k):
        return [r for r in rows if r["study"] == str(study) and all(r[a] == b for a, b in k.items())]

    print("Study 1: extending the strongest waves of past returns, 21 assets")
    for h in ("1", "5", "20"):
        hit, = pick(1, setting=f"h={h}", measure="hit rate", rule="three strongest waves (main)")
        up, = pick(1, setting=f"h={h}", rule="always up")
        r2, = pick(1, setting=f"h={h}", measure="out-of-sample R2", rule="three strongest waves (main)")
        print(f"  {h:>2} days: right {pct(num(hit['value']))}% (null 95% {pct(num(hit['comparison']))}%), always up {pct(num(up['value']))}%, R2 {num(r2['value']):.3f}")
    cells = [r for r in pick(1) if r["p"]]
    print(f"  cells with p < 0.05: {sum(num(r['p']) < 0.05 for r in cells)} of {len(cells)}; "
          f"with Holm over all cells: {sum(p < 0.05 for p in holm([num(r['p']) for r in cells]))}")

    print("Study 2: calendar effects, in percent")
    after = pick(2, setting="after")
    for r, p in zip(after, holm([num(r["p"]) for r in after])):
        before, = pick(2, setting="before", rule=r["rule"])
        print(f"  {r['rule']}: before {num(before['value']) * 100:+.2f}, after {num(r['value']) * 100:+.2f} "
              f"({num(r['low90']) * 100:.2f} to {num(r['high90']) * 100:.2f}), p {num(r['p']):.3f}, Holm {p:.3f}{'  PASSED' if p < 0.05 else ''}")

    print("Study 3: rebuilt cycle scanner")
    for m in ("candidates with p<0.05", "candidates with p<0.51", "windows with a cycle at p<0.05", "windows with a cycle at p<0.51"):
        v = [num(r["value"]) for r in pick(3, measure=m)]
        print(f"  random paths, {m}: {pct(min(v))} to {pct(max(v))}% over {len(v)} series")
    sp = "S&P (French total market)"
    main_rows = pick(3, series=sp, measure="main: strongest cycle")
    for r, p in zip(main_rows, holm([num(r["p"]) for r in main_rows])):
        up, = pick(3, series=sp, setting=r["setting"], measure="always up")
        wrong, = pick(3, series=sp, setting=r["setting"], measure="same forecasts at wrong dates")
        print(f"  S&P {r['setting']}, n {r['n']}: cycle forecast {pct(num(r['value']))}%, look-back {pct(num(r['comparison']))}%, always up {pct(num(up['value']))}%; "
              f"difference {pct(num(r['difference']), True)} ({pct(num(r['low90']))} to {pct(num(r['high90']))}), Holm p {p:.2f}; at wrong dates {pct(num(wrong['difference']), True)}")
    useful = any(num(r["difference"]) > 0 and num(r["low90"]) > 0 and p < 0.05 for r, p in zip(main_rows, holm([num(r["p"]) for r in main_rows])))
    not_useful = all(num(r["high90"]) < 0.03 for r in main_rows)
    print("  decision on the S&P:", "useful" if useful else "not useful" if not_useful else "undecided")

    print("Study 4: dated forecasts")
    for reading in ("strict", "lenient"):
        rs = [r for r in pick(4, setting=reading) if not any(w in r["note"] for w in ("not counted", "interim", "conditional"))]
        chance = [num(r["comparison"]) for r in rs]
        print(f"  {reading}: {sum(int(r['value']) for r in rs)} hits of {len(rs)} ({', '.join('#' + r['rule'].split()[1] for r in rs)}); "
              f"expected by chance {sum(chance):.1f}" + (f"; chance of no hit {pct(prod(1 - c for c in chance))}%" if reading == "strict" else ""))
    for r in pick(4, setting="rule check"):
        print(f"  {r['rule']}: up in {pct(num(r['value']))}% of {r['n']} years, base rate {pct(num(r['comparison']))}%")


if __name__ == "__main__":
    main()
