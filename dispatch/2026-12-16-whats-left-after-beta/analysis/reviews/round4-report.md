# Codex adversarial review, round 4 (final report)

Extracted from `round4-full-log.txt` (the reviewer's last answer). Prompt: `round4-prompt.md`.

**Not ready for the editor yet: one MAJOR finding remains.** The false Otelco gain is corrected, but its pre-bankruptcy stock-and-debt units still enter the common-stock universe.

I reproduced **all 60 analysis outputs across six specifications and all nine reconciliation rows in memory**; they match the saved JSONs. I inspected the three charts and social preview. No files were modified. Paths below are relative to `dispatch/2026-12-16-whats-left-after-beta/`.

1. **MAJOR — Otelco’s return correction does not resolve the known security-type error.**

   [analyze.py:59](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/analyze.py:59) replaces one return with −0.33%; it does not separate the instruments. The reproduced membership still includes **OTEL-202103 in Q1 from June 29, 2012 through June 28, 2013**, with positive EBIT and coverage of **0.994**.

   The old traded instrument bundled common shares and subordinated debt. The old shares were extinguished; the debt component received the new shares. Thus −0.33% is a continuity calculation for the **bundled investment**, not the return of the extinguished common shares. [Otelco’s SEC-filed announcement](https://www.sec.gov/Archives/edgar/data/1288359/000118811213001680/ex99-2.htm)

   This conflicts with “Common stocks only” in [PREREGISTRATION.md:13](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/PREREGISTRATION.md:13). [build_panel.py:13](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/build_panel.py:13) applies the later common-stock classification to the entire history.

   **Fix:** exclude the IDS history from common-stock eligibility and returns; treat the new common shares as a separate security with their own history requirement. Rerun both universes and sensitivities. This is the specific demonstrated error from round 3, separate from the general linkage validation deferred to follow-up.

2. **MINOR — Pass 3 now trusts historical split flags that the return repair deliberately excludes.**

   [fetch_raw.py:131](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/fetch_raw.py:131) imports **every** flagged split into `UNADJ`. In contrast, `analyze.py:55` restricts repairs to dates from April 22, 2026 onward because earlier Norgate history is treated as adjusted.

   The ledger contains two earlier flags: **AIRT, June 2019**, and **BRBS, August 2017**. [split_check.py:42](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/split_check.py:42) accepts the first qualifying nearby move, rather than establishing that an adjustment is absent. BRBS’s matched move is August 29, fifteen calendar days after the recorded split.

   This inconsistency reaches BRBS’s rebuilt June 2017 screen. I found no demonstrated held-portfolio effect: BRBS is excluded as financial, and AIRT uses direct prices.

   **Fix:** use one consistently validated adjustment ledger. Restrict automatic exclusions to the post-seam events unless earlier exceptions are independently verified.

3. **MINOR — The spike repair fixes the reversal leg but changes portfolio weights on the first day.**

   [analyze.py:67](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/analyze.py:67) replaces the first return with `NaN`; `baskets()` at line 170 then excludes that stock from the equal-weight average. The combined move enters the following day. `reconcile_2026.py:37` duplicates this behavior.

   A two-stock example demonstrates the difference: repair **100 → 500 → 100**, while the other stock gains 10% each day. Current code produces basket returns of **10%, 5%**, or **15.5% compounded**. Carrying the repaired stock unchanged on day one produces **5%, 5%**, or **10.25%**.

   **No currently held observation triggers the rule**, so this does not change the saved results.

   **Fix:** retain the stock’s weight—for example, assign zero on the erroneous first day and the combined return on the second—or repair prices and recompute returns consistently.

4. **MINOR — Three numerical descriptions remain stale.**

   | Location | Published | Output-supported correction |
   |---|---|---|
   | [index.html:152](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/index.html:152), profitable single-benchmark, one-year beta range | **−0.03 to +0.19** | **−0.04 to +0.19**. Q4 2018 IWM is −0.04 in `episode_hedges_profitable.json:278`. |
   | [index.html:135](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/index.html:135), episode-chart alt text, all-firm 2015–16 | **−11 to −19** | The chart’s three one-year hedges span **−11.9 to −18.8**: approximately **−12 to −19**. −11.4 belongs to the two-year hedge shown only in the table. |
   | Same alt text, profitable Q4 2018 | **about −7 to −9** | The displayed one-year hedges span **−7.8 to −8.8**: approximately **−8 to −9**. −7.0 belongs to the two-year hedge. |

   **Fix:** update the beta bound and derive chart alt-text ranges from the chart’s actual hedge subset.

The disposition of the previous findings is:

| Previous finding | Status | Evidence |
|---|---|---|
| R3 #1 / R2 #1: fallback split reconstruction | **Partly fixed** | The demonstrated AIFC error is fixed: June 2021/2025 screening prices are now **$7.80/$7.245**. The historical-flag inconsistency above remains. |
| R3 #2 / R2 #4: extreme returns and terminal sensitivity | **Partly fixed** | False Otelco gain removed; security separation remains outstanding. Legitimate extreme gains remain included, and both delisting sensitivities reproduce. |
| R3 #3: fallback liquidity reconstruction | **Fixed** | `fetch_raw.py:162–168` uses corpus dollar volume over the daily window without the erroneous rebalance-date dividend divisor. Article line 186 discloses **99.5% within 20%** validation. |
| R3 #4 / R2 #8: eligible filing and accession provenance | **Fixed for the requested caveat standard** | Article line 185 explicitly identifies fiscal-end/filing-date matching and unvalidated same-document/accounting-period provenance. |
| R3 #5 / R2 #5: interpretation and chart wording | **Fixed** | Article lines 129, 151–153, 178–180 and 213 distinguish uncertainty, exploratory tests and unresolved attribution; `charts.py:105` removes the false “not profitable ones” title. |
| R3 #6: spike reversal repair | **Partly fixed** | Reversal-leg loss removed; first-day portfolio reweighting remains, as described above. |
| R2 #2: reconciliation baseline and confounded comparisons | **Fixed** | All nine rows reproduce; comparisons and reference endpoint are now properly distinguished. |
| R2 #3: recent-overlay alignment and HAC | **Fixed** | `analyze.py:387–404`; reproduced overlay has **155 consecutive weeks**, with seven-day spacing and joint regime-dummy inference. |
| R2 #6: historical issuer/industry linkage | **Fixed for the requested caveat standard** | Article line 184 honestly describes last-trade identity/industry linkage and the limitations of the coverage denominator. |
| R2 #7: initial daily hedge mismatch | **Fixed** | `analyze.py:373` applies the common daily mask before aggregation; main comparisons start March 1, 2011. |
| R2 #9 and R3 numerical/presentation leftovers | **Partly fixed** | Split count is correctly **53 reverse plus one forward**; “about half” is appropriate; `wordCount:4609` exactly matches the rendered article. Three small discrepancies remain above. |

The separate preregistration commit is also verified: **ba11b2a** contains the preregistration and mapping code, rather than the completed draft.

The remaining research numbers in the body, key boxes, FAQs, JSON-LD, episode table, chart labels and alt text agree with the outputs at their stated precision, apart from the three discrepancies listed above. Numerical agreement does not resolve the Otelco universe error.

The appendix passes its computational and transcription checks. **All 63 data cells match `reconcile_2026.json`.** Row 0 reproduces `episode_hedges.json`: **1,367 names, 252 estimation days, 74 episode days, SPY/IWM betas 0.19/0.52, unhedged −24.7 points, SPY/IWM-hedged −17.0, and SPY-only −17.4.**

| Comparison | Ingredient changed |
|---|---|
| Row 1 versus 0 | Fixed June 2026 membership during estimation |
| Row 2 versus 1 | Clipping |
| Row 3 versus 1 | Current-list restriction and consequent re-sorting |
| Row 4 versus 1 | Accounting vintage, retaining the June 2026 screen; accounting eligibility losses disclosed |
| Row 5 versus 4 | June 2023 screening inputs |
| Row 6 versus 5 | Current-list restriction |
| Row 7 versus 6 | Clipping |
| Final pilot row | Explicitly labelled reference with several remaining differences |

The prose conclusion is supported: accounting vintage changes the SPY/IWM estimate by **14.6 points**, current-list restriction by **5.8 points** in the June 2026 comparison, while clipping and fixed-versus-actual membership change it by less than a point. Remaining discrepancies are **5.5 points** for SPY/IWM, **5.4** for SPY-only sums and **5.6** for the pilot method. The article now correctly presents price-source and accounting-data differences as untested explanations.

**Verdict: not ready to go to the editor as a draft PR.**
