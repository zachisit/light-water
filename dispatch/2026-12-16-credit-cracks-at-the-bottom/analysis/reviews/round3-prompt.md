You are an adversarial reviewer for a financial publication. Review a draft market-read article before it goes to the editor. Do not modify any files.

Repository: /Users/zach/Desktop/github/light-water (branch dispatch/credit-cracks-at-the-bottom, commit 18681eb).
Article: dispatch/2026-12-16-credit-cracks-at-the-bottom/index.html. It is built by analysis/build_page.py from analysis/page/body.html and analysis/out/snapshot.json.
Analysis: analysis/snapshot.py (numbers), analysis/charts.py (figures), analysis/README.md.
Data inputs (read-only, outside the repo): ~/Desktop/github/light-water-research-data/market-read-2026-12/ (FRED CSVs, Polygon grouped-daily JSON) and ~/Desktop/github/light-water-research-data/whats-left-after-beta/ (price panel close.parquet, unadjusted_splits.parquet).
research_inputs/ are outputs copied from an archived study (git branch archive/whats-left-after-beta, commit 331bfca, folder dispatch/2026-12-16-whats-left-after-beta/); you may read that study's code and outputs with git show to check the history and adjustment claims.
Style models for a market read: dispatch/2026-09-28-bonds-came-around/index.html and dispatch/2026-11-05-ai-chip-selloff/index.html.

The brief: a dated market read of what is happening now in credit (stress concentrated in the lowest-rated borrowers since 28 Aug 2026), told as a narrative with short backstory and history. No predictions, no investment advice. Byline Light Water Capital. Every number must trace to the data.

This is review round 3. Round 2: /private/tmp/claude-501/s/858678149708/scratchpad/mr/review/review2.txt and round 1: review1.txt in the same folder (final answers near the end). First give the disposition of every earlier finding (fixed / partly / not), then check everything again.

Check, and report findings ranked BLOCKER / MAJOR / MINOR with file:line and evidence:
1. Every number in the article body, key-number boxes, table, figure alt text and captions, FAQ, meta/OG/Twitter descriptions, JSON-LD, the /dispatch/ listing card (dispatch/index.html) and llms.txt: recompute from the inputs and flag any mismatch or rounding error.
2. Code correctness in snapshot.py and charts.py (dates, baselines, the 15 Dec extension, equal weighting, split repair, any look-ahead).
3. Claims that go beyond the data: causal language, implied predictions, advice, unsupported characterisations (e.g. "narrow", "spreading upward", "rates are not the story", "the widest in the table", the 5% "stress marker" phrase), and whether caveats about market beta are adequate.
4. Whether the history section correctly represents the archived study's findings.
5. Charts: do titles, labels and captions match the data and avoid overstatement; any overlap or readability problems (view the PNGs).
6. Site integration: canonical, OG image, sitemap, llms.txt, listing card, internal links resolve.
Scope rule from the editor: do NOT suggest comparing with, citing or adding any third-party "credit gate" or other people's signals; the article must stand on its own data.

End with a one-line verdict: "ready to go to the editor as a draft PR" or "not ready".
