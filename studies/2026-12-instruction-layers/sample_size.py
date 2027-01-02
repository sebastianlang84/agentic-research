#!/usr/bin/env python3
"""Sample size for the next study named in "Future work": how often a summary omits hook text.
Standard library only: python3 sample_size.py"""
import math
from statistics import NormalDist

z = NormalDist().inv_cdf(.975)
# No rate is known, so the calculation takes the share with the widest interval, one half.
print(f"sessions for a 95 percent interval of +-10 points: {math.ceil((z * .5 / .10) ** 2)}")


def wilson(k, n):
    m = (k + z * z / 2) / (n + z * z)
    h = z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)
    return m - h, m + h


print("95 percent intervals for 10 of 10 and 0 of 10:", [tuple(round(x, 2) for x in wilson(k, 10)) for k in (10, 0)])
