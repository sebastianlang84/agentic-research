# Plan and decision rules: cycle scanner and dated forecasts (Studies 3 and 4)

Translated from the German original and shortened. Left out: the wording of the commission, ticket
numbers, and the table of findings on the first draft. The commands of the study are in `scripts/`.

**When it was recorded.** Times are from 2026-12-08, UTC+01:00, from the private version history and the
run log. This is not a public preregistration.

| Time | Event |
|---|---|
| 01:58:29 | Plan (second draft with the reviewer's conditions) and the scanner code committed. |
| about 01:59 | Start of the run of Study 3, calculated from its end and its logged duration of 2207 s. |
| 02:36 | Results of Study 3 written. |
| 02:40:58 | Test scripts committed together with the results. |

So the plan was stored before the results, but only shortly before the run, and the test scripts were not
stored beforehand. The version history cannot prove that nothing was calculated earlier. The reviewer's
verdicts exist only as the author's summary in the plan. Study 4 is not blind: the outcomes of the
forecasts were already known in outline when the rules were written.

## Aim

(A) Does a cycle scanner built from the public description of the FSC method (HP detrending, Goertzel
spectrum, Bartels test, rank by strength, projection) separate real cycles from false ones in price
series, and does it forecast the direction better than a simple look-back rule?
(B) How did the dated forecasts of 2022–2026 turn out in a sample of 18 videos of the channel?

A negative result holds for this rebuild, not necessarily for the original.

## Scanner, fixed before the run

| Step | FSC description | Open point | Choice here |
|---|---|---|---|
| Input | price | close or log | log close |
| Trend | HP filter, λ adapted | value of λ | cut-off period Pc = twice the longest period searched: λ = 1/(4(1 − cos(2π/Pc))²); variant: straight line |
| End points | subtract line from first to last value | order | after HP |
| Spectrum | Goertzel | scale | amplitude 2/N·\|Goertzel\|, whole periods from 10 to L/6 |
| Averaging | spectra with the same end and different starts | number of windows | three windows: L, 0.875 L, 0.75 L; mean power, square root |
| Genuine | Bartels, "Genuine % > 49" | number and anchor of segments | Armstrong's formula, segments of one period from the end backwards |
| Rank | strength = amplitude / period | – | local maxima of the averaged spectrum |
| Projection | dominant cycle with its current phase | length used for the phase | least-squares sine over the last 3 periods; fixed horizon |

1. Window: the last L = 2000 bars before the forecast (trading days; bitcoin: calendar days). No data
   after the end of the window.
2. Periods 10 to 333 bars. The plan wrote the cut-off period as "2 × 333 ≈ 667"; the code uses 666.
3. Bartels per candidate: n = ⌊L/P⌋ segments, K = |mean vector| / sqrt(mean(A² + B²)/n), p = exp(−K²).
4. Three levels of "genuine": FSC threshold p < 0.51; nominal p < 0.05; calibrated: K above the 95%
   quantile of the largest K on random paths of the same series.
5. Horizons: 21 and 63 trading days (bitcoin: 30 and 90 calendar days). Forecast every h bars, so the
   target stretches do not overlap.
6. Look-back rule: sign of the mean log return of the last L bars.

A self-test on sines and white noise comes first. A check against Armstrong's worked example was planned
but not done.

**Series.** Main: US total market (called S&P), gold, bitcoin, natural gas, heating oil and corn. The 19
single US stocks of Study 1 were planned as side series and were not run. Random paths: 200 per series,
stationary block bootstrap of the log returns with mean block length 20, and 20 random window ends per
path.

## Criteria and decision rule

The second draft had a family of 12 tests and called the scanner not useful if the whole interval lay below
the detectable effect. The reviewer's conditions replaced this before the run. They take precedence:

1. **Forecast and test.** Main forecast = sign of (mean return per bar · h + projected change of the wave).
   Measure: hit rate of the scanner minus hit rate of the look-back rule. "Useful" requires all of: Holm
   p < 0.05 in the shift test, a difference above 0, and a lower bound of the paired block-bootstrap 90%
   interval above 0.
2. **Decision only on the S&P**, at 21 and 63 days, Holm over these 2 tests. "Not useful" if the upper end
   of the interval lies below 3 percentage points at both horizons. Otherwise "undecided". All other
   series are described, not tested.
3. **Sensitivity** is descriptive: planted sines with amplitude a·σ·√P, a from 0.03 to 1, periods 40, 120
   and 250; smallest a found in at least 50% and 80% of windows.
4. **False alarms.** Per candidate, p < 0.05 in at most 10% on every main series. The share of windows with
   at least one "genuine" candidate is described. "No use" depends on the decision in point 2 alone.
5. **Spot prices and a fund** are added for the commodities, because rolled futures jump at each change of
   contract.
6. **Dated forecasts:** start price = last close on or before the date; a second window end (28 February
   2025) for forecast 17; quotations checked against the transcript.

Also fixed: the shift test uses all n − 1 shifts instead of 10 000 draws; the interval uses blocks of 5
forecast points.

## Sample size

Detectable difference in hit rate with 80% power at the corrected level: S&P about 5–7 points at 21 days
(n about 1160) and 9–13 at 63 days; gold and commodities 12–17 and 20–29; bitcoin 19–47. Expected effect:
none.

## Dated forecasts (no pass mark)

Chance = share of 10 000 block-bootstrap paths of the preceding 5 years that meet the same rule. The sources
of the forecasts are in Appendix C of the report.

| # | Date | Forecast | Strict rule | Lenient rule |
|---|---|---|---|---|
| 1 | 2022-02-14 | bitcoin: low now, rise into summer | lowest close 14 Feb–31 Aug before 1 Apr, and close of 31 Aug above 14 Feb | close of 31 Aug above 14 Feb |
| 2 | 2022-10-17 | S&P: "dark day" 21 Oct | lowest close 21 Oct–30 Nov at least 10% below 21 Oct | same with 5% |
| 3 | Jan 2023 | bitcoin: cycle low April/May | lowest close 1 Feb–31 Aug in April/May | a local low (±30 days) in April/May |
| 4 | 2023-02-27 | S&P: no positive sign April/May, pressure to August | return 27 Feb–31 Aug below 0 | return 31 Mar–31 May below 0 |
| 5 | 2024-03-25 | S&P: rise to early 2025, target about 5,300 | highest close to 31 Mar 2025 within ±3% of 5,300 | highest close at least 5,300 |
| 8 | 2025-01-22 | bitcoin: top May/June 2025 | highest close 1 Feb–31 Dec in May/June | a local high (±30 days) in May/June |
| 9 | 2026-01-23 | bitcoin: no new all-time high, low early 2027 | interim: no close above the earlier all-time high | same |
| 10 | 2025-01-11 | S&P: −20% by September 2025 | fall of 20% from the highest close, closes only | fall of 20% from daily high to daily low |
| 11 | 2025-01-22 | bitcoin: top by May 2025 | highest close of 2025 in 22 Jan–31 May | highest close 22 Jan–31 Jul before 1 Jun |
| 17 | 2025-01-22 | S&P: "timing top" in inauguration week | not scorable (conditional) | highest close 6 Jan–7 Feb in 20–24 Jan |

Two seasonal rules: long S&P 26 October to 16 January, planned for 1960–2023; and years ending in 5 with two
monthly closes above the January high.

**Changed after the results:** forecast 2 is no longer scored and forecast 8 is given in two readings,
because an audit found that the wording does not settle the rule. The comparison of window lengths and
`fsc_nachrechnung.py` were added later and are exploratory.
