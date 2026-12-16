# Codex adversarial review, round 3 (final report)

Extracted from `round3-full-log.txt` (the reviewer's last answer). Prompt: `round3-prompt.md`.

**Not ready for the editor yet.** The reconciliation and inference fixes are substantial, but the revised price reconstruction still misapplies corporate actions, and one newly retained extreme return is demonstrably not a valid stock return.

I reproduced all ten main-run outputs and all nine reconciliation rows in memory; they match the saved JSONs. I checked the article’s quantitative claims, both tables, structured data, alt text, and all three PNGs against the outputs. No files were modified. Paths below are relative to `dispatch/2026-12-16-whats-left-after-beta/`.

**Findings, ranked**

1. **BLOCKER — The fallback undoes splits that were never applied to the price history.**

   [fetch_raw.py:132](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/fetch_raw.py:132) includes every later split in the reconstruction factor; lines 138 and 155 divide historical prices by that factor. Meanwhile, `analyze.py:55–57` identifies and repairs splits explicitly classified as **unadjusted** in the same corpus.

   These two treatments contradict each other: an unadjusted split must not also be undone in historical screening prices.

   Concrete example: AIFC’s December 2026 40-for-1 reverse split is in `unadjusted_splits.json`. Nevertheless, the fallback divides its earlier closes by 40:

   | Rebalance | Saved screening price | Removing this erroneous factor |
   |---|---:|---:|
   | June 2021 | $0.195 | $7.80 |
   | June 2025 | $0.181125 | $7.245 |

   Removing the recorded unadjusted-split factors changes **54 fallback security-years** from below $1 to above it. Two—these AIFC observations—also enter the top-3,000 liquid candidates. These are targeted consistency calculations, not independent validation of every reconstructed price.

   **Fix:** reconstruct from an explicit ledger of adjustments actually embedded in the corpus. Exclude unapplied actions, validate the affected screens, and rerun all universes, outputs and charts.

2. **MAJOR — The new extreme-return rule retains Otelco’s bankruptcy conversion as a roughly 398% gain.**

   `out/universe_summary.json:14–21` records OTEL-202103 moving from **$2.39 to $11.91 on May 28, 2013**, retained in Q1. The profitable-universe output also holds it in Q1.

   This was a security conversion. Otelco’s contemporaneous announcement states that the old common shares were extinguished and **100 IDS units became 20 new shares**. The new share price cannot be divided directly by the old IDS price. Even treating this as continuity of the IDS investment, the exchange-adjusted move is approximately **−0.33%**, not +398%. [Otelco’s SEC-filed announcement](https://www.sec.gov/Archives/edgar/data/1288359/000118811213001680/ex99-2.htm)

   [analyze.py:58](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-whats-left-after-beta/analysis/analyze.py:58) only asks whether the jump reverses the next day; it does not establish economic continuity.

   **Fix:** separate the old IDS from the new common stock and apply the documented treatment appropriate to the common-stock universe. Audit the remaining extreme observations individually and rerun both universes. This is a demonstrated error, distinct from the general historical-linkage validation deferred to follow-up.

3. **MAJOR — Fallback liquidity reconstruction still uses the wrong time-varying dividend adjustment.**

   `fetch_raw.py:154–156` divides the **entire 63-day median dollar volume** by the dividend factor at the rebalance date. When a dividend occurs inside that window, earlier observations require a different factor. Adjusting the median afterward is not equivalent to reconstructing each daily observation first.

   Moreover, the published validation reports only **81.9% of dollar-volume estimates within 20%** (`out/raw_fallback_validation.json:9`). The article reports the stronger price validation but omits this materially weaker validation of the variable used to select the universe.

   **Fix:** reconstruct daily dollar volume with each day’s adjustment factor, then take its median. Investigate material residual errors and disclose liquidity validation alongside price validation.

4. **MINOR — Accession-level provenance remains undisclosed, despite being deferred.**

   `index.html:185` still describes values as coming from the first qualifying 10-K without explaining that accession and full accounting-context matching have not been validated. `build_fundamentals.py:31,50–52` joins facts by fiscal end and filing date and discards accession/start identifiers.

   **Fix:** add an explicit caveat that same-accession and matching-period provenance remain unvalidated and are follow-up work. Also describe the selection as the first **eligible** filing with nonzero interest and usable EBIT; a later filing need not be an amendment.

5. **MINOR — Remaining interpretation and chart wording overstate the evidence.**

   - `index.html:129`: “the same-week market move removes the rest” and “adds nothing” assert a zero effect from an insignificant estimate. Say **“no statistically clear residual association.”**
   - `index.html:213`: the remaining pilot discrepancy is attributed to prices and accounting data “without having isolated them.” Those are hypotheses, not an established attribution.
   - `charts.py:105` / `fig-episodes.png`: “not profitable ones” is false literally. Profitable 2011 falls from −1.9 points to approximately −0.4, and 2026 from −4.1 to approximately −3. Replace the title with a descriptive statement about which episodes retain negative estimates.

6. **MINOR — The spike repair would leave the reversal leg behind.**

   `analyze.py:63–64` and `reconcile_2026.py:37` mask the upward return only. For a false price sequence of 100 → 500 → 100, this discards +400% but retains −80%.

   No currently held observation triggers the rule, so this is not a demonstrated distortion of the saved basket returns.

   **Fix:** repair the erroneous price and recompute both adjacent returns, or handle the entire affected interval consistently.

**Disposition of every round-2 finding**

| Round-2 finding | Status | Evidence |
|---|---|---|
| 1. Split fallback direction and dividends | **Partly fixed** | Direction is corrected and cash dividends are included (`fetch_raw.py:138–156`), but findings 1 and 3 above remain. |
| 2. Reconciliation baseline and confounded comparisons | **Fixed computationally; minor prose qualification remains** | All nine rows reproduce; row 0 matches the actual episode hedge. Detailed assessment below. |
| 3. Recent-overlay alignment and HAC | **Fixed** | Calendar-period join and joint regime-dummy regression at `analyze.py:381–398`. The resulting 155-week sample has uninterrupted seven-day spacing. |
| 4. Extreme returns and terminal sensitivity | **Partly fixed** | Legitimate large gains are restored; profitable −30% sensitivity exists and is reported (`index.html:161`). Otelco demonstrates that individual action validation remains necessary. Terminal-treatment limitations are now explicit. |
| 5. Unsupported conclusions and significance contradiction | **Partly fixed** | Positive Covid exception, uncertain 2022 result, exploratory hedge status and untested group/period contrasts are disclosed (`index.html:151–169,178–180`). Residual wording is listed above. **The separate preregistration commit is verified:** `ba11b2a` precedes the draft and contains the preregistration, not the completed article. |
| 6. Historical issuer/industry linkage | **Fixed for the requested caveat standard** | `index.html:184` honestly describes last-trade linkage, historical use of that industry code and the uninformative overall coverage denominator. Validation remains follow-up work. |
| 7. Initial daily hedge mismatch | **Fixed** | Common daily mask precedes aggregation (`analyze.py:367–368`). Every series starts March 1, 2011; the first comparison week uses the same four days. |
| 8. First-filing wording and accession provenance | **Partly fixed** | First-usable wording improved, but the deferred accession/context limitation is not disclosed; see finding 4. |
| 9. Structured data and chart labels | **Partly fixed** | Previously stale financial figures and source footers are updated. Remaining numerical/presentation issues follow. |

**Number audit**

The remaining numerical mismatches or inaccurate numerical descriptions are:

| Location | Article | Output / correction |
|---|---|---|
| `index.html:187` | “54 reverse splits” | There are **54 post-seam split records: 53 reverse splits and one forward split**, RUBI on October 6. Say “54 splits.” |
| `index.html:10,16,29,32,72,120,128,172,220,231` | “half or more,” or equivalent lower bound | The two-year SPY hedge changes −0.716% to −0.359%: **49.86% reduction** using saved values. Use **“about half or more.”** This is now a tiny rounding-level issue, not a substantive contradiction. |
| `index.html:31`, Article JSON-LD | `"wordCount":3200` | Approximately **4,452 whitespace-delimited words** in the rendered `<article>`, including tables and captions. Recompute consistently or omit this metadata. |

All other research numbers checked match the JSONs or reasonable rounding: body and key boxes, visible and structured FAQs, episode table, reconciliation table, regression estimates, sensitivities, counts, coverage/beta summaries, growth endpoints/CAGRs, recent-overlay results, chart labels and numeric alt text. This numerical agreement does not validate the defective inputs identified above.

**Appendix reconciliation**

Every displayed table cell matches `out/reconcile_2026.json`, and every saved row reproduces from `reconcile_2026.py`.

Row 0 reproduces the main study’s 2026 result:

- **1,367 names; 252 estimation days; 74 episode days**
- SPY/IWM betas **0.19 / 0.52**
- Unhedged daily-sum gap **−24.7 points**
- SPY/IWM hedge **−17.0 points**
- SPY-only hedge **−17.4 points**

The row transitions now implement their stated changes:

| Row | Change |
|---|---|
| 1 | Fixed June 2026 membership during beta estimation |
| 2 versus 1 | Clipping |
| 3 versus 1 | Current-list restriction and re-sorting |
| 4 versus 1 | Accounting vintage, holding the June 2026 screen fixed; consequent accounting eligibility losses are disclosed |
| 5 versus 4 | June 2023 screening inputs |
| 6 versus 5 | Current-list restriction |
| 7 versus 6 | Clipping |
| 8 | External reference within the author’s own pilot: multiple remaining differences, explicitly labelled |

The separate SPY-only daily-sum column now distinguishes benchmark choice from compounding. Row 8 is a reference endpoint, not a one-ingredient experiment; qualify `index.html:197` accordingly.

The conclusion that accounting vintage and membership move the estimates much more than clipping or hedge construction is supported. The unresolved difference is **5.5 points** for SPY/IWM, **5.4** for SPY-only sums and **5.6** for the pilot method. Reporting an unexplained residual is appropriate; assigning its cause is premature.

**Verdict: not ready to go to the editor as a draft PR.**
