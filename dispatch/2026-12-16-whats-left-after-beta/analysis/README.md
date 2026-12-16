# What's Left After Beta: analysis

Every number in `../index.html` comes from a JSON file in `out/`; each file embeds the code that wrote it.
The thresholds and tests were fixed in `PREREGISTRATION.md` (committed before any long-window return was run); its
amendments list what was added or corrected afterwards.

Run in order (Python 3, pandas, numpy, pyarrow, matplotlib). Intermediate data go to `$JUNK_WORK`
(default: `~/Desktop/github/light-water-research-data/whats-left-after-beta`, outside this repo, about 1.6 GB
with the SEC zip) and are not committed. That folder holds the exact inputs behind the published numbers; if it is
lost, steps 1-4 below rebuild it (Polygon/Massive and SEC calls, no paid vendors beyond the existing subscription).

| Step | Script | What it does |
|---|---|---|
| 1 | `map_cik.py` | Links each Norgate price file (listed and delisted) that traded since mid-2009 to its SEC filer (CIK) and SIC code through Polygon's ticker-as-of-date reference endpoint. |
| 2 | `build_fundamentals.py` | Reads SEC XBRL `companyfacts.zip` and keeps annual 10-K EBIT and interest expense with each filing's date. |
| 3 | `build_panel.py` | Daily total-return closes from the Norgate Parquet corpus (july-backtester `parquet_data/data`; Norgate to 22 Apr 2026, Polygon daily updates after). |
| 3b | `fetch_raw.py` | Unadjusted (as-traded) closes and dollar volume at each June rebalance, for the $1 floor and liquidity rank; renamed tickers re-fetched; otherwise rebuilt by undoing later splits and dividends (validated in `out/raw_fallback_validation.json`). |
| 3c | `split_check.py` | Splits the price files did not adjust for after the April 2026 seam (`out/unadjusted_splits.json`); `analyze.py` repairs them. Run `fetch_raw.py` again afterwards so the rebuilt screen prices skip them. |
| 4 | FRED | `curl -o $JUNK_WORK/fred/<ID>.csv "https://fred.stlouisfed.org/graph/fredgraph.csv?id=<ID>"` for BAA10Y, BAMLH0A0HYM2, BAMLH0A3HYC, BAMLC0A0CM. |
| 4b | `corporate_action_overrides.csv` | Files that splice a non-common instrument onto common stock: that history is dropped (with sources). |
| 5 | `analyze.py` | Main run. `--profitable` and `--clip` are pre-registered robustness runs; `--from2012` and `--delist30` are extra sensitivity checks (suffix on each JSON). |
| 5b | `reconcile_2026.py` | Why the 2026 hedged gap differs from the pilot: one ingredient changed at a time (`out/reconcile_2026.json`). |
| 6 | `mapping_coverage.py` | How many delistings could be linked to a filer. |
| 7 | `charts.py` | The three figures and `og-preview.png`. |

Data sources: Norgate (via the july-backtester Parquet corpus), SEC EDGAR XBRL (free), FRED (free), and Polygon
reference data (existing subscription). No other paid data.
