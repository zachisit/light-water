# Pre-registration: Junk Is a Bet on Spreads (long window)

Written 2026-12-16, before any long-window return was computed. The 3-year pilot (Dec 2023 to Dec 2026,
today's S&P 500 + Russell 2000 lists) had already been run, so the pilot thresholds below are not blind; the
long-window thresholds are new and were fixed without looking at returns.

## Question
Do stocks with weak balance sheets fall more than strong ones when credit spreads widen, and does that survive
controlling for market beta and size?

## Universe (rebuilt every year)
- Norgate US stocks, listed and delisted (survivorship-free daily prices, total return), linked to SEC filers by
  ticker-as-of-date through Polygon reference data. Common stocks only.
- Rebalance on the last trading day of June each year, 2010 to 2026. Hold to the next rebalance (last period ends
  at the last bar in the data).
- At each rebalance: at least 120 trading days of history in the prior year, a close of at least $1, then the 3,000
  largest by median daily dollar volume over the prior 63 trading days.
- Drop SIC 6000-6799 (banks, insurers, REITs, other financials) and names with no SIC.

## Balance-sheet measure
- Interest coverage = EBIT / |interest expense|, from the latest 10-K annual period that was filed on or before the
  rebalance date and ended no more than 15 months before it (SEC XBRL companyfacts, `filed` date = point in time).
- EBIT = OperatingIncomeLoss; if absent, pre-tax income from continuing operations + interest expense.
- Interest expense: first available of InterestExpense, InterestAndDebtExpense, InterestExpenseNonoperating,
  InterestExpenseDebt. Zero or not reported: excluded (coverage is undefined, and zero reported interest is not
  proof of no debt). *Amended 2026-12-16, still before any long-window return was computed, after the pilot review
  found zero-interest names with debt; the first draft set them to strongest.*
- Fifths by coverage at each rebalance. Q1 = weakest, Q5 = strongest.

## Returns
- Equal-weight daily returns within each fifth (daily-rebalanced), compounded to Friday-to-Friday weeks.
- A delisted stock simply stops contributing after its last bar (no delisting return is available).
- Daily returns above +300% treated as data errors (dropped). No other clipping in the main run.

## Credit spread for the long window
- Moody's Baa corporate yield minus the 10-year Treasury (FRED BAA10Y), weekly (Friday) level and change.
- BAA10Y is a proxy: an investment-grade-edge spread, not high yield, and not duration-matched. ICE BofA HY/CCC/IG
  OAS (FRED serves only 3 years) are used for the recent-period overlay only.

## Regimes (fixed now)
- Long window, by the weekly change in BAA10Y over the full sample:
  - Widening = top 10% of weekly changes; Tightening = bottom 10%; Quiet = the middle 80%.
- Spread-stress shading on charts: weeks when BAA10Y is at least 0.50 percentage points above its trailing
  52-week low.
- Recent overlay (Dec 2023 to Dec 2026), pilot definitions unchanged: Broad widening = HY +10bp or more and IG +3bp
  or more; Narrow widening = CCC +20bp or more with IG under +3bp; Tightening = HY -10bp or more; else Quiet.

## Tests
1. Average weekly return per fifth in each regime, with n and 95% confidence intervals (mean +/- 1.96 standard
   errors), and the Q1-Q5 difference with its own interval.
2. Time series: weekly Q1-Q5 regressed on the SPY weekly return and the weekly BAA10Y change (Newey-West, 4 lags).
   The BAA10Y coefficient is the spread sensitivity left after market beta.
3. Cross-section (the deciding test): each week, regress stock returns on the weakness rank (0 = strongest,
   1 = weakest within the year's universe), the stock's market beta (252-day daily beta to SPY at the rebalance)
   and log dollar volume (size). The weekly weakness coefficient is the return of a beta- and size-neutral
   weak-minus-strong portfolio. Report its regime averages and its slope on the BAA10Y change. The thesis survives
   only if this coefficient is still significantly more negative in Widening than in Tightening weeks.

## Robustness (reported whatever they show)
- Daily returns clipped at +/-40% (pilot convention).
- Coverage sort restricted to profitable firms (EBIT > 0), so "weak" means indebted rather than loss-making.
- Same split inside the largest 500 and the rest of the universe.

## Amendment 2 (16 Dec 2026, after the main results above had been seen)
The article's framing was revised the same day (light-water issue #15): the beta test decides the thesis and the
title. Added, after seeing the results of the tests above, so these are not blind:
- Episode gaps before and after hedging the weak-minus-strong portfolio's own beta to SPY, IWM, and SPY + IWM, with
  betas estimated on the 252 or 504 trading days before each episode, 95% intervals and the full path (running
  minimum and maximum), not one end date.
- Episode windows by rule: the S&P 500 (SPY) closing peak to the following trough within 2011, 2015-16, Q4 2018,
  early 2020 and 2022; 2026 runs from the ICE HY spread low on 28 Aug 2026 to the last bar.
- Weekly weak-minus-strong gap by regime after the same hedges, with betas re-estimated each month on prior data.
- A high-yield proxy, HYG minus IEF weekly return, alongside BAA10Y.
Title rule (fixed by the brief before these were run): "Junk Is a Bet on the Market, Not on Spreads" if the
beta-adjusted gap disappears across episodes; "What's Left After Beta" if a gap remains; "Junk Is a Bet on Spreads"
only if it holds up in several episodes.

## Amendment 3 (16 Dec 2026, corrections after an adversarial review; all results rerun)
These fix implementation errors and departures from the text above. None changes a threshold or a test:
- Eligibility. The $1 floor and the dollar-volume rank now use prices as traded (Polygon/Massive unadjusted daily
  bars, re-fetched under earlier tickers after renames). The first run used back-adjusted closes, which overstate
  past prices of stocks that later reverse-split. Where no unadjusted history matches the security (10% of the
  liquid set in 2010, under 1% from 2023), the adjusted close with later splits undone is used instead (`fetch_raw.py`).
- Filing date. "Filed on or before the rebalance date" is now strictly before it, so a 10-K filed on rebalance day is
  not used. EBIT and interest come from the first filing for the latest fiscal year that reports both. The first run
  took the latest filing, contrary to the article.
- Stock betas (test 3) are matched-date OLS. The first run divided by full-window SPY variance even when a stock had
  fewer observations.
- Weekly cross-sections (test 3) skip weeks that straddle a June rebalance.
- Confidence intervals for tests 1 and 3 and the hedged regime table: Newey-West, 4 lags, on the full weekly series
  (instead of mean +/- 1.96 iid SE). Before/after-hedge comparisons use identical weeks.
- Regime thresholds are fixed on the full Jul 2010 to Dec 2026 window for every run, including the 2012-start check.
- The 2012-start run and a -30% delisting-return run are extra sensitivity checks, not pre-registered.

Round-2 corrections (same day): the rebuilt fallback price now undoes later splits by dividing by the split ratio
(the first version multiplied) and also undoes cash dividends; it is checked against rows with real unadjusted bars
(`out/raw_fallback_validation.json`). Reverse splits that the price files did not adjust for after the 22 Apr 2026
seam are repaired (`split_check.py`). The +300% rule above is narrowed: a gain above +300% is dropped only if the
next close is back within 1.5x the pre-jump close; no held stock-day met that test. The hedge tests applied to the
profitable subsample belong to Amendment 2 (added after results), not to the pre-registered robustness list.

Round-3 corrections (same day): the rebuilt price no longer undoes splits that the price files never applied
(those found by `split_check.py`); rebuilt dollar volume uses the corpus close x volume directly, which is already
as traded (99.5% within 20% of Polygon unadjusted dollar volume). A one-day spike, if ever found, is held flat on the bad
day and given the combined two-day move on the next, so its weight is kept. Files that splice a non-common
instrument onto common stock have that history dropped, listed with sources in `corporate_action_overrides.csv`
(Otelco's IDS units before its May 2013 bankruptcy exchange). The rebuilt screen prices skip only the post-seam
unapplied splits that `analyze.py` repairs.
