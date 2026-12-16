# Codex adversarial review, round 1 (final report)

Extracted from `round1-full-log.txt` (the reviewer's last answer). Prompt: `round1-prompt.md`.

Do not publish this version. The principal publication blocker is a confirmed look-ahead error in universe selection. Several other implementation and interpretation problems require correction.

I reproduced the main and profitable-universe index, regime, hedge and episode outputs from the intermediate data, running the calculations in memory with writes disabled. They match the saved JSONs. That establishes reproducibility, not validity. No repository files were modified.

Paths below are relative to dispatch/2026-12-16-whats-left-after-beta/, unless otherwise stated.

1. BLOCKER — Future corporate actions determine historical universe membership.

Evidence: analysis/build_panel.py:17–22 constructs closes and dollar volume from back-adjusted prices. analysis/analyze.py:65–68 then uses those closes for the historical $1 eligibility test.

Undoing post-June-2026 split and dividend adjustments using the corpus’s adjustment ledgers gives these June 30 prices:

- BYND: stored $22.50; contemporaneous $0.75.
- ALIT: stored $11.20; contemporaneous $0.56.
- NFE: stored $18.155; contemporaneous $0.3631.
- MVIS: stored $4.905; contemporaneous $0.327.

BYND, ALIT and MVIS enter the actual 2026 Q1 portfolio; NFE enters Q2. BURU and VWAV also enter Q1 despite contemporaneous prices below $1.

Across the mapped panel, undoing subsequent adjustments changes 228 price-filter decisions and replaces ten names in the June 2026 top-3,000 candidate set. This is not a hypothetical concern.

Dollar-volume rankings have a related defect: future dividend adjustments reduce historical Close without changing Volume. The upstream implementation explicitly documents this in july-backtester/parquet_data/scripts/dividend_adjust.py:4–17.

Fix: Use contemporaneous unadjusted prices and actual dollar turnover for eligibility and liquidity ranking. Use total-return adjusted prices only for returns. Rebuild every annual universe and rerun every result.

2. MAJOR — The claimed universe-selection sequence is not implemented, and the survivorship reassurance is unsupported.

Evidence: index.html:94 says the analysis selects the 3,000 most-traded stocks and then links them to filings. In fact, analysis/build_panel.py:13 admits only securities already mapped to a CIK, with type CS or missing type. analysis/analyze.py:68 selects 3,000 from that prefiltered panel.

The actual universe is therefore the most-traded successfully mapped securities, not the most-traded US stocks followed by an accounting-data filter.

Furthermore:

- analysis/map_cik.py:53–59 retrieves CIK, SIC and type shortly before each security’s last bar.
- analysis/analyze.py:43–75 applies those identifiers and industry classifications to every historical rebalance.
- Missing security type is accepted; I counted 393 selected stock-years with type=None.
- The reported mapping rates are 4,010/9,729 = 41.22% for delisted files and 5,462/13,692 = 39.89% for listed files. These denominators include different mixtures of funds, warrants, units and stocks.

Those percentages do not establish index.html:181’s claim that dead companies are not under-represented.

Fix: Rank a point-in-time common-stock universe before linkage exclusions. Validate historical security-to-issuer intervals and SIC classifications. Report mapping and accounting coverage within comparable eligible common-stock cohorts, by year and delisting outcome. I did not establish a specific wrong CIK assignment; the existing mapping procedure does not establish that assignments are correct throughout each price history.

3. MAJOR — Missing terminal returns and observation-dependent portfolio weights undermine the performance claims.

Evidence: analysis/analyze.py:34–35 and 105–110 drop missing returns and calculate each day’s mean over whatever observations remain.

I counted:

- 258 Q1 stock/holding-year instances ending before the holding period ends, versus 130 in Q5.
- 56 internal missing-price days in Q1 and 66 in Q5.
- Seven Q1 daily returns above +300% discarded, versus zero in Q5.

These counts do not identify bankruptcies individually. They demonstrate asymmetric exposure to the missing-return treatment. The rule silently reallocates weights around missing observations and supplies no terminal payout or loss.

The caveat at index.html:180 acknowledges missing delisting returns, but does not make the CAGR comparison or “distress puzzle” inference reliable. Nor is every takeover premium necessarily omitted: some may already be reflected in the final traded price.

Fix: Reconcile terminal observations to corporate actions and liquidation or acquisition proceeds. Distinguish permanent exits from temporary gaps. Audit the seven discarded Q1 observations individually and report delisting-return sensitivity before presenting economic performance conclusions.

4. MAJOR — “First filing” is false, and the accounting discrepancy can change classifications dramatically.

Evidence: index.html:95 and 182 claim first-filed values. analysis/analyze.py:51–55 instead sorts eligible filings in descending filing-date order and takes the latest nonmissing value separately for each field.

I found 36 selected stock-years whose coverage differs from using the earliest available values for the selected fiscal period.

RDNT at the June 2014 rebalance is a concrete example:

- Filed March 17: operating income $43.603 million; interest $45.791 million; coverage 0.952×.
- Filed March 31: operating income $11.628 million; interest $0.086 million; coverage 135.209×.

The implementation chooses the latter. That is economically material, not rounding.

The filed-date filter does prevent using filings dated after the rebalance. This finding is not proof of future-restatement leakage. It is a false methodological description and an unresolved accounting-context problem. I also found 22 selected issuer/rebalance cases with filings dated on the rebalance day; date-only availability cannot establish availability before the assumed closing execution.

Fix: Choose and document an explicit first-report or latest-public-restatement policy. Preserve accession, period, tag and filing provenance for each selected value. Audit extreme revisions and cross-filing combinations. Apply an execution-compatible publication lag.

5. MAJOR — Individual-stock betas are incorrectly estimated when histories are incomplete.

Evidence: analysis/analyze.py:81–83 uses covariance based on the stock’s available observations but divides by SPY variance over the entire window.

Correct matched-observation OLS betas differ substantially:

- RIVN, June 2022: stored 3.565; matched-date beta 2.538; 159 observations.
- PHUN, June 2019: stored 4.932; matched-date beta 7.455; 155 observations.
- INFA-202511, June 2022, profitable universe: stored 2.364; matched-date beta 1.773; 169 observations.

There are 468 selected stock-years with incomplete prior-window return histories, including 209 in the profitable universe.

Fix: Estimate each beta using stock and benchmark returns on identical valid dates, with an intercept. Rerun the cross-sectional tests and beta diagnostics. The assertion that individual-stock beta controls “turn out to be too weak” cannot be separated cleanly from this implementation error.

6. MAJOR — The cross-sectional test mishandles rebalance weeks and includes an initial look-ahead observation.

Evidence: analysis/analyze.py:138–155 calculates full calendar-week stock returns, permits each membership period to extend six days beyond its stop, then resolves duplicate weeks with drop_duplicates.

Nine weeks belong to both annual membership periods: July 1, 2011; July 4, 2014; July 3, 2015; July 1, 2016; July 3, 2020; July 2, 2021; July 1, 2022; July 4, 2025; and July 3, 2026.

The earlier portfolio wins. These weeks are not counted twice in the final regression; they are assigned arbitrarily to the old characteristics and universe despite containing returns after the rebalance.

The first observation, July 2, 2010, is worse: the full week’s stock returns are regressed on characteristics selected on June 30, including returns before those characteristics were selected.

Omitting the ten transition/initial weeks changes the main cross-sectional result as follows:

- Observations: 847 to 837.
- Widening mean: −0.627% to −0.609%.
- Widening-minus-tightening t-statistic: −2.817 to −2.764.

This sensitivity does not overturn the result. It confirms a real implementation defect.

Fix: Define nonoverlapping, information-consistent return intervals. Either omit transition weeks consistently or construct daily characteristic portfolios and aggregate them. Do not use duplicate suppression as a rebalance rule.

7. MAJOR — The advertised before/after hedge comparison changes both sample and return definition.

Evidence: index.html:82 calls these the “same weeks.” They are not.

analysis/analyze.py:117–120 constructs the unhedged series as the difference between compounded weekly basket returns. Lines 349–352 construct the hedged series by compounding daily long-short residuals.

Unhedged results use 859 weeks; hedged results use 824. Widening observations fall from 86 to 82.

My matched-sample recomputation:

- All firms: unhedged −0.736%, rather than the published full-sample −0.703%.
- Profitable firms: unhedged −0.548%, rather than −0.516%.
- Using the same daily-spread compounding convention as the hedge gives −0.734% and −0.547%, respectively.
- Hedged results remain −0.280% and −0.463%.

Thus the broad conclusion survives this correction, but the claimed comparison is incorrectly specified.

Fix: Use identical dates and identical portfolio-return accounting before and after hedging. State capital and financing conventions if compounded long-short residuals are interpreted as returns.

8. MAJOR — “95% confidence intervals” mixes materially different inferential standards.

Evidence: analysis/analyze.py:160–162, 197 and 359 use independent-observation standard errors for regime means and contrasts. Episode intervals at lines 326–331 use daily standard deviation times the square root of the number of days. Only the time-series regressions use the Newey–West implementation at lines 165–172.

The headline profitable-firm result is not destroyed by a basic HAC correction. Regressing the monthly-reestimated SPY/IWM-hedged weekly series on regime indicators gives:

- Four-lag HAC widening mean: −0.463%.
- 95% interval: −0.731% to −0.195%.
- Widening-minus-tightening t-statistic: −3.93.
- At thirteen lags: interval −0.734% to −0.193%; contrast t = −3.78.

That is supporting evidence for an association. It does not address uncertainty from estimated hedge coefficients, selected windows or specification selection.

For the profitable Q4 2018 episode, a five-lag daily HAC calculation changes the SPY/IWM interval from approximately [−16.8, −1.2] to [−17.71, −0.20] points. Its apparent precision is fragile.

Fix: Use calendar-time HAC inference consistently and report block-bootstrap sensitivity that re-estimates the hedges. Separate conditional episode descriptions from inferential claims about selected episodes. Do not imply that all displayed intervals share the regression’s Newey–West treatment.

9. MAJOR — The preregistration account is inaccurate, and the headline remains selected after results.

Evidence: index.html:178 says the three advance robustness checks were profitability, clipping and a 2012 start. analysis/PREREGISTRATION.md:59–62 actually lists profitability, clipping and the largest-500/rest split. The 2012-start check is absent.

The document explicitly says portfolio hedges, episode windows, HYG-minus-IEF and the title decision were added after the main results were seen, at lines 64–76. Consequently, preregistering a profitable subsample does not preregister the later hedge-based headline test conducted within it.

The repository history available here first records this document in commit 6106355, alongside the completed draft. That does not independently substantiate the assertion that the original specification was committed before computation.

Five closely related hedges are not five independent replications. In 2011, the one- and two-year versions even use the same 209 observations.

Fix: Correct the robustness list. Provide independently timestamped original specifications if available. Label the promoted profitable/portfolio-hedge finding exploratory, report the complete specification family and validate it on an untouched sample.

10. MAJOR — Rule-based episode windows remain retrospective; regime robustness changes the question.

Evidence: analysis/analyze.py:281–290 finds SPY peaks and subsequent troughs inside manually chosen date ranges. This uses future prices to choose endpoints. A deterministic rule does not make those windows ex ante.

The hedge coefficients themselves use prior observations; I found no full-sample-beta leakage in the headline rolling-hedge implementation. However, the selected episode starts and stops were not knowable at the time.

Regime thresholds at lines 131–132 are full-sample percentiles. That is acceptable for a retrospective conditional description, but not a real-time signal. Moreover, the 2012-start run recalculates the widening threshold from 6.2bp to 6.0bp. With ties, it classifies 92/754 weeks, or 12.2%, as widening. It is therefore not simply the same test with the first two years removed.

Fix: Label episodes and regime classifications retrospective. Report fixed-calendar or independently dated event-window sensitivity. Hold thresholds constant when isolating start-date robustness, and disclose actual fractions when percentile ties change bucket sizes.

11. MAJOR — The title and conclusions claim identification the research does not provide.

Evidence: index.html:72, 77, 163, 168 and 171–173 assert a credit bet, losses that an index hedge cannot cover, and compensation for carrying credit risk.

What the calculations show is narrower: a selected coverage-sorted portfolio has a conditional association with spread changes after particular linear market controls.

They do not establish:

- That credit shocks caused the returns.
- That sector, commodity, duration or other shared exposures do not explain the residual.
- That no index hedge can reduce it.
- That the profitable result differs statistically from the all-firm result.
- That higher CAGR represents compensation for credit risk.

The profitable regression’s reported weekly intercept is only 0.001%. The 14.93% CAGR is an unconditional whole-sample result, not a return earned specifically “while credit is easy.”

Likewise, intervals crossing zero do not establish “no gap,” “no credit effect,” or “not credit events,” as asserted at lines 153 and 167.

Fix: Replace causal and universal claims with conditional-association language. Add relevant sector/rate controls and a formal comparison of subgroup effects. A defensible provisional title would be “Interest Coverage and Spread Sensitivity After Market Controls.”

12. MAJOR — The recent-period counterexample silently switches back to the control previously dismissed.

Evidence: index.html:118 says individual-stock controls are inadequate. Yet line 167’s recent-period “no credit effect” conclusion uses the cross-sectional rank coefficient, not the portfolio-level SPY/IWM hedge supporting the headline.

analysis/out/recent_overlay_profitable.json reports:

- Weakest fifth: −3.343% in broad-widening weeks.
- Strongest fifth: −2.590%.
- Their raw difference: −0.753%.
- Cross-sectional controlled rank slope: −0.248%, interval [−0.913%, +0.416%].

The quoted −0.25% is traceable, but it is a different estimand. An insignificant estimate also does not demonstrate absence of an effect.

Fix: Show the recent-period result using the same portfolio hedge, return definition and inferential method as the headline. Present the rank-slope result separately.

13. MAJOR — Several article numbers are wrong, mislabelled or unsupported.

The numerical exceptions I found are:

- index.html:96: “3,209 companies.” The output counts security filenames. I recomputed 3,183 unique CIKs across those 3,209 securities. Likewise, 1,156 is a count of delisted filenames, not a validated count of distinct companies. Fix the units and publish issuer counts.

- index.html:108: profitable Q1 median coverage “1.2 to 2.4 times.” analysis/out/universe_diagnostics_profitable.json contains 0.97× in 2021 and 2.36× in 2011. Correct the range to approximately 1.0–2.4×.

- index.html:163: profitable weak firms earn 14.9% “against 14.2% for the strongest firms.” The within-profitable Q5 CAGR is 14.31%; 14.19% belongs to all-firm Q5. Use 14.3%, or explicitly identify the cross-universe comparator. The chart has the same comparator ambiguity.

- index.html:151: “twenty to fifty days.” The six episode lengths are 108, 143, 65, 23, 195 and 74 trading days. Five exceed fifty.

- index.html:152: the beta sentence is corrupted and contains both an obsolete upper bound of +0.13 and the correct +0.20. The saved single-benchmark episode-beta range is −0.04 to +0.20. Replace the sentence.

- index.html:166: 2026 is described as the largest hedged gap of any episode. This is not true for every hedge: with the one-year SPY hedge, 2015–16 is −19.2 points versus −17.7 in 2026. Specify the hedge or qualify the comparison.

- index.html:185: “Friday to Friday over 859 weeks.” The initial basket week contains only July 1–2, 2010. The first hedged week starts Tuesday, March 1, 2011, and contains four days. Neither is a complete Friday-to-Friday return.

- index.html:178 and analysis/README.md:15 misidentify the 2012-start run as preregistered, as described above.

- index.html:152 attributes Covid losses to airlines, cruise lines and leveraged retailers. No saved holdings/contribution output establishes that attribution. Supply a constituent-level decomposition or remove it.

The other central numerical claims trace correctly to the saved outputs: the main regime means and intervals, five-hedge ranges, regression coefficients and t-statistics, episode-table dates and values, +125bp/+348bp/+8bp recent spread moves, growth endpoints, beta summaries, clipping result and reported 2012-start estimate. Their methodological qualifications above still apply.

14. MINOR — Chart geometry is acceptable, but labels misrepresent samples and dates.

Evidence: I inspected all three PNGs and analysis/charts.py.

There are no dual axes. The index chart identifies its logarithmic scale. The episode panels share limits, and the regime bars use a common zero baseline.

Specific defects remain:

- charts.py:122–123 prints hedged counts beneath both bars. The chart shows 83/659/82 weeks while the unhedged bars use 89/684/86.
- charts.py:131 rounds the widening threshold to “+6bp or more”; the implemented main threshold is +6.2bp.
- charts.py:48–50 compares profitable Q1 with all-firm Q5 without identifying the latter universe in its label.
- analyze.py:243 labels the final December 14 observation as December 18. analysis/out/index.json consequently contains a plotted date after publication, although the underlying return ends December 14.

Fix: Match samples, label both universes explicitly, retain the actual threshold and use actual final observation dates.

15. MINOR — The price-source attribution omits the 2026 provider transition.

Evidence: index.html:188 attributes prices to Norgate. The corpus maintenance code, july-backtester/parquet_data/scripts/polygon_daily_update.py:4–24, documents a Norgate freeze on April 22, 2026 and subsequent Polygon updates with dividend adjustments.

This does not establish incorrect returns. It means the stated provenance is incomplete, particularly for the current-period result.

Fix: Disclose the provider seam, adjustment process and data snapshot. Include input hashes and adjustment-ledger versions in the reproducibility record.

Ranked required fixes:

1. Rebuild historical eligibility and liquidity ranks from contemporaneous prices and turnover; rerun all outputs.
2. Validate historical security mappings, coverage exclusions and terminal returns.
3. Correct matched-date beta estimation, filing-selection provenance and rebalance-week handling.
4. Make hedge comparisons use identical samples and return definitions; remove partial-week inconsistencies.
5. Replace mixed inference with consistent HAC/bootstrap reporting and disclose specification selection.
6. Reframe the headline as an exploratory conditional association unless stronger identification and independent validation are supplied.
7. Correct every numerical, preregistration, chart-label and provenance error listed above.
