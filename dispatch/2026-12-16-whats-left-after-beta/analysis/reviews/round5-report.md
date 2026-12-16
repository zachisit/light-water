# Codex adversarial review, round 5 (final report)

Extracted from `round5-full-log.txt` (the reviewer's last answer). Prompt: `round5-prompt.md`.

**No BLOCKER or MAJOR findings remain.** Two MINOR cleanup items remain below.

I reproduced **all 60 analysis outputs across six specifications and all nine reconciliation rows**, using the supplied intermediate data with writes disabled. All matched their saved JSONs. I inspected the three charts and social preview. No files were modified.

Paths below are relative to `dispatch/2026-12-16-whats-left-after-beta/`.

1. **MINOR — A few numerical descriptions remain stale or imprecise.**

   | Location | Published | Correction and evidence |
   |---|---|---|
   | [index.html:114](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/index.html:114) | Tightening-week gap **0.40%** | The reported long-short series is **0.394% → 0.39%**, in `analysis/out/regime_returns.json:157`. The difference between separately compounded fifths rounds to 0.40%, but that is not the series underlying the accompanying interval. |
   | [index.html:117](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/index.html:117) | Cross-sectional contrast **t = −2.87** | **−2.86**, in `analysis/out/regime_returns.json:242`. |
   | [index.html:122](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/index.html:122), regime-chart alt text | Unhedged tightening **+0.42%** | **0.414% → +0.41%**, in `analysis/out/regime_hedged.json:7`. |
   | [index.html:127](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/index.html:127) | Same **+0.42%** | Same correction: **+0.41%**. |
   | [index.html:103](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/index.html:103), index-chart alt text | “fell behind from **2022**” | Imprecise if describing the plotted index levels: the weakest remains above the strongest throughout 2022. Its first subsequent weekly crossing below is **28 April 2023**, **567.72 versus 572.31** (`analysis/out/index.json:4019`). Say “lost ground during 2022 and fell below the strongest in 2023.” |

   **Fix:** make these text substitutions. No analytical rerun is needed.

   I found no other numerical mismatches in the body, key-number boxes, tables, FAQ, JSON-LD or chart labels. The JSON-LD **wordCount of 4,637** matches the rendered article. The three numerical descriptions identified in round 4 are corrected.

2. **MINOR — Reconciliation row 5 understates what its screen-date change includes.**

   [index.html:206](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/index.html:206) calls this the “June 2023 price and liquidity screen.” However, `analysis/reconcile_2026.py:74–78` also moves the **120-observation history requirement** to that screening date.

   This is a coherent screen-vintage comparison, not a computational failure, but the label should describe its full scope.

   **Fix:** write “June 2023 eligibility screen: history, price and liquidity.” Apply the same wording to the script’s row description.

The disposition of round 4 and inherited findings is:

| Previous finding | Status | Evidence |
|---|---|---|
| **R4 #1: Otelco’s non-common-stock history** | **Fixed** | `analysis/analyze.py:53–57` removes pre-exchange closes before computing returns; lines 119–126 apply the history requirement to the remaining common-stock history. Reproduced memberships contain no Otelco IDS observations. Article line 183 explains the exclusion honestly. |
| **R4 #2 / R3 #1: inconsistent split ledger in fallback reconstruction** | **Fixed** | `analysis/fetch_raw.py:131–132` now uses the same post-seam events as `analysis/analyze.py:59`. Earlier AIRT/BRBS flags remain in the audit ledger but no longer drive fallback exclusions. AIFC’s rebuilt June 2021/2025 prices remain **$7.80/$7.245**. |
| **R4 #3 / R3 #6: spike-day reweighting and reversal leg** | **Fixed** | `analysis/analyze.py:67–70` and `analysis/reconcile_2026.py:37–39` retain zero return on the first day and the combined move on the second. The prior two-stock counterexample now produces **5%, 5%**, or **10.25% compounded**. No held observation triggers the rule. |
| **R4 #4: profitable-beta bound and episode alt-text ranges** | **Fixed** | Article lines 135 and 152 now use **−0.04**, **−12 to −19**, and **−8 to −9**, matching the relevant hedge subsets. New transcription leftovers are listed above. |
| **R3 #3: fallback liquidity reconstruction** | **Fixed** | `analysis/fetch_raw.py:161–169` uses corpus dollar volume directly. Validation output and article line 186 agree on **99.5% within 20%**. |
| **R2 #4: extreme returns and terminal sensitivity** | **Fixed for the reported treatment** | Legitimate extreme gains remain included; both −30% delisting specifications reproduce. Article lines 162 and 182 disclose the sensitivity and absence of actual terminal payouts. |
| **R2 #6: historical issuer/industry linkage** | **Fixed under the requested caveat standard** | Article line 184 explicitly describes last-trade linkage, historical reuse of industry codes, and why the coverage denominator cannot establish complete delisting coverage. Validation remains deferred. |
| **R2 #8 / R3 #4: eligible filings and accession provenance** | **Fixed under the requested caveat standard** | Article line 185 describes first eligible values and explicitly acknowledges unvalidated same-document/accounting-period provenance. |
| **R2 #2: reconciliation baseline and confounded comparisons** | **Fixed computationally** | All nine rows reproduce; row 0 matches the episode result. Only the row-5 label clarification above remains. |
| **R2 #3: recent-overlay alignment and HAC** | **Fixed** | `analysis/analyze.py:387–404`; reproduced samples contain **155 consecutive calendar weeks**, with joint regime-dummy inference. |
| **R2 #7: initial daily hedge mismatch** | **Fixed** | `analysis/analyze.py:373` masks daily observations before aggregation. Main comparisons begin March 1, 2011, with identical observations across hedges. |
| **Earlier beta, rebalance-week and interpretation findings** | **Fixed as reported** | Matched-date stock betas at lines 106–113; complete holding-period weeks at line 221; uncertainty, exploratory status and untested attribution disclosed at article lines 129, 151–153, 164, 179–191 and 213. The separate preregistration commit **ba11b2a** is verified. |

The appendix passes its numerical checks: **all 63 data cells match `reconcile_2026.json`**. Row 0 reproduces the 2026 episode’s **74 days**, **252 beta-estimation days**, **SPY/IWM betas 0.19/0.52**, **−24.7-point unhedged gap**, **−17.0-point SPY/IWM gap**, and **−17.4-point SPY-only gap**.

The comparisons are correctly structured:

| Comparison | Ingredient changed |
|---|---|
| 1 versus 0 | Fixed membership during beta estimation |
| 2 versus 1 | Clipping |
| 3 versus 1 | Current-list restriction and re-sorting |
| 4 versus 1 | Accounting vintage, with eligibility losses disclosed |
| 5 versus 4 | Screening vintage, including history eligibility |
| 6 versus 5 | Current-list restriction |
| 7 versus 6 | Clipping |
| Pilot reference | Explicitly acknowledged multiple differences |

The prose conclusion is supported: accounting vintage moves the SPY/IWM estimate by **14.6 points**, current-list restriction by **5.8 points** in the June 2026 comparison, and clipping/fixed membership by less than a point. The remaining pilot discrepancy is **5.5 points**; prices and accounting sources are appropriately presented as untested explanations.

I found no additional demonstrated result-changing bug in pass 3, the split checker, spike repair, daily mask or recent overlay. The **54 post-seam split matches comprise 53 reverse splits and one forward split**; none has multiple qualifying nearby price moves under the implemented matching rule.

**Verdict: ready to go to the editor as a draft PR.**
