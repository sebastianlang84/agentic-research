#!/usr/bin/env python3
"""Sample size for the next study named in "Future work": Fable against Opus with judges in a sandbox.
Standard library only: python3 sample_size.py"""
import math
from statistics import NormalDist

Z = NormalDist().inv_cdf


def paired(sd, d):
    """Pairs needed to show a mean difference d: two-sided 5 percent, 80 percent power, normal approximation."""
    return ((Z(.975) + Z(.8)) * sd / d) ** 2


# Gap without flagged findings on 25 commits: mean and 95 percent interval (report, results). t(24) = 2.064.
for judge, d, lo, hi in (("Opus judge", .56, .16, .96), ("Fable judge", .64, .21, 1.07)):
    sd = (hi - lo) / 2 / 2.064 * math.sqrt(25)
    print(f"{judge}: standard deviation {sd:.2f}, independent commits needed {math.ceil(paired(sd, d)) + 2} (2 added for the t test)")
