# Codex adversarial review, round 2 (final report)

Round-1 dispositions, in the original order:

| # | Finding | Disposition |
|---|---|---|
| 1 | Hedge method, estimation windows and return accounting | **Fixed.** `index.html:110` now distinguishes summed daily gaps, one-/two-year windows and uncertainty. FAQ, JSON-LD and `llms.txt` were updated. |
| 2 | Coverage equated with indebtedness; residual called a credit effect | **Fixed.** Those claims have been removed (`index.html:139,144`). |
| 3 | Rates ruled out; widening described as transmission | **Fixed.** The revised paragraph reports Treasury levels without excluding causation (`index.html:97–98`). |
| 4 | Unsupported stress thresholds and forward interpretation | **Partly fixed.** “Often used stress marker” and “not at stressed levels” are gone, but the closing diagnostic claims remain. See MAJOR below. |
| 5 | Weekly observations dated in the future | **Fixed.** Both weekly outputs now use actual observation dates; the final observation is 15 December (`snapshot.py:37–40`). |
| 6 | Mobile chart readability | **Fixed.** Charts were reformatted and all three now link to full-size images (`index.html:93,104,122`). |
| 7 | Missing numerator fallback | **Fixed.** `index.html:107` discloses it; 89/1,367 companies = 6.51%, correctly described as “about 7%.” |
| 8 | Unpinned calculation endpoint | **Fixed.** FRED and price-panel calculations are capped at the specified dates (`snapshot.py:22,32–34,61–62,80`). |

References below concern `dispatch/2026-12-16-credit-cracks-at-the-bottom/` unless otherwise specified. No files were modified.

**BLOCKER — None found.**

**MAJOR**

1. **The closing paragraph still presents unvalidated levels as forward diagnostics.**  
   [index.html:150](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/index.html:150), source [body.html:76](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/analysis/page/body.html:76).

   “Four markers **will show whether** the widening stays concentrated” and a sustained Baa rise “**would be the first sign** of wider strain” exceed the calculations. The analysis supplies historical levels and changes; it does not establish these conditions’ diagnostic value or their ordering.

   The **5%** reference also remains here and at `index.html:115`. The arithmetic—109bp above 3.91%—is correct, but nothing establishes why that round number belongs among the markers.

   Replace the forward claims with dated comparisons and remove the unexplained 5% reference. This is the remaining substantive round-1 issue under the brief’s “no predictions” requirement.

**MINOR**

2. **Two absolute characterisations exceed the measured universe.**  
   [index.html:75](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/index.html:75) and [index.html:89](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/index.html:89).

   “The market’s most volatile stocks” implies a market-wide volatility ranking. Membership actually ranks interest coverage within a screened universe. Q1 has the highest average beta among these fifths—**1.858**, versus **1.015** for Q5—but that does not establish the superlative.

   Likewise, “not yet troubling anyone else” cannot be inferred from aggregate spread tightening. Use “more sensitive to market moves” and describe the other displayed indices directly.

3. **The documented inputs omit the separate benchmark-price dependency.**  
   [snapshot.py:77](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/analysis/snapshot.py:77), [README.md:13](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/analysis/README.md:13).

   SPY and IWM are read from `~/Desktop/github/july-backtester/parquet_data/data/`, outside the documented research-data directories. Those files were available and the calculations reconcile, but someone supplied only the documented inputs cannot reproduce the benchmark returns. Document this dependency and its adjustment provenance.

The remaining checks passed:

- **Numerical reconciliation:** The entire saved snapshot equals a fresh calculation from the inputs. Returns reproduce as Q1 **−26.6326%**, Q5 **−5.7004%**, SPY **−10.2775%**, and IWM **−13.0210%**. Published rounding is correct, including **27%**, October’s **−10.1%**, and the **−30.8%** November low.
- **Spreads:** Levels, baseline changes, extrema, crossing dates, eight consecutive weekly increases, October’s **148bp**, the **47bp** retreat, Treasury figures and the **11%/89%** historical comparisons reconcile. Numerical repetitions in boxes, captions, alt text, FAQ, metadata, JSON-LD, listing card and `llms.txt` agree.
- **History:** Reconstructed June membership, all six historical table rows and both sets of episode hedges from the archived code and underlying inputs. Copied JSON outputs match the archive exactly. “Widest in the table” is correct: **22.2 points**, versus **16.7** previously. The profitable-subset adjusted gaps reproduce at **12.4–13.7 points** in 2015–16 and **2.5–3.6 points** in 2026.
- **Method:** Daily equal weighting, split-repair direction and the 15 December extension check out. The dividend ledger records no 15 December distributions for the relevant holdings or benchmarks. Current membership and hedge estimation use prior information; historical peak-to-trough windows are retrospective comparisons.
- **Charts:** Viewed all three figures and the OG image. No obvious overlap or clipping; labels and numerical endpoints reconcile. FRED confirms the three-year availability restriction underlying the history caveat. [FRED series notes](https://fred.stlouisfed.org/series/BAMLH0A3HYC)
- **Integration:** Generated HTML matches the builder. Local links and fragments resolve; canonical, OG image dimensions, sitemap and listing references are consistent. Existing unrelated working-tree changes were left untouched. Byline and narrative structure fit the brief; no explicit investment recommendation appears.

not ready
