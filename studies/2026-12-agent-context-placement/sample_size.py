#!/usr/bin/env python3
"""Illustration for "Future work": sessions per arm to see the share of sessions with a broken commit rule halve.
Standard library only: python3 sample_size.py"""
import math
from statistics import NormalDist

Z = NormalDist().inv_cdf


def per_arm(p1, p2):
    """Cases per arm to tell two shares apart: two-sided 5 percent, 80 percent power, normal approximation."""
    m = (p1 + p2) / 2
    return ((Z(.975) * math.sqrt(2 * m * (1 - m)) + Z(.8) * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) / (p1 - p2)) ** 2


for p in (.5, .3, .1):  # assumed shares; the study did not measure how often commit rules are broken
    print(f"{p:.0%} -> {p / 2:.0%}: {math.ceil(per_arm(p, p / 2))} sessions per arm")
