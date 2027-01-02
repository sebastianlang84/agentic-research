#!/usr/bin/env python3
"""Sample size for the next study named in "Future work": how many loops per frame.
Standard library only: python3 sample_size.py"""
from math import comb


def fisher(a, b, n):
    """Two-sided Fisher exact test for a of n against b of n."""
    k = a + b
    pr = lambda i: comb(n, i) * comb(n, k - i) / comb(2 * n, k)
    return sum(pr(i) for i in range(max(0, k - n), min(k, n) + 1) if pr(i) <= pr(a) * (1 + 1e-9))


def power(p1, p2, n):
    pm = lambda k, q: comb(n, k) * q ** k * (1 - q) ** (n - k)
    return sum(pm(a, p1) * pm(b, p2) for a in range(n + 1) for b in range(n + 1) if fisher(a, b, n) <= .05)


for p2 in (.8, .7, .5):  # assumed shares of loops that end; the baseline is assumed to end 1 in 10
    n = next(n for n in range(3, 80) if power(.1, p2, n) >= .8)
    print(f"10% against {p2:.0%}: {n} loops per frame, power {power(.1, p2, n):.2f}")
