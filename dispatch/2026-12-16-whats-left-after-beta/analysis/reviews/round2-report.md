# Codex adversarial review, round 2 (final report)

Extracted from `round2-full-log.txt` (the reviewer's last answer). Prompt: `round2-prompt.md`.

**Not ready for publication.** The rewrite fixes several important errors, but the price-screen fallback introduces another publication blocker.

I reproduced all ten main-run outputs, all ten profitable-universe outputs, and all seven reconciliation rows in memory. They match the saved JSONs. I inspected all three PNGs and their plotting code. No files were modified.

Paths below are relative to `dispatch/2026-12-16-whats-left-after-beta/`.

1. **BLOCKER — The split-only fallback applies split adjustments in the wrong direction.**

   In [fetch_raw.py:86](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/fetch_raw.py:86), `k = split_from / split_to`. Lines 113–118 multiply the already-adjusted historical close by this factor. To undo that adjustment, they must **divide** by it. A reverse split therefore inflates historical prices again instead of recovering their contemporaneous prices. The provider confirms that `split_from > split_to` denotes a reverse split. [Massive documentation](https://massive.com/docs/rest/stocks/corporate-actions/reference-splits?auth=login)

   This affects the supplied data and actual selected holdings:

   | Selected holding | Rebalance | Saved “raw” price | Recorded factor | Price after reversing the direction, using that same factor |
   |---|---|---:|---:|---:|
   | WWR, Q1 | June 2012 | $22,320,000 | 6,000 | $0.62 |
   | ASXC-202408, Q1 | June 2017 | $119.99 | 13 | $0.71 |
   | GPUS, Q1 | June 2022 | approximately $186.7 billion | approximately 820,443 | $0.277 |
   | QVCGA, Q2 | June 2024 | $1,575 | 50 | $0.63 |

   **888 selected stock-years use the fallback. Reversing its own recorded factors makes 19 selected stock-years fail the $1 screen.** These are direction-only calculations, not independently validated contemporaneous prices: split-history completeness and dividend adjustments still need checking.

   There is also an unfixed component of round 1: lines 129–131 reuse dividend-adjusted dollar turnover, and lines 75–77 explicitly retain dividend adjustments in fallback prices. Thus future distributions still affect historical screening.

   **Fix:** invert the factor, validate and deduplicate corporate-action histories across ticker changes, remove dividend adjustments from screening inputs, and reject unverifiable fallback records. Rebuild every universe and rerun all outputs and charts.

2. **MAJOR — The reconciliation does not start from the study’s actual hedge, and several comparisons change multiple ingredients.**

   Every displayed table cell at `index.html:198–204` matches `out/reconcile_2026.json`. The problem is what those numbers represent.

   [reconcile_2026.py:98](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/reconcile_2026.py:98) applies the selected June 2026 holdings retrospectively throughout the beta-estimation history. **210 of its 252 estimation observations precede that sort.** The main study instead estimates beta from the annual strategy’s actual historical memberships (`analyze.py:150–156, 304–308`).

   Consequently:

   | Baseline | SPY/IWM betas | 2026 hedged gap |
   |---|---|---:|
   | Actual study | 0.1884 / 0.5209 | −16.978 points, reported −17.0 |
   | Appendix “This study” | 0.05 / 0.67 | −16.5 points |

   The appendix also includes August 28 in estimation, whereas the main study excludes it (`reconcile_2026.py:84`; `analyze.py:305`).

   Its row comparisons are:

   | Row | What actually changes |
   |---|---|
   | Clipped June 2026 | Clipping only, relative to appendix baseline. |
   | Today’s lists | Membership restriction and consequent re-sorting; valid as a universe comparison. |
   | December 2023 sort | Accounting date **and** price/liquidity screen date, eligibility and membership. Not accounts alone. |
   | December 2023 plus lists | Adds the list restriction to the preceding December setup. |
   | December 2023 plus lists, clipped | Adds clipping to that setup. |
   | Pilot’s own baskets | Multiple remaining differences, including price source/return basis and fundamental-selection policy. |
   | Two hedge columns | Change benchmark specification **and** compounding versus summation, not merely portfolio versus individual-fifth beta estimation. |

   The narrow conclusion that membership and sorting choices matter substantially is supported. “The difference is the sort, not the hedge” and “our data also show no hedged gap” at `index.html:168` overstate the reconciliation. The closest reconstruction produces **+4.5/+3.9 points**, versus the pilot’s **−0.9/−1.7**: a remaining **5.4/5.6-point discrepancy**.

   **Fix:** begin with the exact main-study baseline; explicitly separate historical versus fixed-membership beta estimation; hold screening membership fixed when isolating accounting vintage; hold benchmark and return arithmetic fixed when comparing hedge construction. Describe the remaining pilot discrepancy rather than declaring it reconciled.

3. **MAJOR — The recent overlay still has incorrect time alignment and HAC inference.**

   [analyze.py:371–382](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/analyze.py:371) joins stock and spread observations by their actual last observation dates. Their holiday calendars differ. Four otherwise available stock weeks disappear:

   - July 3, 2025
   - April 2, 2026
   - June 18, 2026
   - July 2, 2026

   The corresponding ICE observations are labelled the following Friday.

   Next, the code filters to each regime and applies Newey–West to that compressed sequence. “Lag one” therefore means the previous occurrence of that regime, potentially months earlier—not the previous calendar week. Calling this “approximate” does not make it the same inferential method as the headline.

   As an illustration, using regime-dummy HAC on the **existing joined sample**, the profitable broad-widening interval changes from approximately **[−1.186%, −0.001%]** to **[−1.090%, −0.097%]**, with the same −0.594% mean. This illustration does not yet restore the four omitted weeks.

   **Fix:** join by weekly period, preserve calendar spacing, and estimate all regime means jointly using regime indicators. Rerun the recent overlay and replace its intervals.

4. **MAJOR — Listing discarded gains is not an audit; legitimate extreme returns are still removed.**

   `analyze.py:53–55` drops every daily gain above 300%. `index.html:181` calls them likely data errors and says the downward bias is slight.

   `out/universe_summary.json:21–26` records TBRA’s September 20, 2016 move from $4.74 to $38.91. This coincides with an actual acquisition announcement offering $28.35 cash plus contingent consideration—not an unexplained adjustment discontinuity. [Tobira’s SEC filing](https://www.sec.gov/Archives/edgar/data/1311596/000119312516714192/d249853d8k.htm)

   Other discarded dates coincide with major clinical announcements: MCRB on August 10, 2020 and SRRK on October 7, 2024. [Seres SEC filing](https://www.sec.gov/Archives/edgar/data/1609809/000119312520216509/d941995d424b5.htm), [Scholar Rock announcement](https://investors.scholarrock.com/news-releases/news-release-details/scholar-rock-reports-apitegromab-meets-primary-endpoint-phase-3/)

   Restoring the corpus returns for just those three dates raises Q1 CAGR from **12.270% to 12.629%**. That is a sensitivity calculation, not a completed validation of all extreme observations.

   Missing terminal proceeds also remain unresolved. The −30% run is useful, but it neither reconstructs acquisition/liquidation outcomes nor tests the promoted profitable result under that sensitivity. “Leaves out takeover premiums” is too categorical: premiums can already appear in traded prices.

   **Fix:** investigate all 11 observations individually; retain verified market moves and repair confirmed adjustment errors. Reconcile terminal proceeds and run the terminal-return sensitivity for both universes.

5. **MAJOR — Several conclusions still exceed the evidence, and one significance claim directly contradicts the JSON.**

   - `index.html:77,151,215` says no all-firm episode is statistically clear. But `out/episode_hedges.json:420–429` reports **Covid, SPY/IWM two-year hedge: +13.0 points, 95% interval [+2.5, +23.6]**. It is positive rather than the hypothesized negative gap, but it is statistically distinguishable from zero under the reported calculation.
   - `index.html:153` says profitable firms had “no gap” in 2011 and 2022. The 2022 estimates range from **−0.7 to +5.3 points**, with wide intervals. That supports imprecision, not equivalence to zero.
   - `index.html:169,208` treats 2026 as an exception that beta cannot explain while acknowledging an interval containing zero. No formal earlier-versus-2026 contrast establishes that exception.
   - `index.html:180` calls portfolio hedging “stricter.” These are different estimands and control procedures, not nested tests with an established ordering.
   - The title is improved, but `index.html:72,77,217` still presents the profitable **hedged** result as an advance-registered check. The subsample was specified in advance; the promoted hedge test was added after results, as `PREREGISTRATION.md:64–73` acknowledges.
   - The claim of a pre-computation **commit** remains unsubstantiated by available history. The first commit containing the document, `6106355`, also contains the completed draft.

   **Fix:** distinguish exploratory hedge findings from the originally specified subsample, report the positive Covid exception, replace “no gap” with uncertainty language, and avoid claiming differences between periods or groups without testing those differences.

6. **MAJOR — Historical issuer/security linkage remains unvalidated.**

   The revised description at `index.html:94,182` correctly acknowledges selection among linked securities and removes the unsupported mapping-rate reassurance.

   The underlying limitations remain: `map_cik.py:50–59` obtains identity and industry near the last trade; `analyze.py:69–70,115–119` applies them historically; `build_panel.py:13` still admits missing security types.

   This does **not** establish a particular incorrect issuer mapping. It means the promised point-in-time common-stock universe is not demonstrated.

   **Fix:** validate security-to-issuer and industry intervals, resolve missing security types, and report comparable coverage by year and delisting outcome. Retain the revised caveat until that work is complete.

7. **MINOR — The first “matched” hedge week still contains different daily observations.**

   `analyze.py:165–173,349–360` matches weekly labels after compounding. In the week ending **March 4, 2011**, unhedged returns include February 28–March 4; every hedge includes only March 1–4.

   Thus 824 shared week labels do not establish identical return intervals. The broader accounting inconsistency is fixed, but this boundary defect remains.

   **Fix:** apply a common daily mask before weekly aggregation, or omit the first incomplete hedge week.

8. **MINOR — “First filing” remains an inaccurate shorthand, and filing provenance is incomplete.**

   `analyze.py:79–87` now correctly excludes rebalance-day filings and selects the earliest **usable** row. RDNT’s June 2014 selection is repaired: coverage **0.952218**, filed **March 17, 2014**.

   But the code can skip the first filing when interest is missing or zero. I found two selected cases where it uses a later filing date: IMGN at June 2017 and PLL at June 2022. Accordingly, `index.html:95,183` should not say unconditionally that later restatements are ignored.

   Also, `build_fundamentals.py:22–31,50–52` joins by fiscal end and filing date and discards accession and period-start identifiers. It does not rigorously establish that both facts came from one accession and matching accounting contexts.

   **Fix:** say “first eligible filing reporting both required values,” preserve accession and full period provenance, and validate matching contexts.

9. **MINOR — Stale structured data and a few labels remain.**

   The numerical exceptions are below. The chart geometry itself is sound: shared scales, appropriate baselines, a labelled logarithmic index scale, and correctly plotted JSON values.

   The old chart defects—wrong counts under unmatched bars, rounded spread threshold, ambiguous all-firm comparator and future endpoint—are repaired. Remaining presentation issues:

   - `charts.py:71,108,134` still credits only Norgate for prices; the PNGs omit the Massive extension disclosed in the article.
   - `charts.py:105,131` overgeneralizes the effect of hedging. Some episode gaps grow, and the profitable weekly gap does shrink, just less.
   - The episode chart displays three one-year hedges; the table covers five. The two-year Covid exception must not be lost in the accompanying narrative.

   **Fix:** update chart source lines and use descriptive titles such as “Hedging reduces the average widening-week gap more in the all-firm universe.”

The **number audit** found the following mismatches or unsupported numerical descriptions. Signed gaps below follow the JSON convention, weakest minus strongest.

| Article location and sentence | Saved value / correction |
|---|---|
| `index.html:32`, structured FAQ: “lost **0.70%** … interval **0.22% to 1.18%**” | `regime_returns.json`: **−0.690%**, interval **[−1.113%, −0.267%]**. Write loss **0.69% [0.27%, 1.11%]**. |
| `index.html:32`: hedge “to **0.28%** a week” | One-year SPY/IWM in `regime_hedged.json`: **−0.269%**, hence **0.27%** loss. |
| `index.html:32`: profitable “**0.46%** … interval **0.21% to 0.71%**” | `regime_hedged_profitable.json`: **−0.471%**, interval **[−0.739%, −0.202%]**. Write **0.47% [0.20%, 0.74%]** loss. |
| `index.html:32`: weakest CAGR “**12.0%**” | `index.json`: **12.27%**, hence **12.3%**. |
| `index.html:32`: profitable weakest CAGR “**14.9%**” | `index_profitable.json`: **14.72%**, hence **14.7%**. |
| `index.html:77,151,215`, also structured FAQ: “none” / “no single episode is statistically clear” | Covid two-year SPY/IWM: **+13.0 [2.5, 23.6] points**. Qualify the statement by hedge and direction. |
| `index.html:153`: “2011 and 2022 left no gap” | Profitable 2022 hedges: **−0.7 to +5.3 points**; no equivalence test. |
| `index.html:168`: December 2023 sort plus today’s lists shows “no hedged gap” | `reconcile_2026.json`: **+5.2/+4.6**, or **+4.5/+3.9** with clipping. Say no *negative point-estimate gap*, not zero gap. |
| `index.html:79,127`: “same 824 weeks before and after” | Count is correct; the first week has **five versus four daily returns**. |
| `index.html:72,120,172,215`: “half or more” across the hedge family | The two-year SPY hedge changes **−0.723% to −0.368%**, a **49.1%** reduction. “About half or more” is accurate. |

The profitable recent interval ending at **0.00%** (`index.html:167`) is legitimate rounding of **−0.001%**, not a transcription error; its calculation is nevertheless defective as described above.

**All seven appendix rows match their JSON values.** The remaining substantive numerical claims in the body, episode table, chart labels/alt text and visible FAQ match the saved outputs or their rounding/arithmetic: counts, growth endpoints, CAGRs, coverage and beta summaries, regime means, regression coefficients/t-statistics, episode dates/durations/ranges, spread changes, path minimum, and sensitivity estimates. Matching those outputs does not cure their input or methodological defects.

For completeness, the disposition of **every round-1 finding** is:

| Round-1 finding | Status | Evidence |
|---|---|---|
| 1. Future-adjusted screening prices | **Partly fixed; still BLOCKER** | Direct raw bars repair the named June 2026 examples; fallback direction and retained dividends remain wrong (`fetch_raw.py:86,113–131`). |
| 2. Universe sequence and survivorship reassurance | **Partly fixed** | Description corrected (`index.html:94,182`); historical mapping/type validation unchanged. |
| 3. Terminal returns and observation-dependent weights | **Partly fixed** | Daily reweighting disclosed; −30% sensitivity added; actual terminal outcomes and extreme-return audit unresolved (`analyze.py:53–65,150–156`). |
| 4. First filings and same-day availability | **Partly fixed** | Strict-before filter and RDNT repaired; first-*usable* qualification and accession provenance remain (`analyze.py:74–87`). |
| 5. Stock-beta denominator mismatch | **Fixed** | Matched-observation covariance/variance implemented (`analyze.py:91–98,124–125`). |
| 6. Rebalance-straddling cross-sectional weeks | **Fixed** | Entire weekly interval must fit within one membership period; duplicate suppression removed (`analyze.py:195–215`). |
| 7. Before/after hedge sample and accounting | **Partly fixed** | Common accounting and weekly labels implemented; initial daily interval still mismatches (`analyze.py:349–360`). |
| 8. Inconsistent confidence intervals | **Partly fixed** | Main regime-dummy HAC and episode HAC implemented; recent overlay compresses time; hedge-estimation uncertainty not propagated (`analyze.py:229–247,375–385`). |
| 9. Preregistration account and selected headline | **Partly fixed** | Robustness list corrected; amendments disclosed; promoted hedge result remains exploratory and pre-run commit claim unverified. |
| 10. Retrospective episodes and moving regime thresholds | **Partly fixed** | Retrospective selection disclosed; thresholds fixed across runs (`analyze.py:187–190`); independent/fixed-calendar episode sensitivity absent. |
| 11. Identification and causal overstatement | **Partly fixed** | Title and explicit causality caveat improved; zero-effect and 2026-exception claims remain unsupported. |
| 12. Recent-period estimand switch | **Partly fixed** | Portfolio hedge now included; calendar alignment and inference still need correction. |
| 13. Numbers, units and unsupported attribution | **Partly fixed** | Original body count/range/comparator/duration/beta/attribution errors repaired; structured FAQ is stale and new significance contradiction remains. |
| 14. Chart samples, labels and dates | **Fixed for the original four defects** | `charts.py:48–50,112–134`; actual final index date now December 14 (`analyze.py:288–295`). Remaining chart qualifications listed above. |
| 15. Provider transition omitted | **Fixed in article/README** | `index.html:190` identifies the April 22 seam and Massive extension; PNG source footers still need updating. |

**Verdict: not publishable as a draft for the editor until the blocker is corrected, outputs are rerun, and the major reconciliation, inference and interpretation findings are addressed.**
