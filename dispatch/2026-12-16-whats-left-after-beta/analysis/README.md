# Junk Is a Bet on Spreads: analysis

Every number in `../index.html` comes from a JSON file in `out/`; each file embeds the code that wrote it.
The thresholds and tests were fixed in `PREREGISTRATION.md` (committed before any long-window return was run).

Run in order (Python 3, pandas, numpy, pyarrow, matplotlib). Intermediate data go to `$JUNK_WORK`
(default: a scratch directory) and are not committed.

| Step | Script | What it does |
|---|---|---|
| 1 | `map_cik.py` | Links each Norgate price file (listed and delisted) that traded since mid-2009 to its SEC filer (CIK) and SIC code through Polygon's ticker-as-of-date reference endpoint. |
| 2 | `build_fundamentals.py` | Reads SEC XBRL `companyfacts.zip` and keeps annual 10-K EBIT and interest expense with the date each value was first filed. |
| 3 | `build_panel.py` | Daily total-return closes and dollar volume from the Norgate Parquet corpus (july-backtester `parquet_data/data`). |
| 4 | FRED | `curl -o $JUNK_WORK/fred/<ID>.csv "https://fred.stlouisfed.org/graph/fredgraph.csv?id=<ID>"` for BAA10Y, BAMLH0A0HYM2, BAMLH0A3HYC, BAMLC0A0CM. |
| 5 | `analyze.py` | Main run. `--profitable`, `--clip`, `--from2012` write the pre-registered robustness runs (suffix on each JSON). |
| 6 | `mapping_coverage.py` | How many delistings could be linked to a filer. |
| 7 | `charts.py` | The three figures and `og-preview.png`. |

Data sources: Norgate (via the july-backtester Parquet corpus), SEC EDGAR XBRL (free), FRED (free), and Polygon
reference data (existing subscription). No other paid data.
