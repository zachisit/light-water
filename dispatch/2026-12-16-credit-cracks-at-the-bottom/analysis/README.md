# Credit Is Cracking at the Bottom: analysis

A market read, not a study. Every number in `../index.html` comes from `out/snapshot.json`.

| Step | File | What it does |
|---|---|---|
| 1 | `fetch.sh` | Downloads the FRED spread series and two Massive (Polygon) grouped-daily files into `$MR_DATA` (default `~/Desktop/github/light-water-research-data/market-read-2026-12`, outside the repo). |
| 2 | `snapshot.py` | Spread levels and changes; the June 2026 interest-coverage fifths since 28 Aug; the history table. Writes `out/snapshot.json`. |
| 3 | `charts.py` | The three figures and the social card, from `out/snapshot.json` only. |
| 4 | `build_page.py` | Builds `../index.html` from `page/body.html`, `page/footer.html` and `out/snapshot.json` (history table, JSON-LD, word count). |

`research_inputs/` holds outputs copied unchanged from the archived study "What's Left After Beta?" (branch
`archive/whats-left-after-beta`, commit 331bfca). `members_2026.csv` is that study's June 2026 fifth membership, from its
`analyze.py` membership step. The stock baskets use the study's price panel (`$JUNK_WORK/close.parquet`, through 14 Dec 2026)
with its repair for splits the price files missed after 22 Apr 2026, extended to 15 Dec with Massive adjusted closes.

SPY and IWM daily total-return closes come from the July Backtester price corpus (`~/Desktop/github/july-backtester/parquet_data/data/SPY.parquet`, `IWM.parquet`: Norgate total-return adjusted, Massive after 22 Apr 2026), the same source the study used for its benchmarks, capped at 14 Dec 2026 and extended to 15 Dec with Massive adjusted closes.
