# Do spectral cycles forecast market prices? (2026-12)

Technical report: [`../../reports/2026-12-rebuilt-cycle-scanner-no-better-than-trend-rule-for-the-us-stock-market.pdf`](../../reports/2026-12-rebuilt-cycle-scanner-no-better-than-trend-rule-for-the-us-stock-market.pdf)
([German](../../reports/2026-12-rebuilt-cycle-scanner-no-better-than-trend-rule-for-the-us-stock-market_de.pdf); HTML in `report/`).

Claude Opus 5.5 rebuilt a published cycle scanner and tested it on a century of US market returns. The rebuilt
scanner forecast the direction of the US stock market no better than a simple trend rule. The report also covers
wave fitting on 21 assets (Study 1), eight calendar effects (Study 2) and ten dated forecasts from the channel of
the scanner's publisher (Study 4). For gold, bitcoin and commodities the data were too few for a decision. The
edition of January 2027 lists all corrections.

## Contents

| Path | What it is |
|---|---|
| `plan-calendar.md` | Plan and decision rules of Study 2, with a note on when they were recorded |
| `plan-scanner.md` | Plan and decision rules of Studies 3 and 4, with a note on when they were recorded |
| `results.tsv` | Results per rule and period, 445 rows |
| `recount.py` | Prints the main numbers from `results.tsv` and applies the decision rules; standard library only: `python3 recount.py` |
| `sample_size.py` | Repeats the sample size calculation of the section on future work; standard library only: `python3 sample_size.py` |
| `scripts/` | Download, test and simulation scripts of Studies 2 to 4 |
| `report/` | Report as HTML, English and German |

In `results.tsv`, returns and hit rates are fractions (0.05 = 5%). `comparison` is explained in `note`; for
hit rates of the scanner it is the look-back rule. `low90` and `high90` bound the 90% interval of `difference`, or of
`value` where `difference` is empty.

## Running the tests yourself

No price data are included, because the sources do not all allow redistribution. Later downloads can differ
slightly from ours, because providers revise their series. The published scripts are the ones used; only comments,
docstrings and one folder name were changed for this export, and they were not run again afterwards.

Python 3 with `numpy`, `pandas`, `scipy`, `openpyxl` and `xlrd`. Work in this folder:

```sh
mkdir -p daten/roh/eia daten/roh/fomc paper
```

Download by hand into `daten/roh/`:

| File | Source |
|---|---|
| `ff_daily.zip` | Kenneth French Data Library, "Fama/French 3 Factors [Daily]", CSV |
| `shiller_ie_data.xls` | Robert Shiller, online data, `ie_data.xls` |
| `wb_cmo_monthly.xlsx` | World Bank, Commodity Markets ("Pink Sheet"), monthly prices |
| `eia/RNGWHHDd.xls`, `eia/EER_EPD2F_PF4_Y35NY_DPGd.xls` | U.S. Energy Information Administration, daily spot prices of Henry Hub gas and New York Harbor No. 2 heating oil |
| `fomc/1994.html` … `fomc/2020.html`, `fomc_aktuell.html` | federalreserve.gov, historical FOMC pages by year and the current FOMC calendar |

Then:

```sh
python3 scripts/lade_reihen.py daten/roh
python3 scripts/lade_gold.py daten/roh
python3 scripts/lade_yahoo.py daten/roh ^GSPC GC=F BTC-USD NG=F HO=F ZC=F CORN
python3 scripts/lade_eia.py daten/roh/eia/RNGWHHDd.xls ERDGAS_KASSA
python3 scripts/lade_eia.py daten/roh/eia/EER_EPD2F_PF4_Y35NY_DPGd.xls HEIZOEL_KASSA
python3 scripts/fomc_termine.py daten/roh

python3 scripts/kalender_test.py --kontrolle   # Study 2, control
python3 scripts/kalender_test.py               # Study 2
python3 scripts/fsc_selbsttest.py              # scanner self-test
python3 scripts/fsc_test.py                    # Study 3, about 40 minutes on 4 cores
python3 scripts/fsc_prognosen.py               # Study 4
python3 scripts/fsc_nachrechnung.py            # recalculation after the audit
python3 scripts/fsc_fenster.py                 # comparison of window lengths
```

Variable, column and file names are German: `rendite` return, `schluss` close, `hoch`/`tief` high/low, `datum` date,
`treffer` hit rate, `rueckblick` look-back rule, `zufall` chance, `ungefiltert` unfiltered, `echt` genuine, `staerke`
strength, `kriterium` criterion, `nach`/`vor` after/before, `ergebnis` result. Series: `ERDGAS` natural gas, `HEIZOEL`
heating oil, `MAIS` corn, `_KASSA` spot price, `_FONDS` fund.

## Withheld

- All price data and figure data that contain price series. Use the sources above.
- The transcripts of the videos, because they belong to the channel. The report links each quotation.
- The script of Study 1. It belongs to a separate private project. Its results are in `results.tsv`.
- The review logs, and the original German plans, because they hold private working notes.
