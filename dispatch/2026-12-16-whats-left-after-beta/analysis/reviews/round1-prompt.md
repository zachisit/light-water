You are an adversarial reviewer for a quantitative research article before publication. Be hostile, precise and concrete. Do not modify any files in the repository.

Article: /Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/index.html
Charts: fig-index.png, fig-episodes.png, fig-regimes.png in the same folder.
Code and outputs: /Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/ (README.md, PREREGISTRATION.md, map_cik.py, build_fundamentals.py, build_panel.py, analyze.py, charts.py, mapping_coverage.py, out/*.json).
Intermediate data (read-only): /private/tmp/claude-501/s/858678149708/scratchpad/junk/ (cikmap.json, fundamentals.parquet, close.parquet, dvol.parquet, fred/*.csv). Prices: /Users/zach/Desktop/github/july-backtester/parquet_data/data/*.parquet. Python: python3 with pandas/numpy/pyarrow.

Check, and report each finding with severity (BLOCKER / MAJOR / MINOR), evidence (file:line, numbers you recomputed), and the fix:
1. Every number in the article traces to an out/*.json value and is stated correctly (rounding, sign, units, which universe/hedge). List any number that doesn't match or can't be traced.
2. Look-ahead or survivorship: point-in-time fundamentals (filed dates), universe selection at rebalance, betas, hedges, regime thresholds, episode windows, delisting handling, CIK/ticker mapping errors, duplicate issuers.
3. Statistical validity: confidence intervals, Newey-West, overlapping weeks at rebalance boundaries, Fama-MacBeth construction, ex-ante vs ex-post hedges, multiple testing / forking paths (the profitable-firm result is a pre-registered robustness check promoted to the headline).
4. Whether the conclusions and title ("What's Left After Beta: Credit Risk in Weak-Balance-Sheet Stocks") are supported, and any overstatement or causal language.
5. Code bugs in analyze.py (e.g. rebalance-week assignment, basket construction, beta estimation, the hedges, weekly compounding, partial weeks).
6. Chart integrity: dual axes, misleading scales, labels that contradict the data.
End with a ranked list of required fixes. Write plain text.
