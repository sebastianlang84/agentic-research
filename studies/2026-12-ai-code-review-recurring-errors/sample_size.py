#!/usr/bin/env python3
"""Sample size for the next study named in "Future work": reviews with and without source excerpts.
Standard library only: python3 sample_size.py"""
import math
from statistics import NormalDist, mean, stdev

Z = NormalDist().inv_cdf


def paired(sd, d):
    """Pairs needed to show a mean difference d: two-sided 5 percent, 80 percent power, normal approximation."""
    return ((Z(.975) + Z(.8)) * sd / d) ** 2


# Per task with known defects: first reports under A, defect instances, first reports under B (report, results table).
tasks = [(0, 5, 3), (5, 5, 5), (7, 18, 7), (0, 12, 5), (0, 17, 9), (5, 14, 3), (4, 46, 11), (20, 226, 24)]
d = [b / n - a / n for a, n, b in tasks]
print(f"mean share A {mean(a / n for a, n, b in tasks):.0%}, difference B-A {mean(d):.1%}, standard deviation {stdev(d):.1%}")
for target in (mean(d), .10):
    n = paired(stdev(d), target)
    print(f"difference {target:.1%}: {math.ceil(n)} tasks with defects, {math.ceil(n) * 10 / 8:.0f} tasks in total (8 of 10 had defects)")
