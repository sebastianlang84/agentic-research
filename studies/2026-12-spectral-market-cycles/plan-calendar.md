# Plan and decision rules: calendar effects (Study 2)

Translated from the German original (second version) and shortened. Left out: the wording of the
commission and ticket numbers.

**When it was recorded.** Times are from 2026-12-08, UTC+01:00, from the private version history. This is not
a public preregistration.

| Time | Event |
|---|---|
| 01:28:41 | First version committed. The reviewing model did not approve it. |
| 01:34:00 | Second version committed. |
| 01:39:54 | The reviewer's conditions on it and the test script committed. |
| 01:47:58 | Run on the real data committed with its results. |
| 01:58:29 | Correction after the review of the results: a year drawn twice in the bootstrap now counts twice. It changed three intervals (H3, H4, H7) and no decision. |

Before the approval only spreads and sample sizes had been calculated, no mean effects. This is stated in the
plan and cannot be proven by the version history. The reviewer's verdicts exist only as the author's summary.

## Aim and decision rule

Do eight published effects still hold in the period after their publication? An effect **still holds** if both
are true:

1. After-period: effect in the published direction and one-sided permutation p below 0.05 after Holm
   correction over H1–H8 (H3 and H4 also corrected for the choice among 12 months, H1 and H2 for the choice
   among 4 phases).
2. Before-period: same direction (point estimate only). For H7 this rests on Baur 2013, not checked
   independently.

Trading costs are reported separately and do not enter the decision. "Not shown" does not mean "does not
exist"; the report names the smallest effect the test could find. No hypothesis is added, changed or removed
after seeing results.

## Hypotheses

| # | Hypothesis | Comparison | Before | After |
|---|---|---|---|---|
| H1 | pre-election year higher | other three years of the term | 1927–1967; 1871–1925 | 1968–2025 |
| H2 | midterm year lower | years 1 and 4 | as H1 | 1968–2025 |
| H3 | September lower | mean month of the year | 1927–1967 | 1968–2026 |
| H4 | November higher | as H3 | 1927–1967 | 1968–2026 |
| H5 | November–April above May–October | pairs per year | 1927–2002; 1871–1925 | 2003–2025 |
| H6 | day before a scheduled holiday higher | random days of the same stratum | 1927–1988 | 1989–2026 |
| H7 | gold: September and November higher | mean month of the year | 2001–2010 | 2011–2026 |
| H8 | day of a scheduled FOMC decision higher | random days of the same stratum | 1994–2011 | 2012–2026 |

H8 measures from close to close, not from 2 pm to 2 pm as the original study does.

## Tests (10 000 draws each)

- H1, H2: phases of the term shuffled over the years; p from the most extreme of the four phases.
- H3, H4: monthly returns adjusted for the mean of their year and shuffled within the year; p from the most
  extreme of the 12 months.
- H5: signs of the yearly differences flipped at random.
- H6, H8: Welch t of event days against other days; null: random days of the same year, weekday and position at
  the turn of the month.
- H7: as H3, without correction for choice, because the months were fixed by the source.
- Intervals: 90%, bootstrap of whole years, 2000 draws.

## Sample size

Effects are assumptions from the literature or from practitioners. "Power" is after Holm and selection
correction, in the worst case.

| # | n | Assumed effect | Power | Detectable with 80% power |
|---|---|---|---|---|
| H1 | 58 years | 11 points | 19% | 20.3 points |
| H2 | 44 years | 6 points | 3% | 21.4 points |
| H3 | 705 months | 1.5 points | 23% | 2.4 points |
| H4 | 705 months | 1.0 points | 6% | 2.4 points |
| H5 | 23 pairs | 4 points | 15% | 9.2 points |
| H6 | about 330 days | 0.15% | 47% | 0.21% |
| H7 | 191 months | 2 points | 42% | 2.9 points |
| H8 | 117 days | 0.30% | 70% | 0.33% |

No hypothesis reaches 80%, so this is a pilot study.

## Control before the real run

Real returns with a shifted calendar and with planted effects, 200 repetitions. The false-alarm rate was 0% for
H3, 1% for H1, 5.5% for H6 and 11.5% for H8. The H8 rate is too high. On random days of the same year it was
6.5%, so the excess probably comes from real structure at a distance from the meetings. The H8 test was left
unchanged, and a result just below the threshold would have been reported as uncertain.
