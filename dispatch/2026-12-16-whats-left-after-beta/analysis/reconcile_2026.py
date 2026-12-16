"""Reconcile the 28 Aug - 14 Dec 2026 weak-minus-strong gap with the 3-year pilot (which found ~0 after a 1-year SPY hedge).

Starting from this study's setup, change one ingredient at a time toward the pilot's:
  universe   all liquid listed+delisted names  ->  only tickers on today's S&P 500 + Russell 2000 lists
  sort       June 2026 rebalance (10-Ks filed by 30 Jun 2026)  ->  one sort on 15 Dec 2023 (10-Ks filed by then), held
  clipping   none  ->  daily returns clipped at +/-40%
  hedge      the gap's own SPY+IWM betas, sum of daily gaps  vs  each fifth's own SPY beta, compounded (the pilot's method)
Both hedges, and the unhedged gap, are reported for every row. Betas: the 252 trading days to 28 Aug 2026.
The pilot's own daily baskets (pilot_reference/daily_baskets.csv, Polygon price-only closes, 90-day fiscal-lag sort)
are run through the same arithmetic as a last row. Output: out/reconcile_2026.json
"""
import json, os
import numpy as np, pandas as pd, pyarrow.parquet as pq

WORK = os.environ.get("JUNK_WORK", "/private/tmp/claude-501/s/858678149708/scratchpad/junk")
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
raw = raw.mask(raw > 3.0)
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


def universe(R, only_lists):
    """Fundamentals as of R. Price and liquidity screen from the latest June rebalance on or before R, using prices as
    traded (fetch_raw.py writes screens only at June rebalances; for the Dec 2023 sort that is 30 Jun 2023)."""
    R = close.index[close.index <= R][-1]
    S = scr[scr.R <= R].R.max()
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
    """Q1, Q5: daily basket returns covering the beta window and the episode."""
    d = pd.concat([Q1, Q5, m_spy, m_iwm], axis=1, keys=["Q1", "Q5", "SPY", "IWM"]).dropna()
    pre = d.loc[:A].iloc[-252:]; post = d.loc[(d.index > A) & (d.index <= Z)]
    ls_pre, ls = pre.Q1 - pre.Q5, post.Q1 - post.Q5
    X = np.column_stack([np.ones(len(pre)), pre.SPY, pre.IWM]); b = np.linalg.lstsq(X, ls_pre.values, rcond=None)[0][1:]
    own = (ls - post[["SPY", "IWM"]].values @ b).sum() * 100
    bq = {q: float(np.polyfit(pre.SPY, pre[q], 1)[0]) for q in ("Q1", "Q5")}
    hq = {q: ((1 + post[q] - bq[q] * post.SPY).prod() - 1) * 100 for q in ("Q1", "Q5")}
    tot = {q: ((1 + post[q]).prod() - 1) * 100 for q in ("Q1", "Q5")}
    return {"weakest_pct": round(tot["Q1"], 1), "strongest_pct": round(tot["Q5"], 1), "gap_unhedged_pts": round(tot["Q1"] - tot["Q5"], 1),
            "gap_own_spy_iwm_betas_sum_pts": round(float(own), 1), "own_betas": [round(float(x), 2) for x in b],
            "beta_weakest_spy": round(bq["Q1"], 2), "beta_strongest_spy": round(bq["Q5"], 2),
            "hedged_weakest_pct": round(hq["Q1"], 1), "hedged_strongest_pct": round(hq["Q5"], 1),
            "gap_per_fifth_spy_beta_pts": round(hq["Q1"] - hq["Q5"], 1), "days": int(len(post))}


def baskets(U, clip):
    r = raw.clip(-0.4, 0.4) if clip else raw
    r = r.loc[(r.index > A - pd.Timedelta(days=400)) & (r.index <= Z)]
    return r[U.index[U.q == "Q1"]].mean(axis=1), r[U.index[U.q == "Q5"]].mean(axis=1)


rows = []
specs = [("This study: June 2026 sort, all liquid names, no clip", "2026-06-30", False, False),
         ("+ clip daily returns at +/-40%", "2026-06-30", False, True),
         ("June 2026 sort, today's S&P 500 + Russell 2000 lists only", "2026-06-30", True, False),
         ("Dec 2023 sort (10-Ks filed before 15 Dec 2023; June 2023 liquidity screen), all liquid names", "2023-12-15", False, False),
         ("Dec 2023 sort, today's lists only", "2023-12-15", True, False),
         ("Dec 2023 sort, today's lists only, clipped (closest to the pilot)", "2023-12-15", True, True)]
for lab, R, only, clip in specs:
    U = universe(pd.Timestamp(R), only)
    q1, q5 = baskets(U, clip)
    m = measure(q1, q5, spy, iwm)
    rows.append({"setup": lab, "names": int(len(U)), "q1_names": int((U.q == "Q1").sum()), **m})
    print(rows[-1], flush=True)
P = pd.read_csv(f"{HERE}/pilot_reference/daily_baskets.csv", index_col=0, parse_dates=True)
m = measure(P.Q1, P.Q5, P.SPY, iwm.reindex(P.index))
rows.append({"setup": "Pilot's own baskets (Polygon price-only, 90-day fiscal lag sort, clipped; ends 14 Dec here)", "names": None, "q1_names": None, **m})
print(rows[-1])
json.dump({"rows": rows, "meta": [{"label": "reconcile_2026.py", "value": open(os.path.abspath(__file__)).read(), "type": "code", "lang": "python"},
                                  {"label": "Input", "value": "28 Aug - 14 Dec 2026. Betas on the 252 trading days to 28 Aug 2026. Unhedged and per-fifth gaps compound each fifth; the own-beta gap sums daily Q1-Q5 after the hedge."}]},
          open(f"{HERE}/out/reconcile_2026.json", "w"), indent=1)
