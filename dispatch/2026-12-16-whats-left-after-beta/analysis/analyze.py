"""Step 5. After removing market beta, do weak balance sheets carry extra credit risk when spreads widen? Jul 2010 - Dec 2026.

Implements PREREGISTRATION.md (plus amendments). Inputs from the earlier steps live in $WORK; every number in the
article comes from a JSON file this script writes to ./out/.

v2 (after the first adversarial review):
- eligibility ($1 price) and liquidity rank use prices as traded (fetch_raw.py), not back-adjusted prices
- fundamentals: the first filing (strictly before the rebalance day) that reports both EBIT and interest for the
  latest fiscal year; both values from that one filing
- stock betas: matched-date OLS with intercept
- weekly cross-sectional regressions skip weeks that straddle a rebalance and the first partial week
- before/after-hedge comparisons on identical weeks with identical return accounting (daily long-short, compounded)
- confidence intervals: Newey-West (weekly: 4 lags; daily episode sums: 5 lags)
- regime thresholds fixed on Jul 2010 - Dec 2026 for every run
Flags: --profitable, --clip, --from2012, --delist30 (each delisted exit takes an extra -30% on its last day).
"""
import json, os, sys
import numpy as np, pandas as pd, pyarrow.parquet as pq

WORK = os.environ.get("JUNK_WORK", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta"))
JB = "/Users/zach/Desktop/github/july-backtester"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = f"{HERE}/out"; os.makedirs(OUT, exist_ok=True)
CLIP = "--clip" in sys.argv
PROFITABLE = "--profitable" in sys.argv
FROM2012 = "--from2012" in sys.argv
DELIST30 = "--delist30" in sys.argv
TAG = "".join(t for t, f in [("_clip", CLIP), ("_profitable", PROFITABLE), ("_from2012", FROM2012), ("_delist30", DELIST30)] if f)
Q = ["Q1", "Q2", "Q3", "Q4", "Q5"]
LAB = {"Q1": "Weakest fifth", "Q2": "Q2", "Q3": "Q3", "Q4": "Q4", "Q5": "Strongest fifth"}
ORDER = ["Tightening", "Quiet", "Widening"]

# ---------------------------------------------------------------- inputs
close = pd.read_parquet(f"{WORK}/close.parquet").astype("float64")
cmap = json.load(open(f"{WORK}/cikmap.json"))
fund = pd.read_parquet(f"{WORK}/fundamentals.parquet").sort_values(["cik", "end", "filed"])
raw_scr = pd.read_parquet(f"{WORK}/raw_screens.parquet")
raw_scr["R"] = pd.to_datetime(raw_scr.R)


def fred(s):
    d = pd.read_csv(f"{WORK}/fred/{s}.csv", index_col=0, parse_dates=True)[s]
    return pd.to_numeric(d, errors="coerce").dropna()


def etf_daily(sym):
    tb = pq.read_table(f"{JB}/parquet_data/data/{sym}.parquet", columns=["Datetime", "Close"])
    c = pd.Series(tb.column("Close").to_numpy(), index=pd.DatetimeIndex(tb.column("Datetime").to_pandas()).tz_convert(None).normalize())
    return c[~c.index.duplicated(keep="last")].sort_index()


baa = fred("BAA10Y"); hy = fred("BAMLH0A0HYM2"); ccc = fred("BAMLH0A3HYC"); ig = fred("BAMLC0A0CM")
# instruments that were not common stock for part of their file (corporate_action_overrides.csv): drop that history
OVR = pd.read_csv(f"{HERE}/corporate_action_overrides.csv", parse_dates=["common_from"])
for _, o in OVR.iterrows():
    if o.sym in close.columns: close.loc[close.index < o.common_from, o.sym] = np.nan
ret = close.pct_change(fill_method=None)
# repair splits the corpus did not adjust for (split_check.py): divide that day's move by the split ratio
for _, u in pd.read_parquet(f"{WORK}/unadjusted_splits.parquet").query("date >= '2026-04-22'").iterrows():   # Norgate data before the seam is adjusted
    if u.sym in ret.columns and u.date in ret.index and pd.notna(ret.loc[u.date, u.sym]):
        ret.loc[u.date, u.sym] = (1 + ret.loc[u.date, u.sym]) / u.ratio - 1
big = ret.gt(3.0)
# A daily gain above +300% is treated as a one-day price error only when the next close is back within 1.5x the close
# before the jump; then both legs are replaced by their combined move on the second day. Sustained jumps (takeovers,
# trial results, AMC in Jan 2021) are kept. Every case in a held stock is listed in universe_summary.
nxt_ret = ret.shift(-1)
dropped_300 = big & ((1 + ret) * (1 + nxt_ret)).le(1.5)
combined = ((1 + ret) * (1 + nxt_ret) - 1).where(dropped_300).shift(1)
ret = ret.mask(dropped_300, 0.0)                       # keep the stock's weight: flat on the bad day ...
ret = ret.where(combined.isna(), combined)             # ... and the true two-day move on the next
if CLIP: ret = ret.clip(-0.4, 0.4)
spy = ret.pop("SPY"); close = close.drop(columns="SPY")
days = close.index
END = days[-1]
last_bar = close.apply(lambda s: s.last_valid_index())
if DELIST30:
    for s in close.columns:
        if "-" in s and last_bar[s] is not None and last_bar[s] < END - pd.Timedelta(days=10):
            d0 = last_bar[s]
            ret.loc[d0, s] = (1 + (ret.loc[d0, s] if pd.notna(ret.loc[d0, s]) else 0)) * 0.7 - 1

# ---------------------------------------------------------------- yearly universe
rebal = [days[days <= f"{y}-06-30"][-1] for y in range(2012 if FROM2012 else 2010, 2027)]
sic = {k: v["sic"] for k, v in cmap.items()}
cik = {k: int(v["cik"]) for k, v in cmap.items() if v["cik"]}
fund_by = {c: g for c, g in fund.groupby("cik")}


def coverage(c, R):
    """Latest fiscal year (ended within 15 months) with a 10-K filed strictly before R; values from the FIRST such
    filing that reports interest expense (non-zero) and EBIT (or pre-tax income), both from that same filing."""
    g = fund_by.get(c)
    if g is None: return None
    g = g[(g.filed < R) & (g.end >= R - pd.DateOffset(months=15))]
    if g.empty: return None
    g = g[g.end == g.end.max()].sort_values("filed")
    for _, r in g.iterrows():
        if pd.isna(r.ie) or r.ie == 0: continue
        if pd.notna(r.oi): ebit, src = r.oi, "oi"
        elif pd.notna(r.pretax): ebit, src = r.pretax + abs(r.ie), "pretax"
        else: continue
        return {"coverage": ebit / abs(r.ie), "ebit": ebit, "ie": abs(r.ie), "end": r.end, "filed": r.filed, "ebit_src": src}
    return None


def matched_beta(rr, m, min_obs=120):
    """OLS slope with intercept of each column of rr on m, on dates where both exist."""
    M = pd.DataFrame(np.repeat(m.values[:, None], rr.shape[1], axis=1), index=rr.index, columns=rr.columns).where(rr.notna())
    n = rr.notna().sum()
    mx, my = M.mean(), rr.mean()
    cov = ((M - mx) * (rr - my)).sum() / (n - 1)
    var = ((M - mx) ** 2).sum() / (n - 1)
    return (cov / var).where(n >= min_obs)


members, diag, fallback_rows = [], [], []
for i, R in enumerate(rebal):
    nxt = rebal[i + 1] if i + 1 < len(rebal) else END
    win = close.loc[:R].iloc[-252:]
    hist_ok = win.notna().sum() >= 120
    scr = raw_scr[raw_scr.R == R].set_index("sym")
    valid = scr.raw_close.notna() & scr.raw_dvol.notna() & (scr.ratio_cv <= 0.02)
    px_R = scr.raw_close.where(valid).reindex(close.columns)
    dv_R = scr.raw_dvol.where(valid).reindex(close.columns)
    no_raw = hist_ok & px_R.isna() & close.loc[R].notna()
    elig = hist_ok & (px_R >= 1.0) & dv_R.notna()
    cand = dv_R[elig].sort_values(ascending=False).head(3000)
    rows, drop = [], {"no_sic": 0, "financial": 0, "no_coverage": 0}
    for s, dv in cand.items():
        try: sc = int(sic.get(s)) if sic.get(s) else None
        except ValueError: sc = None
        if sc is None: drop["no_sic"] += 1; continue
        if 6000 <= sc <= 6799: drop["financial"] += 1; continue
        cv = coverage(cik[s], R)
        if cv is None: drop["no_coverage"] += 1; continue
        rows.append({"sym": s, "cik": cik[s], "sic": sc, "dvol": dv, "price": px_R[s], "px_src": str(scr.source.get(s, "")).split(":")[0], **cv})
    U = pd.DataFrame(rows).sort_values("dvol", ascending=False).drop_duplicates("cik").set_index("sym")
    if PROFITABLE: U = U[U.ebit > 0]
    rr = ret[U.index].loc[:R].iloc[-252:]
    U["beta"] = matched_beta(rr, spy.loc[rr.index])
    U["logdv"] = np.log(U.dvol)
    U["rank"] = U.coverage.rank(method="first")
    U["q"] = pd.qcut(U["rank"], 5, labels=Q).astype(str)
    U["weak"] = 1 - (U["rank"] - 1) / (len(U) - 1)          # 1 = weakest, 0 = strongest
    U["top500"] = U.dvol.rank(ascending=False) <= 500
    lb = last_bar.reindex(U.index)
    U["died"] = lb < nxt - pd.Timedelta(days=10)
    U["delisted"] = U["died"] & pd.Series(["-" in s for s in U.index], index=U.index)
    U["start"], U["stop"] = R, nxt
    members.append(U)
    diag.append({"rebalance": str(R.date()), "traded_without_valid_raw_price": int(no_raw.sum()), "liquid_candidates": int(len(cand)), **drop,
                 "names": int(len(U)), "issuers": int(U.cik.nunique()), "rebuilt_price_pct": round(float((U.px_src == "rebuilt").mean() * 100), 1),
                 **{f"{q}_median_coverage": round(float(U.coverage[U.q == q].median()), 2) for q in Q},
                 **{f"{q}_beta": round(float(U.beta[U.q == q].mean()), 2) for q in ("Q1", "Q5")},
                 **{f"{q}_lossmaking_pct": round(float((U.ebit[U.q == q] < 0).mean() * 100), 1) for q in ("Q1", "Q5")},
                 **{f"{q}_top500_pct": round(float(U.top500[U.q == q].mean() * 100), 1) for q in ("Q1", "Q5")},
                 **{f"{q}_stopped_in_year_pct": round(float(U.died[U.q == q].mean() * 100), 1) for q in ("Q1", "Q5")},
                 **{f"{q}_delisted_in_year_pct": round(float(U.delisted[U.q == q].mean() * 100), 1) for q in ("Q1", "Q5")},
                 "ebit_from_pretax_pct": round(float((U.ebit_src == "pretax").mean() * 100), 1)})
    print(diag[-1]["rebalance"], len(cand), len(U), "no raw:", int(no_raw.sum()), flush=True)
M = pd.concat(members)


# ---------------------------------------------------------------- daily baskets and weekly series
def baskets(groups):
    """groups: function(U) -> dict name -> list of symbols. Daily equal-weight returns within each holding period."""
    parts = []
    for U in members:
        r = ret.loc[(ret.index > U.start.iloc[0]) & (ret.index <= U.stop.iloc[0])]
        parts.append(pd.DataFrame({k: r[v].mean(axis=1) for k, v in groups(U).items()}))
    return pd.concat(parts)


B = baskets(lambda U: {q: U.index[U.q == q] for q in Q})
IWM = etf_daily("IWM").pct_change().reindex(B.index)
B["SPY"] = spy.loc[B.index]; B["IWM"] = IWM
B["LS"] = B.Q1 - B.Q5


def weekly(s):
    """Compound daily returns to Friday weeks; label each week by its last actual trading day; keep weeks with >= 3 days."""
    p = s.index.to_period("W-FRI")
    g = (1 + s).groupby(p)
    out = g.prod(min_count=1) - 1
    n = s.groupby(p).count()
    lastday = pd.Series(s.index, index=s.index).groupby(p).max()
    out.index = lastday.values
    return out[(n >= 3).values]


def wk_level(s):
    s = s.dropna(); p = s.index.to_period("W-FRI"); g = s.groupby(p).last(); g.index = pd.Series(s.index, index=s.index).groupby(p).max().values; return g


W = pd.DataFrame({c: weekly(B[c]) for c in Q + ["SPY", "IWM", "LS"]})
W = W[W.index.dayofweek >= 3]                      # weekly label must be a Thu/Fri close (drops the final partial week)
baaw = wk_level(baa)
baaw.index = baaw.index.to_period("W-FRI")
dB = (baaw.diff() * 100)
W["dBAA"] = dB.reindex(W.index.to_period("W-FRI")).values
W = W.dropna(subset=["dBAA"])
# regime thresholds: fixed on the full study window, Jul 2010 - Dec 2026, whatever the run's start
fixed = dB[(dB.index.start_time >= pd.Timestamp("2010-06-26")) & (dB.index.end_time <= END)]
lo, hi = fixed.quantile(0.10), fixed.quantile(0.90)
W["regime"] = np.where(W.dBAA >= hi, "Widening", np.where(W.dBAA <= lo, "Tightening", "Quiet"))
baa_lvl = wk_level(baa)
stress_s = (baa_lvl - baa_lvl.rolling(52, min_periods=26).min()) >= 0.50

# ---------------------------------------------------------------- cross-sectional (Fama-MacBeth) weak coefficient
lr = np.log1p(ret)
p_all = lr.index.to_period("W-FRI")
wk_stock = np.expm1(lr.groupby(p_all).sum(min_count=3))
wk_first = pd.Series(lr.index, index=lr.index).groupby(p_all).min()
wk_last = pd.Series(lr.index, index=lr.index).groupby(p_all).max()
fm = []
for U in members:
    X = U.dropna(subset=["beta"])
    b = X.beta.clip(X.beta.quantile(0.01), X.beta.quantile(0.99))
    z = lambda s: (s - s.mean()) / s.std()
    Xm = np.column_stack([np.ones(len(X)), X.weak.values, z(b).values, z(X.logdv).values])
    inside = wk_stock.index[(wk_first > U.start.iloc[0]).values & (wk_last <= U.stop.iloc[0]).values]
    for p in inside:
        y = wk_stock.loc[p, X.index].values
        k = np.isfinite(y)
        if k.sum() < 200: continue
        coef = np.linalg.lstsq(Xm[k], y[k], rcond=None)[0]
        coef_raw = np.linalg.lstsq(Xm[k][:, :2], y[k], rcond=None)[0]
        fm.append({"week": wk_last[p], "weak": coef[1], "weak_raw": coef_raw[1], "n": int(k.sum())})
F = pd.DataFrame(fm).set_index("week")
W = W.join(F[["weak", "weak_raw"]], how="left")


# ---------------------------------------------------------------- statistics
def nw_ols(y, X, lags=4, const=True):
    X = np.column_stack(([np.ones(len(y))] if const else []) + [np.asarray(c, float) for c in X]); y = np.asarray(y, float)
    b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
    XtXi = np.linalg.inv(X.T @ X); S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1); G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None]); S += w * (G + G.T)
    V = XtXi @ S @ XtXi
    return b, np.sqrt(np.diag(V)), V


def regime_stats(s, reg, lags=4):
    """Means by regime from a regression on regime dummies over the consecutive weekly series, Newey-West SEs."""
    d = pd.DataFrame({"y": s, "r": reg}).dropna()
    D_ = [(d.r == g).astype(float).values for g in ORDER]
    b, se, V = nw_ols(d.y.values * 100, D_, lags=lags, const=False)
    out = {g: {"avg_weekly_pct": round(float(b[j]), 3), "ci_low": round(float(b[j] - 1.96 * se[j]), 3), "ci_high": round(float(b[j] + 1.96 * se[j]), 3),
               "weeks": int((d.r == g).sum())} for j, g in enumerate(ORDER)}
    diff = b[2] - b[0]; sd = np.sqrt(V[2, 2] + V[0, 0] - 2 * V[0, 2])
    out["Widening minus Tightening"] = {"avg_weekly_pct": round(float(diff), 3), "t": round(float(diff / sd), 2)}
    return out


def daily_sum_ci(h, lags=5):
    """Sum of daily returns with a Newey-West long-run variance."""
    x = h.values - h.values.mean(); n = len(x)
    lrv = x @ x / n
    for L in range(1, min(lags, n - 1) + 1):
        lrv += 2 * (1 - L / (lags + 1)) * (x[L:] @ x[:-L]) / n
    return h.sum(), np.sqrt(max(lrv, 0) * n)


CODE = open(os.path.abspath(__file__)).read()


def save(name, rows, inputs):
    json.dump({"rows": rows, "meta": [{"label": "analyze.py", "value": CODE, "type": "code", "lang": "python"}, {"label": "Input", "value": inputs}]},
              open(f"{OUT}/{name}{TAG}.json", "w"), allow_nan=False, indent=1, default=str)


# ---------------------------------------------------------------- 1. regime table (pre-registered test 1 and 3)
reg_rows = []
names = {"LS": "Weakest minus strongest", "weak": "Weak minus strong, beta and size neutral", "weak_raw": "Weak minus strong, no controls (rank slope)"}
for q in Q + ["LS", "SPY", "weak", "weak_raw"]:
    st = regime_stats(W[q], W.regime)
    for g in ORDER + ["Widening minus Tightening"]:
        reg_rows.append({"regime": g, "series": names.get(q, LAB.get(q, q)), **st[g]})
save("regime_returns", {"rows": reg_rows, "thresholds_bp": {"tightening_at_or_below": round(float(lo), 2), "widening_at_or_above": round(float(hi), 2)},
                        "weeks_total": int(len(W)), "first_week": str(W.index[0].date()), "last_week": str(W.index[-1].date()),
                        "fm_weeks": int(W.weak.notna().sum())},
     "Average weekly return by the week's change in BAA10Y (top/bottom 10% of weekly changes, Jul 2010 - Dec 2026). Weekly long-short = compounded daily Q1-Q5. 95% CI and t: Newey-West, 4 lags, regression on regime dummies.")

# ---------------------------------------------------------------- 2. time-series regressions (test 2) + HYG-IEF (exploratory)
ts = {}
W["HYX"] = (weekly(etf_daily("HYG").pct_change().reindex(B.index)) - weekly(etf_daily("IEF").pct_change().reindex(B.index))).reindex(W.index)
for q in ["LS", "Q1", "Q5", "weak"]:
    d = W.dropna(subset=[q])
    b, se, _ = nw_ols(d[q] * 100, [d.SPY * 100, d.dBAA / 10])
    b2, se2, _ = nw_ols(d[q] * 100, [d.dBAA / 10])
    ts[q] = {"alpha_pct_wk": round(b[0], 3), "spy_beta": round(b[1], 3), "per_10bp_baa_pct": round(b[2], 3), "t_baa": round(b[2] / se[2], 2),
             "no_mkt_per_10bp_baa_pct": round(b2[1], 3), "no_mkt_t": round(b2[1] / se2[1], 2), "weeks": int(len(d))}
    if q in ("LS", "weak"):
        d = d.dropna(subset=["HYX"])
        b, se, _ = nw_ols(d[q] * 100, [d.SPY * 100, d.HYX * 100])
        b2, se2, _ = nw_ols(d[q] * 100, [d.HYX * 100])
        ts[q + "_hyg_ief"] = {"per_1pct_hyx_after_mkt": round(b[2], 3), "t_after_mkt": round(b[2] / se[2], 2),
                              "per_1pct_hyx_alone": round(b2[1], 3), "t_alone": round(b2[1] / se2[1], 2), "weeks": int(len(d))}
save("timeseries_regressions", ts, "Weekly return (%) = a + b*SPY (%) + c*(weekly BAA10Y change / 10bp), Newey-West 4 lags (ex post: uses the same week's SPY). HYG-IEF rows added after seeing results.")

# ---------------------------------------------------------------- 3. growth index (chart 1)
idx = (1 + B[Q + ["SPY"]].fillna(0)).cumprod() * 100
wi = idx.groupby(idx.index.to_period("W-FRI")).tail(1)
yrs = (idx.index[-1] - idx.index[0]).days / 365.25
save("index", {"rows": [{"date": str(d.date()), "weakest": round(float(r.Q1), 2), "strongest": round(float(r.Q5), 2), "spy": round(float(r.SPY), 2)} for d, r in wi.iterrows()],
               "stress_weeks": [str(d.date()) for d in stress_s[stress_s].index if d >= B.index[0]],
               "totals": {q: round(float(idx[q].iloc[-1] - 100), 1) for q in Q + ["SPY"]},
               "cagr": {q: round(float(((idx[q].iloc[-1] / 100) ** (1 / yrs) - 1) * 100), 2) for q in Q + ["SPY"]},
               "start": str(B.index[0].date()), "end": str(B.index[-1].date())},
     "Equal-weight daily total returns by interest-coverage fifth, rebalanced each June; 100 = first day; dates are actual last trading days of each week. Stress = BAA10Y >= 0.50pp above its trailing 52-week low.")

# ---------------------------------------------------------------- 4. hedges (revised brief)
HEDGES = {"SPY, 1-year beta": (["SPY"], 252), "SPY, 2-year beta": (["SPY"], 504), "IWM, 1-year beta": (["IWM"], 252),
          "SPY + IWM, 1-year betas": (["SPY", "IWM"], 252), "SPY + IWM, 2-year betas": (["SPY", "IWM"], 504)}
D = B[["LS", "SPY", "IWM"]]


def betas_at(t, cols, win, min_obs=150):
    h = D.loc[D.index < t].dropna(subset=["LS"] + cols).iloc[-win:]
    if len(h) < min_obs: return None, len(h)
    X = np.column_stack([np.ones(len(h))] + [h[c].values for c in cols])
    return np.linalg.lstsq(X, h.LS.values, rcond=None)[0][1:], len(h)


def spy_window(lo_, hi_):
    c = (1 + D.SPY.loc[lo_:hi_].fillna(0)).cumprod(); pk = c.idxmax(); tr = c.loc[pk:].idxmin(); return pk, tr


EPI = {"2011 debt ceiling, euro crisis": ("2011-03-01", "2011-12-31"), "2015-16 energy credit stress": ("2015-04-01", "2016-03-31"),
       "Q4 2018": ("2018-09-01", "2018-12-31"), "2020 Covid crash": ("2020-01-01", "2020-04-30"), "2022 rate shock": ("2022-01-01", "2022-12-31")}
EPI = {k: spy_window(*v) for k, v in EPI.items() if pd.Timestamp(v[0]) > B.index[0]}
EPI["2026, since the high-yield low"] = (pd.Timestamp("2026-08-28"), END)

ep_rows, eh = [], []
for k, (a, b_) in EPI.items():
    seg = D.loc[(D.index > a) & (D.index <= b_)].dropna(subset=["LS"])
    if len(seg) < 10 or D.loc[D.index < a].LS.notna().sum() < 150: continue
    r = B.loc[seg.index]; tot = (1 + r.fillna(0)).prod() - 1
    ep_rows.append({"episode": k, "start": str(a.date()), "end": str(b_.date()), "days": int(len(seg)),
                    "weakest_pct": round(float(tot.Q1 * 100), 1), "strongest_pct": round(float(tot.Q5 * 100), 1), "spy_pct": round(float(tot.SPY * 100), 1),
                    "baa10y_change_bp": round(float((baa.loc[:b_].iloc[-1] - baa.loc[:a].iloc[-1]) * 100)),
                    "hy_oas_change_bp": round(float((hy.loc[:b_].iloc[-1] - hy.loc[:a].iloc[-1]) * 100)) if a >= hy.index[0] else None,
                    "ccc_oas_change_bp": round(float((ccc.loc[:b_].iloc[-1] - ccc.loc[:a].iloc[-1]) * 100)) if a >= ccc.index[0] else None})
    for hname, (cols, win) in [("Unhedged", ([], 0))] + list(HEDGES.items()):
        if cols:
            bb, used = betas_at(a, cols, win)
            if bb is None: continue
            h = seg.LS - seg[cols].fillna(0).values @ bb
        else:
            bb, used, h = [], 0, seg.LS
        tot_, sd = daily_sum_ci(h)
        path = h.cumsum() * 100
        eh.append({"episode": k, "start": str(a.date()), "end": str(b_.date()), "days": int(len(seg)), "hedge": hname,
                   "betas": [round(float(x), 2) for x in bb], "beta_days": int(used),
                   "gap_pts": round(float(tot_ * 100), 1), "ci_low": round(float((tot_ - 1.96 * sd) * 100), 1), "ci_high": round(float((tot_ + 1.96 * sd) * 100), 1),
                   "path_min_pts": round(float(path.min()), 1), "path_min_date": str(path.idxmin().date()),
                   "path_max_pts": round(float(path.max()), 1), "path_max_date": str(path.idxmax().date())})
save("episodes", ep_rows, "Cumulative basket returns over each episode window (rule-based: SPY closing peak to the following trough in each named period; 2026 from the ICE HY OAS low).")
save("episode_hedges", eh, "Weak-minus-strong gap over each episode = sum of daily (Q1 - Q5), percentage points, before and after subtracting beta x benchmark; "
     "betas on the days before the episode (2011: about 210 days, so 1- and 2-year versions coincide). 95% CI: Newey-West long-run variance, 5 lags; ignores "
     "estimation error in the betas. Path min/max = extremes of the running sum.")

# weekly hedged series, betas re-estimated each month start on prior data; identical weeks for every hedge and the unhedged gap
dl = {"Unhedged": D.LS.copy()}  # masked below to the days every hedge covers
for hname, (cols, win) in HEDGES.items():
    out = pd.Series(np.nan, index=D.index)
    for _, ix in D.groupby(D.index.to_period("M")).groups.items():
        bb, _ = betas_at(ix[0], cols, win)
        if bb is None: continue
        seg = D.loc[ix]; out.loc[ix] = seg.LS - seg[cols].fillna(0).values @ bb
    dl[hname] = out
DL = pd.DataFrame(dl); DL = DL[DL.notna().all(axis=1)]          # identical daily observations for every series
WH = pd.DataFrame({k: weekly(DL[k]) for k in DL.columns}).reindex(W.index)
common = WH.notna().all(axis=1)
WH = WH[common]
rh = []
for hname in WH.columns:
    st = regime_stats(WH[hname], W.regime[common])
    for g in ORDER + ["Widening minus Tightening"]:
        rh.append({"hedge": hname, "regime": g, **st[g]})
save("regime_hedged", {"rows": rh, "first_week": str(WH.index[0].date()), "weeks": int(len(WH))},
     "Weekly weak-minus-strong (compounded daily Q1-Q5) by Baa-Treasury regime, unhedged and after hedging with betas re-estimated each month on the prior 252/504 days; "
     "all on the same weeks (those where every hedge is defined). Newey-West 4 lags.")

# ---------------------------------------------------------------- 5. recent overlay (ICE OAS, pilot definitions)
def lvl_p(v):
    v = v.dropna(); g = v.groupby(v.index.to_period("W-FRI")).last(); return g
S = pd.DataFrame({k: lvl_p(v) for k, v in {"hy": hy, "ig": ig, "ccc": ccc}.items()}).diff() * 100   # indexed by calendar week
Jw = W.join(WH[["Unhedged", "SPY + IWM, 1-year betas"]], how="left")
Jw.index = Jw.index.to_period("W-FRI")
J = Jw.join(S, how="inner").dropna(subset=["hy", "ig", "ccc"])
J = J[J.index >= J.index[0]]
J["pr"] = np.select([(J.hy >= 10) & (J.ig >= 3), (J.ccc >= 20) & (J.ig < 3), J.hy <= -10], ["Broad widening", "Narrow widening", "Tightening"], "Quiet")
PR = ["Tightening", "Quiet", "Narrow widening", "Broad widening"]
rec = []
for q, lab in [("Q1", "Weakest fifth"), ("Q5", "Strongest fifth"), ("Unhedged", "Weak minus strong, unhedged"),
               ("SPY + IWM, 1-year betas", "Weak minus strong, SPY + IWM hedge"), ("weak", "Weak minus strong, beta and size neutral (rank slope)")]:
    d = J[[q, "pr"]].copy(); d[q] = d[q].fillna(0); d["miss"] = J[q].isna()   # keep calendar spacing; missing weeks get a dummy
    X = [(d.pr == g).astype(float).values * (~d.miss).values for g in PR] + ([d.miss.astype(float).values] if d.miss.any() else [])
    b, se, _ = nw_ols(d[q].values * 100, X, lags=4, const=False)
    for j, g in enumerate(PR):
        rec.append({"regime": g, "series": lab, "avg_weekly_pct": round(float(b[j]), 3), "ci_low": round(float(b[j] - 1.96 * se[j]), 3),
                    "ci_high": round(float(b[j] + 1.96 * se[j]), 3), "weeks": int(((d.pr == g) & ~d.miss).sum())})
save("recent_overlay", {"rows": rec, "first_week": str(J.index[0].end_time.date()), "last_week": str(J.index[-1].end_time.date()), "weeks": int(len(J))},
     "Dec 2023 - Dec 2026 calendar weeks with ICE BofA OAS (FRED), pilot regime definitions, long-window universe. Regime means estimated jointly with regime dummies on the consecutive weekly series; Newey-West 4 lags.")

# ---------------------------------------------------------------- 6. size split (pre-registered robustness)
sub = []
for lab, sel in [("Largest 500 by dollar volume", lambda U: U.top500), ("Rest of universe", lambda U: ~U.top500)]:
    def grp(U, sel=sel):
        U2 = U[sel(U)]
        if len(U2) < 100: return {"Q1": [], "Q5": []}
        qq = pd.qcut(U2.coverage.rank(method="first"), 5, labels=Q).astype(str)
        return {"Q1": U2.index[qq == "Q1"], "Q5": U2.index[qq == "Q5"]}
    bb = baskets(grp).dropna()
    ls = weekly(bb.Q1 - bb.Q5).reindex(W.index).dropna()
    st = regime_stats(ls, W.regime.reindex(ls.index))
    b, se, _ = nw_ols(ls * 100, [W.SPY.reindex(ls.index) * 100, W.dBAA.reindex(ls.index) / 10])
    sub.append({"universe": lab, **{f"LS_{g.lower()}_pct": st[g]["avg_weekly_pct"] for g in ORDER}, "LS_per_10bp_after_mkt": round(b[2], 3), "t": round(b[2] / se[2], 2)})
save("size_split", sub, "Weakest-minus-strongest fifth re-sorted inside each size group; regime averages and BAA10Y slope after SPY (Newey-West).")

# ---------------------------------------------------------------- 7. diagnostics
held = {q: set(M.index[M.q == q]) for q in ("Q1", "Q5")}
audit = []
for (d0, s) in big.stack()[lambda x: x].index:
    if s == "SPY": continue
    m_ = [U for U in members if U.start.iloc[0] < d0 <= U.stop.iloc[0] and s in U.index]
    if m_:
        cs = close[s].dropna(); k = cs.index.get_loc(d0)
        audit.append({"date": str(d0.date()), "sym": s, "fifth": m_[0].loc[s, "q"], "close_before": round(float(cs.iloc[k - 1]), 4), "close": round(float(cs.iloc[k]), 4),
                      "close_next": round(float(cs.iloc[k + 1]), 4) if k + 1 < len(cs) else None, "dropped_as_spike": bool(dropped_300.loc[d0, s])})
save("universe_summary", {"unique_securities": int(M.index.nunique()), "unique_issuers": int(M.cik.nunique()),
                          "unique_delisted_securities": int(sum("-" in x for x in M.index.unique())),
                          "unique_delisted_issuers": int(M[[("-" in x) for x in M.index]].cik.nunique()),
                          "stock_years": int(len(M)), "stopped_in_holding_year_pct": round(float(M.died.mean() * 100), 1),
                          "q1_lossmaking_pct": round(float((M.ebit[M.q == "Q1"] < 0).mean() * 100), 1),
                          "q1_beta_mean": round(float(M.beta[M.q == "Q1"].mean()), 2), "q5_beta_mean": round(float(M.beta[M.q == "Q5"].mean()), 2),
                          "stock_years_ebit_from_pretax_pct": round(float((M.ebit_src == "pretax").mean() * 100), 1),
                          "over_300pct_days_in_held_names": audit, "corporate_action_overrides": OVR.assign(common_from=OVR.common_from.astype(str)).to_dict("records")},
     "Pooled across all yearly rebalances.")
save("universe_diagnostics", diag, "Per-rebalance universe size and fifth characteristics.")

print(pd.DataFrame(reg_rows).query("series in ['Weakest minus strongest','Weak minus strong, beta and size neutral']").to_string())
print(json.dumps(ts)); print(pd.DataFrame(eh).query("hedge in ['Unhedged','SPY + IWM, 1-year betas']").to_string()); print(pd.DataFrame(rh).to_string())
print(pd.DataFrame(sub).to_string()); print("thresholds", lo, hi, "weeks", len(W))
