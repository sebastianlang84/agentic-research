#!/usr/bin/env python3
"""Sample size for the next study named in "Future work": latest user message against a standing hook.
Standard library only: python3 sample_size.py"""
from math import comb


def power(n, p, alpha=.025):
    """Exact binomial test against one half, two-sided 5 percent: chance to find a true share p."""
    pm = lambda k, q: comb(n, k) * q ** k * (1 - q) ** (n - k)
    c, tail = n + 1, 0
    while c > 0 and tail + pm(c - 1, .5) <= alpha:
        c -= 1
        tail += pm(c, .5)
    return sum(pm(k, p) for k in range(c, n + 1))


for p in (.70, .75):  # 7 of 10 is the lowest share seen where a hook repeated its rule every turn
    # power moves up and down with n, so take the first n from which it stays at 80 percent or more
    n = next(n for n in range(5, 300) if all(power(m, p) >= .8 for m in range(n, n + 12)))
    print(f"true share {p:.0%}: {n} combinations of task and wording, power {power(n, p):.2f}")
