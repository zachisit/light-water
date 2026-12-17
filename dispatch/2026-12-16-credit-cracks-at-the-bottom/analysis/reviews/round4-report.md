# Codex adversarial review, round 4 (final report)

Earlier findings, in original order. Paths below are relative to `dispatch/2026-12-16-credit-cracks-at-the-bottom/` unless stated otherwise.

| Finding | Disposition | Evidence |
|---|---|---|
| R1 #1: Hedge method, windows and return accounting | **Partly** | Current-period explanation is corrected at `index.html:110`; history retains imprecise method wording. See MINOR below. |
| R1 #2: Coverage equated with indebtedness; residual called a credit effect | **Fixed** | Unsupported assertions removed (`index.html:139,144`). |
| R1 #3: Rates excluded as a cause; widening described as transmission | **Fixed** | Revised paragraphs report observations without those causal claims (`index.html:97–98`). |
| R1 #4: Unsupported stress thresholds and forward diagnostics | **Fixed** | Unexplained 5% reference and predictive diagnostic claims removed (`index.html:115,150`). |
| R1 #5: Future-dated weekly observations | **Fixed** | Weekly series retain actual observation dates (`analysis/snapshot.py:37`). |
| R1 #6: Mobile chart readability | **Fixed** | Reformatted figures have full-size links (`index.html:93,104,122`). |
| R1 #7: Missing numerator fallback | **Fixed** | Disclosed at `index.html:107`; reproduced 89/1,367 = 6.51%, supporting “about 7%.” |
| R1 #8: Unpinned endpoints | **Fixed** | FRED and price-panel calculations are capped (`analysis/snapshot.py:22,33,64,83`). |
| R2 #1: Closing diagnostics and unexplained 5% level | **Fixed** | Closing paragraph now supplies dated comparisons (`index.html:150`). |
| R2 #2: Unsupported absolute characterisations | **Fixed** | Volatility superlative and “not yet troubling anyone else” removed; summer comparison is now specific (`index.html:75,89`). |
| R2 #3: Undocumented benchmark dependency | **Fixed** | Separate SPY/IWM files and adjustment provenance documented (`analysis/README.md:17`). |
| R3 #1: Profitable-subset finding confined to one episode | **Fixed** | Full-period weekly result and uncertainty now appear separately from the clearest episode (`index.html:139`). |
| R3 #2: “The rest of the market tightened” | **Fixed** | Explicitly reports HY −12bp, BB −15bp and IG +6bp (`index.html:89`). |
| R3 #3: OAS conflated with the 10-year benchmark | **Fixed** | Now says “over the Treasury curve” (`index.html:98`), consistent with [FRED’s methodology](https://fred.stlouisfed.org/series/BAMLH0A3HYC). |

**BLOCKER — None found.**

**MAJOR — None found.**

**MINOR — History still describes the hedge imprecisely.**

[index.html:139](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/index.html:139), source [body.html:65](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/analysis/page/body.html:65).

“Once each fifth’s sensitivity … was taken out” describes separate basket adjustments. The archived code estimates and hedges the **daily weak-minus-strong gap**, with monthly re-estimation for the weekly results. The quoted 0.72%, 0.27% and 0.47% figures use the one-year SPY/IWM specification.

Suggested correction: “Hedging the weak-minus-strong gap using its prior-year sensitivity to SPY and IWM reduced its average widening-week loss from 0.72% to 0.27%, with an interval including zero.”

This also avoids treating an insignificant residual as affirmative evidence that the stocks “mostly behaved like a bet on the market.” The current-period caveats elsewhere are adequate. This is a nonblocking wording correction for a draft PR.

The remaining checks passed:

- **Numbers across all requested surfaces:** The complete saved snapshot exactly matches a fresh in-memory calculation. Body, boxes, table, alt text, captions, FAQ, metadata, JSON-LD, listing card and `llms.txt` reconcile; no arithmetic or rounding mismatch found.
- **Current returns:** Reproduced Q1 **−26.6326%**, Q5 **−5.7004%**, SPY **−10.2775%**, IWM **−13.0210%**. October’s Q1 loss is **−10.0508%**, correctly rounded to −10.1%; its November low is **−30.8086%**.
- **Spreads and chronology:** Reproduced baselines, extrema, crossing dates, eight consecutive weekly increases, October’s **148bp**, and the **47bp** retreat. Baa’s historical comparisons are **11.0508% / 88.9492%**, correctly rounded to 11% / 89%.
- **History:** All seven copied JSON inputs exactly match archive commit `331bfca`. Executing the archived analysis in memory reproduced membership, historical table results, episode hedges and both full-period weekly hedge results. The profitable-subset result is **−0.467% weekly**, interval **−0.735% to −0.200%**. “Widest in the table” is correct: **22.2 points**, versus the prior maximum of **16.7**.
- **Code and adjustments:** Daily equal weighting, split-repair direction and the 15 December extension reconcile. The dividend ledger contains no 15 December distributions for the relevant baskets or benchmarks. Membership and hedge estimation use prior information; historical episode selection and regime thresholds are retrospective comparisons.
- **Charts:** Viewed all three figures and the OG image. Values, dates, shading and labels match the data; no material clipping or collision. Full-size links address small-screen readability.
- **Integration and brief:** Builder output exactly matches the HTML. Local links and fragments resolve; canonical, sitemap, image paths, OG dimensions and listing agree. Byline and narrative fit the brief. No remaining unsupported stress threshold, explicit prediction or investment recommendation found.

No files were modified; existing unrelated working-tree files remain untouched.

ready to go to the editor as a draft PR
