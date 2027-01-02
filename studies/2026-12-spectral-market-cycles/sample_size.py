#!/usr/bin/env python3
"""Sample size for the next study named in "Future work": the rebuilt scanner on single stocks.
Standard library only: python3 sample_size.py"""
import math
from statistics import NormalDist

Z = NormalDist().inv_cdf


def paired(sd, d):
    """Pairs needed to show a mean difference d: two-sided 5 percent, 80 percent power, normal approximation."""
    return ((Z(.975) + Z(.8)) * sd / d) ** 2


disagree = .26      # share of forecasts where scanner and trend rule differ (report, results for 21 days)
diff = .568 - .615  # hit rate of the scanner minus hit rate of the trend rule
sd = math.sqrt(disagree - diff ** 2)  # the difference per forecast is -1, 0 or +1
n = paired(sd, .03)                   # the plan asked for an advantage of 3 percentage points
print(f"standard deviation per forecast {sd:.2f}, independent forecasts needed {n:.0f}")
print(f"19 stocks with 12 separate months a year: {n / (19 * 12):.1f} years if the stocks moved independently")
