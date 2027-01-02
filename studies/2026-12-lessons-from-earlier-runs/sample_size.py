#!/usr/bin/env python3
"""Rough estimate for "Future work": snapshots needed to show a gain of 0.35 defects per run.
Standard library only: python3 sample_size.py"""
import math
from statistics import NormalDist

Z = NormalDist().inv_cdf


def paired(sd, d):
    """Pairs needed to show a mean difference d: two-sided 5 percent, 80 percent power, normal approximation."""
    return ((Z(.975) + Z(.8)) * sd / d) ** 2


# 95 percent intervals of the difference over 12 snapshots (Table 2). t(11) = 2.201.
for count, lo, hi in (("judge's count", -.84, .01), ("without the five on unused parts", -.81, .81), ("widest interval", -.84, 1.17)):
    sd = (hi - lo) / 2 / 2.201 * math.sqrt(12)
    print(f"{count}: standard deviation {sd:.2f}, snapshots needed {math.ceil(paired(sd, .35))}")
