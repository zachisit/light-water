"""Reconcile the 28 Aug - 14 Dec 2026 weak-minus-strong gap with the 3-year pilot (which found ~0 after a 1-year SPY hedge).

Each row changes one ingredient relative to the row it names:
  0  this study exactly: fifths as held (June 2025 fifths before 30 Jun 2026, June 2026 fifths after), so the betas are
     estimated on the portfolio as it was actually held
  1  June 2026 fifths applied to the whole beta window (fixed membership, as the pilot did)
  2  row 1 + daily returns clipped at +/-40%
  3  row 1 restricted to tickers on today's S&P 500 + Russell 2000 lists (re-sorted within them)
  4  row 1 with accounts as of 15 Dec 2023 (10-Ks filed before then), same June 2026 price/liquidity screen
  5  row 4 with the June 2023 price/liquidity screen instead (the full Dec 2023 setup)
  6  row 5 restricted to today's lists
  7  row 6 + clipping (closest to the pilot)
  8  the pilot's own daily baskets (pilot_reference/daily_baskets.csv: Polygon price-only closes, its own fundamentals)
Hedges (betas on the 252 trading days before 28 Aug 2026): the gap's own SPY + IWM betas and its own SPY beta, both as
sums of daily hedged gaps; and the pilot's method, each fifth hedged with its own SPY beta and compounded. The unhedged
gap is shown both ways. Output: out/reconcile_2026.json
"""
import json, os
import numpy as np, pandas as pd, pyarrow.parquet as pq

WORK = os.environ.get("JUNK_WORK", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta"))
HERE = os.path.dirname(os.path.abspath(__file__))
JB = "/Users/zach/Desktop/github/july-backtester"
A, Z = pd.Timestamp("2026-08-28"), pd.Timestamp("2026-12-14")
Q = ["Q1", "Q2", "Q3", "Q4", "Q5"]

close = pd.read_parquet(f"{WORK}/close.parquet").astype("float64")
scr = pd.read_parquet(f"{WORK}/raw_screens.parquet"); scr["R"] = pd.to_datetime(scr.R)
cmap = json.load(open(f"{WORK}/cikmap.json"))
fund = pd.read_parquet(f"{WORK}/fundamentals.parquet").sort_values(["cik", "end", "filed"])
fund_by = {c: g for c, g in fund.groupby("cik")}
raw = close.pct_change(fill_method=None)
# repair splits the corpus did not adjust for (split_check.py): divide that day's move by the split ratio
for _, u in pd.read_parquet(f"{WORK}/unadjusted_splits.parquet").query("date >= '2026-04-22'").iterrows():   # Norgate data before the seam is adjusted
    if u.sym in raw.columns and u.date in raw.index and pd.notna(raw.loc[u.date, u.sym]):
        raw.loc[u.date, u.sym] = (1 + raw.loc[u.date, u.sym]) / u.ratio - 1
_sp = raw.gt(3.0) & ((1 + raw) * (1 + raw.shift(-1))).le(1.5)      # same spike rule as analyze.py
_cb = ((1 + raw) * (1 + raw.shift(-1)) - 1).where(_sp).shift(1)
raw = raw.mask(_sp, 0.0); raw = raw.where(_cb.isna(), _cb)
spy = raw.pop("SPY"); close = close.drop(columns="SPY")


def etf(sym):
    tb = pq.read_table(f"{JB}/parquet_data/data/{sym}.parquet", columns=["Datetime", "Close"])
    c = pd.Series(tb.column("Close").to_numpy(), index=pd.DatetimeIndex(tb.column("Datetime").to_pandas()).tz_convert(None).normalize())
    return c[~c.index.duplicated(keep="last")].sort_index().pct_change()


iwm = etf("IWM").reindex(raw.index)
lists = set(json.load(open(f"{JB}/tickers_to_scan/sp-500.json"))) | set(json.load(open(f"{JB}/tickers_to_scan/russell-2000.json")))
sic = {k: v["sic"] for k, v in cmap.items()}
cik = {k: int(v["cik"]) for k, v in cmap.items() if v["cik"]}


def coverage(c, R):
    """Same rule as analyze.py: latest fiscal year with a 10-K filed strictly before R; first such filing that reports
    non-zero interest and EBIT (or pre-tax income), both from that one filing."""
    g = fund_by.get(c)
    if g is None: return None
    g = g[(g.filed < R) & (g.end >= R - pd.DateOffset(months=15))]
    if g.empty: return None
    for _, r in g[g.end == g.end.max()].sort_values("filed").iterrows():
        if pd.isna(r.ie) or r.ie == 0: continue
        if pd.notna(r.oi): return r.oi / abs(r.ie)
        if pd.notna(r.pretax): return (r.pretax + abs(r.ie)) / abs(r.ie)
    return None


def universe(R, only_lists, screen=None):
    """Fundamentals as of R. Price and liquidity screen (prices as traded) from the June rebalance `screen`, default the
    latest June rebalance on or before R (fetch_raw.py writes screens only at June rebalances)."""
    R = close.index[close.index <= R][-1]
    S = scr[scr.R <= (pd.Timestamp(screen) if screen else R)].R.max()
    win = close.loc[:S].iloc[-252:]
    x = scr[scr.R == S].set_index("sym")
    valid = x.raw_close.notna() & x.raw_dvol.notna() & (x.ratio_cv <= 0.02)
    px_, dv_ = x.raw_close.where(valid).reindex(close.columns), x.raw_dvol.where(valid).reindex(close.columns)
    ok = (win.notna().sum() >= 120) & (px_ >= 1.0) & dv_.notna()
    cand = dv_[ok].sort_values(ascending=False).head(3000)
    rows = []
    for s, dv in cand.items():
        if only_lists and ("-" in s or s not in lists): continue
        try: sc = int(sic.get(s)) if sic.get(s) else None
        except ValueError: sc = None
        if sc is None or 6000 <= sc <= 6799: continue
        cv = coverage(cik[s], R)
        if cv is not None: rows.append({"sym": s, "cik": cik[s], "dvol": dv, "coverage": cv})
    U = pd.DataFrame(rows).sort_values("dvol", ascending=False).drop_duplicates("cik").set_index("sym")
    U["q"] = pd.qcut(U.coverage.rank(method="first"), 5, labels=Q).astype(str)
    return U


def measure(Q1, Q5, m_spy, m_iwm):
    d = pd.concat([Q1, Q5, m_spy, m_iwm], axis=1, keys=["Q1", "Q5", "SPY", "IWM"]).sort_index().dropna()
    pre = d[d.index < A].iloc[-252:]; post = d[(d.index > A) & (d.index <= Z)]
    ls_pre, ls = pre.Q1 - pre.Q5, post.Q1 - post.Q5
    X = np.column_stack([np.ones(len(pre)), pre.SPY, pre.IWM]); b2 = np.linalg.lstsq(X, ls_pre.values, rcond=None)[0][1:]
    b1 = float(np.polyfit(pre.SPY, ls_pre, 1)[0])
    bq = {q: float(np.polyfit(pre.SPY, pre[q], 1)[0]) for q in ("Q1", "Q5")}
    hq = {q: ((1 + post[q] - bq[q] * post.SPY).prod() - 1) * 100 for q in ("Q1", "Q5")}
    tot = {q: ((1 + post[q]).prod() - 1) * 100 for q in ("Q1", "Q5")}
    return {"weakest_pct": round(tot["Q1"], 1), "strongest_pct": round(tot["Q5"], 1),
            "gap_unhedged_compounded_pts": round(tot["Q1"] - tot["Q5"], 1), "gap_unhedged_sum_pts": round(float(ls.sum() * 100), 1),
            "gap_own_spy_iwm_sum_pts": round(float((ls - post[["SPY", "IWM"]].values @ b2).sum() * 100), 1), "own_spy_iwm_betas": [round(float(x), 2) for x in b2],
            "gap_own_spy_sum_pts": round(float((ls - b1 * post.SPY).sum() * 100), 1), "own_spy_beta": round(b1, 2),
            "beta_weakest_spy": round(bq["Q1"], 2), "beta_strongest_spy": round(bq["Q5"], 2),
            "gap_per_fifth_spy_compounded_pts": round(hq["Q1"] - hq["Q5"], 1), "days": int(len(post)), "beta_days": int(len(pre))}


def baskets(U, clip, lo=None, hi=None):
    r = raw.clip(-0.4, 0.4) if clip else raw
    r = r.loc[(r.index > (lo or A - pd.Timedelta(days=400))) & (r.index <= (hi or Z))]
    return r[U.index[U.q == "Q1"]].mean(axis=1), r[U.index[U.q == "Q5"]].mean(axis=1)


R25, R26 = close.index[close.index <= "2025-06-30"][-1], close.index[close.index <= "2026-06-30"][-1]
U25, U26 = universe(R25, False), universe(R26, False)
a1, a5 = baskets(U25, False, hi=R26); b1_, b5 = baskets(U26, False, lo=R26)
specs = [("0. This study: fifths as held (June 2025, then June 2026)", (pd.concat([a1, b1_]), pd.concat([a5, b5])), len(U26)),
         ("1. June 2026 fifths held fixed over the beta window", (U26, False), None),
         ("2. Row 1, daily returns clipped at +/-40%", (U26, True), None),
         ("3. Row 1, only tickers on today's S&P 500 + Russell 2000 lists", (universe(R26, True), False), None),
         ("4. Row 1, accounts filed before 15 Dec 2023 (same June 2026 screen)", (universe(pd.Timestamp("2023-12-15"), False, screen=R26), False), None),
         ("5. Row 4, June 2023 eligibility screen: history, price and liquidity (full Dec 2023 setup)", (universe(pd.Timestamp("2023-12-15"), False), False), None),
         ("6. Row 5, today's lists only", (universe(pd.Timestamp("2023-12-15"), True), False), None),
         ("7. Row 6, clipped (closest to the pilot)", (universe(pd.Timestamp("2023-12-15"), True), True), None)]
rows = []
for lab, arg, n in specs:
    if n is None:
        U, clip = arg; q1, q5 = baskets(U, clip); n = len(U); q1n = int((U.q == "Q1").sum())
    else:
        (q1, q5), q1n = arg, int((U26.q == "Q1").sum())
    rows.append({"setup": lab, "names": int(n), "q1_names": q1n, **measure(q1, q5, spy, iwm)}); print(rows[-1], flush=True)
P = pd.read_csv(f"{HERE}/pilot_reference/daily_baskets.csv", index_col=0, parse_dates=True)
rows.append({"setup": "8. Pilot's own baskets (Polygon price-only, its own fundamentals, clipped; ends 14 Dec here)", "names": None, "q1_names": None,
             **measure(P.Q1, P.Q5, P.SPY, iwm.reindex(P.index))})
print(rows[-1])
json.dump({"rows": rows, "meta": [{"label": "reconcile_2026.py", "value": open(os.path.abspath(__file__)).read(), "type": "code", "lang": "python"},
                                  {"label": "Input", "value": "28 Aug - 14 Dec 2026. Betas on the 252 trading days before 28 Aug 2026. Row 0 should reproduce episode_hedges.json (2026, SPY + IWM 1-year)."}]},
          open(f"{HERE}/out/reconcile_2026.json", "w"), indent=1)
