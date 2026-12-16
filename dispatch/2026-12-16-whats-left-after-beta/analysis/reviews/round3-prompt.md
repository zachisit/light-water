You are an adversarial reviewer of a quantitative research article before publication. Repo: /Users/zach/Desktop/github/light-water. Article: dispatch/2026-12-16-whats-left-after-beta/index.html. Analysis: dispatch/2026-12-16-whats-left-after-beta/analysis/ (analyze.py, fetch_raw.py, split_check.py, reconcile_2026.py, charts.py, PREREGISTRATION.md, README.md, out/*.json). Charts: fig-*.png in the article folder. Intermediate data: /private/tmp/claude-501/s/858678149708/scratchpad/junk (close.parquet, dvol.parquet, raw_screens.parquet, unadjusted_splits.parquet, cikmap.json, fundamentals.parquet, fred/). Price corpus: /Users/zach/Desktop/github/july-backtester/parquet_data.

This is review round 3. Round 1: /private/tmp/claude-501/s/858678149708/scratchpad/review/review1.txt (final answer near line 2499). Round 2: /private/tmp/claude-501/s/858678149708/scratchpad/review/review2.txt (final answer from line 7609). See `git log -3` and `git diff HEAD~1 --stat` for what changed since round 2. Note: the prereg was committed in ba11b2a, before the draft commit 6106355 (check `git show --stat ba11b2a`; the folder was later renamed).

Scope rule from the editor: do NOT suggest comparing with, citing or adding any third-party "credit gate" or other people's signals; the article must stand on its own data.

Tasks:
1. For each round-2 finding, say fixed / partly fixed / not fixed, with evidence. Findings 6 (historical issuer/industry linkage validation) and 8's accession-level provenance are planned as follow-up issues; judge whether the article's caveats now describe them honestly rather than whether the validation exists.
2. Verify every number in the article (body, tables, key-number boxes, FAQ, JSON-LD, alt text, chart labels) against out/*.json. List each mismatch.
3. Check the appendix reconciliation table against out/reconcile_2026.json and reconcile_2026.py, including that row 0 reproduces episode_hedges.json and that each row changes one stated ingredient. Check the prose conclusion.
4. Look for new bugs in the changed code (fetch_raw.py pass 3, split_check.py, the spike rule, daily mask, recent overlay) and unsupported claims.
Do not modify files. Rank findings BLOCKER / MAJOR / MINOR with file:line evidence and a concrete fix. End with a one-line verdict: ready to go to the editor as a draft PR, or not.
