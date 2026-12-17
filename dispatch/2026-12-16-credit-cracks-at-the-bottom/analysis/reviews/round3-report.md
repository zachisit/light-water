# Codex adversarial review, round 3 (final report)

Earlier findings, in their original order. Paths below are relative to `dispatch/2026-12-16-credit-cracks-at-the-bottom/` unless stated otherwise.

| Finding | Disposition | Evidence |
|---|---|---|
| R1 #1: Hedge method, windows and return accounting | **Fixed** | `index.html:110` distinguishes daily sums, one-/two-year estimation windows and uncertainty. |
| R1 #2: Coverage equated with indebtedness; residual called a credit effect | **Fixed** | Those assertions are removed (`index.html:139,144`). |
| R1 #3: Rates ruled out; widening described as transmission | **Fixed** | Causal exclusions are removed (`index.html:97–98`). |
| R1 #4: Unsupported thresholds and forward diagnostics | **Fixed** | The 5% reference and predictive closing claims are gone (`index.html:115,150`). |
| R1 #5: Future-dated weekly observations | **Fixed** | Actual observation dates are retained (`analysis/snapshot.py:37`). |
| R1 #6: Mobile chart readability | **Fixed** | Reformatted figures have full-size links (`index.html:93,104,122`). |
| R1 #7: Missing numerator fallback | **Fixed** | Disclosed at `index.html:107`; 89/1,367 = 6.51%, supporting “about 7%.” |
| R1 #8: Unpinned endpoints | **Fixed** | Calculations cap FRED and panel data at the intended dates (`analysis/snapshot.py:22,33,64,83`). |
| R2 #1: Closing diagnostics and unexplained 5% level | **Fixed** | Closing paragraph now gives dated comparisons (`index.html:150`). |
| R2 #2: Unsupported absolute characterisations | **Partly fixed** | Both flagged expressions are removed, but the replacement retains an overbroad tightening claim. See MINOR below. |
| R2 #3: Undocumented benchmark dependency | **Fixed** | `analysis/README.md:16` documents the separate SPY/IWM corpus and adjustment provenance. |

**BLOCKER — None found.**

**MAJOR**

1. **The history summary confines a broader finding to one episode.**  
   [index.html:139](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/index.html:139), source [body.html:65](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/analysis/page/body.html:65).

   After summarising the full-period results, the draft says “The one clear exception came from profitable companies … in the 2015-16 energy bust.”

   Fresh execution of the archived analysis reproduces significant profitable-subset underperformance **across the full widening-week sample**, under all five hedges: **−0.442% to −0.517% per week**. The one-year SPY/IWM specification gives **−0.467%**, with a 95% interval of **−0.735% to −0.200%**. This is a central finding of the archived article, explicitly reported at its lines 157–160 and in `analysis/out/regime_hedged_profitable.json`.

   Distinguish that full-period finding from **2015–16 being the clearest individual episode**. Also specify that the weekly comparison concerns the largest 10% of spread increases, rather than all weeks with widening. The existing 12–14-point and approximately 3-point episode figures are correct.

   This is a newly identified omission missed by the previous reviews.

**MINOR**

2. **“The rest of the market tightened” contradicts the following sentence.**  
   [index.html:89](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/index.html:89), source `analysis/page/body.html:20`.

   From 28 January to 28 August, high yield tightened **12bp** and BB **15bp**, but investment grade **widened 6bp**. All three numbers reproduce. Restrict the tightening statement to the named high-yield measures.

3. **The Treasury paragraph implies that OAS is measured against the single 10-year yield.**  
   [index.html:98](/Users/zach/Desktop/github/light-water/dispatch/2026-12-16-credit-cracks-at-the-bottom/index.html:98), source `analysis/page/body.html:29`.

   After quoting the 10-year yield, “the extra yield investors demand over that” conflates two benchmarks. ICE OAS uses a **spot Treasury curve**; the separately reported Baa series subtracts the 10-year yield. Replace “over that” with “over the Treasury curve.” [FRED methodology](https://fred.stlouisfed.org/series/BAMLH0A3HYC)

The remaining checks passed:

- **Numbers:** The entire snapshot matches a fresh calculation. Returns reproduce as Q1 **−26.6326%**, Q5 **−5.7004%**, SPY **−10.2775%**, IWM **−13.0210%**. No numerical mismatch or rounding error found across the requested article surfaces, listing card or `llms.txt`.
- **History:** Reconstructed membership and reproduced both sets of episode results and weekly hedge statistics. Copied JSON files match commit `331bfca`. “Widest in the table” is correct: **22.2 points**, versus **16.7** previously.
- **Method:** Daily equal weighting, split repair and the 15 December extension reconcile. The dividend ledger through 15 December records no distributions that day for relevant holdings or benchmarks. Membership uses pre-sort filings; hedge estimation precedes each episode. Historical episode selection and regime classification are retrospective.
- **Charts:** Viewed all three figures and the OG image. Labels and endpoints reconcile; no material clipping or readability defect beyond the available enlargement treatment.
- **Integration:** Generated HTML matches the builder. Local links and fragments resolve; canonical, sitemap, JSON-LD image paths, listing and OG dimensions agree.
- **Brief:** Byline and narrative structure fit. Current-market beta caveats are adequate; no investment recommendation or remaining forward diagnostic claim found.

No files were modified.

not ready
