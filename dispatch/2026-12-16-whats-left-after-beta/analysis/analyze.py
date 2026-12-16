"""Step 5. Do weak balance sheets get hit first when credit spreads widen? July 2010 - December 2026.

Implements PREREGISTRATION.md. Inputs from the earlier steps live in $WORK; every number in the article comes from
a JSON file this script writes to ./out/.
"""
import json, os, sys
import numpy as np, pandas as pd

WORK = os.environ.get("JUNK_WORK", "/private/tmp/claude-501/s/858678149708/scratchpad/junk")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = f"{HERE}/out"; os.makedirs(OUT, exist_ok=True)
CLIP = "--clip" in sys.argv          # robustness: pilot's +/-40% daily clip
PROFITABLE = "--profitable" in sys.argv  # robustness: sort only firms with EBIT > 0
FROM2012 = "--from2012" in sys.argv      # robustness: skip 2010-11, when few small companies filed XBRL
TAG = ("_clip" if CLIP else "") + ("_profitable" if PROFITABLE else "") + ("_from2012" if FROM2012 else "")
Q = ["Q1", "Q2", "Q3", "Q4", "Q5"]
LAB = {"Q1": "Weakest fifth", "Q2": "Q2", "Q3": "Q3", "Q4": "Q4", "Q5": "Strongest fifth"}

# ---------------------------------------------------------------- inputs
close = pd.read_parquet(f"{WORK}/close.parquet").astype("float64")
dvol = pd.read_parquet(f"{WORK}/dvol.parquet").astype("float64")
cmap = json.load(open(f"{WORK}/cikmap.json"))
fund = pd.read_parquet(f"{WORK}/fundamentals.parquet")
fund = fund.sort_values(["cik", "end", "filed"])


def fred(s):
    d = pd.read_csv(f"{WORK}/fred/{s}.csv", index_col=0, parse_dates=True)[s]
    return pd.to_numeric(d, errors="coerce").dropna()


baa = fred("BAA10Y"); hy = fred("BAMLH0A0HYM2"); ccc = fred("BAMLH0A3HYC"); ig = fred("BAMLC0A0CM")

ret = close.pct_change(fill_method=None)
ret = ret.mask(ret > 3.0)                      # >+300% in a day: data error
if CLIP: ret = ret.clip(-0.4, 0.4)
spy = ret.pop("SPY"); close = close.drop(columns="SPY"); dvol = dvol.drop(columns="SPY")
days = close.index
END = days[-1]

# ---------------------------------------------------------------- yearly universe
rebal = [days[days <= f"{y}-06-30"][-1] for y in range(2012 if FROM2012 else 2010, 2027)]
sic = {k: v["sic"] for k, v in cmap.items()}
cik = {k: int(v["cik"]) for k, v in cmap.items() if v["cik"]}
fund_by = {c: g for c, g in fund.groupby("cik")}


def coverage(c, R):
    g = fund_by.get(c)
    if g is None: return None
    g = g[(g.filed <= R) & (g.end >= R - pd.DateOffset(months=15))]
    if g.empty: return None
    g = g[g.end == g.end.max()].sort_values("filed", ascending=False)
    first = lambda col: next((v for v in g[col] if pd.notna(v)), None)
    ie, oi, pre = first("ie"), first("oi"), first("pretax")
    if ie is None or ie == 0: return None
    ebit = oi if oi is not None else (pre + abs(ie) if pre is not None else None)
    if ebit is None: return None
    return {"coverage": ebit / abs(ie), "ebit": ebit, "ie": abs(ie), "end": g.end.iloc[0], "ebit_src": "oi" if oi is not None else "pretax"}


members, diag = [], []
for i, R in enumerate(rebal):
    nxt = rebal[i + 1] if i + 1 < len(rebal) else END
    win = close.loc[:R].iloc[-252:]
    ok = (win.notna().sum() >= 120) & (close.loc[R] >= 1.0)
    med = dvol.loc[:R].iloc[-63:].median()
    cand = med[ok & med.notna()].sort_values(ascending=False).head(3000)
    rows, drop = [], {"no_sic": 0, "financial": 0, "no_coverage": 0}
    for s, dv in cand.items():
        try: sc = int(sic.get(s)) if sic.get(s) else None
        except ValueError: sc = None
        if sc is None: drop["no_sic"] += 1; continue
        if 6000 <= sc <= 6799: drop["financial"] += 1; continue
        cv = coverage(cik[s], R)
        if cv is None: drop["no_coverage"] += 1; continue
        rows.append({"sym": s, "cik": cik[s], "sic": sc, "dvol": dv, **cv})
    U = pd.DataFrame(rows).sort_values("dvol", ascending=False).drop_duplicates("cik").set_index("sym")
    if PROFITABLE: U = U[U.ebit > 0]
    # beta to SPY, 252 trading days to R
    rr = ret[U.index].loc[:R].iloc[-252:]; m = spy.loc[rr.index]
    cov_ = rr.sub(rr.mean()).mul(m - m.mean(), axis=0).sum() / (rr.notna().sum() - 1)
    U["beta"] = (cov_ / m.var()).where(rr.notna().sum() >= 120)
    U["logdv"] = np.log(U.dvol)
    U["rank"] = U.coverage.rank(method="first")
    U["q"] = pd.qcut(U["rank"], 5, labels=Q).astype(str)
    U["weak"] = 1 - (U["rank"] - 1) / (len(U) - 1)          # 1 = weakest, 0 = strongest
    U["top500"] = U.dvol.rank(ascending=False) <= 500
    last = close[U.index].loc[:nxt].apply(lambda s: s.last_valid_index())
    U["died"] = last < nxt - pd.Timedelta(days=10)
    U["delisted"] = U["died"] & pd.Series(["-" in s for s in U.index], index=U.index)
    U["start"], U["stop"] = R, nxt
    members.append(U)
    diag.append({"rebalance": str(R.date()), "liquid_candidates": int(len(cand)), **drop, "names": int(len(U)),
                 **{f"{q}_median_coverage": round(float(U.coverage[U.q == q].median()), 2) for q in Q},
                 **{f"{q}_beta": round(float(U.beta[U.q == q].mean()), 2) for q in ("Q1", "Q5")},
                 **{f"{q}_lossmaking_pct": round(float((U.ebit[U.q == q] < 0).mean() * 100), 1) for q in ("Q1", "Q5")},
                 **{f"{q}_top500_pct": round(float(U.top500[U.q == q].mean() * 100), 1) for q in ("Q1", "Q5")},
                 **{f"{q}_delisted_in_year_pct": round(float(U.delisted[U.q == q].mean() * 100), 1) for q in ("Q1", "Q5")},
                 "ebit_from_pretax_pct": round(float((U.ebit_src == "pretax").mean() * 100), 1)})
    print(diag[-1]["rebalance"], len(cand), len(U), flush=True)
M = pd.concat(members)

# ---------------------------------------------------------------- daily baskets
def baskets(sel):
    parts = []
    for U in members:
        U = U[sel(U)]
        r = ret.loc[(ret.index > U.start.iloc[0]) & (ret.index <= U.stop.iloc[0])]
        parts.append(pd.DataFrame({q: r[U.index[U.q == q]].mean(axis=1) for q in Q}))
    return pd.concat(parts)


B = baskets(lambda U: U.q.notna())
B["SPY"] = spy.loc[B.index]
wkid = B.index.to_period("W-FRI")
W = (1 + B).groupby(wkid).prod() - 1                 # weekly returns
W.index = W.index.to_timestamp(how="end").normalize()
W = W.iloc[:-1] if B.index[-1].dayofweek != 4 else W  # drop the final partial week from weekly tests
W["LS"] = W.Q1 - W.Q5


def wk_level(s):
    s = s.dropna(); g = s.groupby(s.index.to_period("W-FRI")).last(); g.index = g.index.to_timestamp(how="end").normalize(); return g


baaw = wk_level(baa)
dB = (baaw.diff() * 100).reindex(W.index)            # weekly change, bp
W["dBAA"] = dB
W = W.dropna(subset=["dBAA"])
lo, hi = W.dBAA.quantile(0.10), W.dBAA.quantile(0.90)
W["regime"] = np.where(W.dBAA >= hi, "Widening", np.where(W.dBAA <= lo, "Tightening", "Quiet"))
lvl = baaw.reindex(W.index)
stress = (baaw - baaw.rolling(52, min_periods=26).min()).reindex(W.index) >= 0.50

# ---------------------------------------------------------------- cross-sectional (Fama-MacBeth) weak coefficient
lr = np.log1p(ret)
wk_stock = np.expm1(lr.groupby(lr.index.to_period("W-FRI")).sum(min_count=3))
wk_stock.index = wk_stock.index.to_timestamp(how="end").normalize()
fm = []
for U in members:
    X = U.dropna(subset=["beta"])
    wks = W.index[(W.index > U.start.iloc[0]) & (W.index <= U.stop.iloc[0] + pd.Timedelta(days=6))]
    b = X.beta.clip(X.beta.quantile(0.01), X.beta.quantile(0.99))
    z = lambda s: (s - s.mean()) / s.std()
    Xm = np.column_stack([np.ones(len(X)), X.weak.values, z(b).values, z(X.logdv).values])
    for w in wks:
        y = wk_stock.loc[w, X.index].values if w in wk_stock.index else None
        if y is None: continue
        k = np.isfinite(y)
        if k.sum() < 200: continue
        coef = np.linalg.lstsq(Xm[k], y[k], rcond=None)[0]
        coef_raw = np.linalg.lstsq(Xm[k][:, :2], y[k], rcond=None)[0]
        fm.append({"week": w, "weak": coef[1], "beta": coef[2], "size": coef[3], "weak_raw": coef_raw[1], "n": int(k.sum())})
F = pd.DataFrame(fm).drop_duplicates("week").set_index("week")
W = W.join(F[["weak", "weak_raw", "beta", "size"]], how="left")


# ---------------------------------------------------------------- stats helpers
def ci(x):
    x = pd.Series(x).dropna(); m = x.mean(); se = x.std(ddof=1) / np.sqrt(len(x))
    return round(float(m * 100), 3), round(float((m - 1.96 * se) * 100), 3), round(float((m + 1.96 * se) * 100), 3), int(len(x))


def nw_ols(y, X, lags=4):
    X = np.column_stack([np.ones(len(y))] + [np.asarray(c, float) for c in X]); y = np.asarray(y, float)
    b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; n = len(y)
    XtXi = np.linalg.inv(X.T @ X); S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1); G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None]); S += w * (G + G.T)
    V = XtXi @ S @ XtXi
    return b, np.sqrt(np.diag(V))


CODE = open(os.path.abspath(__file__)).read()


def save(name, rows, inputs):
    json.dump({"rows": rows, "meta": [{"label": "analyze.py", "value": CODE, "type": "code", "lang": "python"},
                                      {"label": "Input", "value": inputs}]},
              open(f"{OUT}/{name}{TAG}.json", "w"), allow_nan=False, indent=1, default=str)


ORDER = ["Tightening", "Quiet", "Widening"]
reg_rows = []
for g in ORDER:
    x = W[W.regime == g]
    for q in Q + ["LS", "SPY", "weak", "weak_raw"]:
        m, l, h, n = ci(x[q])
        reg_rows.append({"regime": g, "series": {"LS": "Weakest minus strongest", "weak": "Weak minus strong, beta and size neutral",
                                                  "weak_raw": "Weak minus strong, no controls (rank slope)"}.get(q, LAB.get(q, q)),
                         "avg_weekly_pct": m, "ci_low": l, "ci_high": h, "weeks": n})
# difference Widening - Tightening for the neutral coefficient
dif = {}
for q in ["LS", "weak", "weak_raw"]:
    a, b_ = W.loc[W.regime == "Widening", q].dropna(), W.loc[W.regime == "Tightening", q].dropna()
    d = a.mean() - b_.mean(); se = np.sqrt(a.var() / len(a) + b_.var() / len(b_))
    dif[q] = {"widening_minus_tightening_pct": round(float(d * 100), 3), "t": round(float(d / se), 2)}
save("regime_returns", {"rows": reg_rows, "thresholds_bp": {"tightening_at_or_below": round(float(lo), 2), "widening_at_or_above": round(float(hi), 2)},
                        "widening_minus_tightening": dif, "weeks_total": int(len(W)), "first_week": str(W.index[0].date()), "last_week": str(W.index[-1].date())},
     "Average weekly return by the week's change in BAA10Y (top/bottom 10% of weekly changes = Widening/Tightening). 95% CI = mean +/- 1.96 SE.")

# time-series regressions
ts = {}
for q in ["LS", "Q1", "Q5", "weak"]:
    d = W.dropna(subset=[q])
    b, se = nw_ols(d[q] * 100, [d.SPY * 100, d.dBAA / 10])
    ts[q] = {"alpha_pct_wk": round(b[0], 3), "spy_beta": round(b[1], 3), "spy_beta_se": round(se[1], 3),
             "per_10bp_baa_pct": round(b[2], 3), "per_10bp_baa_se": round(se[2], 3), "t_baa": round(b[2] / se[2], 2), "weeks": int(len(d))}
    b2, se2 = nw_ols(d[q] * 100, [d.dBAA / 10])
    ts[q].update({"no_mkt_per_10bp_baa_pct": round(b2[1], 3), "no_mkt_t": round(b2[1] / se2[1], 2)})
# exploratory (added after seeing the BAA10Y results, not pre-registered): high-yield proxy HYG minus IEF weekly return
import pyarrow.parquet as pq
def etf(sym):
    tb = pq.read_table(f"/Users/zach/Desktop/github/july-backtester/parquet_data/data/{sym}.parquet", columns=["Datetime", "Close"])
    c = pd.Series(tb.column("Close").to_numpy(), index=pd.DatetimeIndex(tb.column("Datetime").to_pandas()).tz_convert(None).normalize())
    return wk_level(c).pct_change()
W["HYX"] = (etf("HYG") - etf("IEF")).reindex(W.index)
for q in ["LS", "weak"]:
    d = W.dropna(subset=[q, "HYX"])
    b, se = nw_ols(d[q] * 100, [d.SPY * 100, d.HYX * 100])
    b2, se2 = nw_ols(d[q] * 100, [d.HYX * 100])
    ts[q + "_hyg_ief"] = {"spy_beta": round(b[1], 3), "per_1pct_hyx_after_mkt": round(b[2], 3), "t_after_mkt": round(b[2] / se[2], 2),
                          "per_1pct_hyx_alone": round(b2[1], 3), "t_alone": round(b2[1] / se2[1], 2), "weeks": int(len(d))}
save("timeseries_regressions", ts, "Weekly return (%) = a + b*SPY weekly return (%) + c*(weekly BAA10Y change / 10bp); Newey-West 4 lags. weak = beta/size-neutral cross-sectional coefficient.")

# market-hedged weak-minus-strong by decile of the weekly BAA10Y change (chart 3)
d = W.dropna(subset=["LS"]).copy()
bL, _ = nw_ols(d.LS, [d.SPY])
d["hedged"] = d.LS - bL[1] * d.SPY                   # remove the full-sample SPY beta of the long-short
d["dec"] = pd.qcut(d.dBAA.rank(method="first"), 10, labels=range(1, 11)).astype(int)
dec = []
for k, x in d.groupby("dec"):
    m, l, h, n = ci(x.hedged)
    dec.append({"decile": int(k), "dBAA_low_bp": round(float(x.dBAA.min()), 1), "dBAA_high_bp": round(float(x.dBAA.max()), 1),
                "dBAA_mean_bp": round(float(x.dBAA.mean()), 2), "hedged_avg_weekly_pct": m, "ci_low": l, "ci_high": h, "weeks": n,
                "spy_avg_weekly_pct": round(float(x.SPY.mean() * 100), 3)})
save("hedged_by_decile", {"rows": dec, "ls_spy_beta": round(float(bL[1]), 3)},
     "Weakest-minus-strongest weekly return minus its full-sample SPY beta x SPY weekly return, averaged by decile of the weekly BAA10Y change; 95% CI.")

# cumulative indices (chart 1) and neutral spread (chart 3)
idx = (1 + B[Q + ["SPY"]]).cumprod() * 100
wi = idx.groupby(idx.index.to_period("W-FRI")).last(); wi.index = wi.index.to_timestamp(how="end").normalize()
cum_neutral = (1 + W.weak.fillna(0)).cumprod() * 100
cum_raw = (1 + W.LS.fillna(0)).cumprod() * 100
rows = [{"date": str(d.date()), "weakest": round(float(r.Q1), 2), "strongest": round(float(r.Q5), 2), "spy": round(float(r.SPY), 2)} for d, r in wi.iterrows()]
save("index", {"rows": rows, "stress_weeks": [str(d.date()) for d in stress[stress].index],
               "totals": {q: round(float(idx[q].iloc[-1] - 100), 1) for q in Q + ["SPY"]},
               "cagr": {q: round(float((idx[q].iloc[-1] / 100) ** (365.25 / (idx.index[-1] - idx.index[0]).days) - 1) * 100, 2) for q in Q + ["SPY"]},
               "start": str(B.index[0].date()), "end": str(B.index[-1].date())},
     "Equal-weight daily total returns by interest-coverage fifth, rebalanced each June; 100 = first day. Stress = BAA10Y >= 0.50pp above its trailing 52-week low.")
save("neutral_spread", [{"date": str(d.date()), "neutral": round(float(cum_neutral[d]), 2), "raw": round(float(cum_raw[d]), 2),
                         "baa10y": round(float(lvl[d]), 2), "stress": bool(stress[d])} for d in W.index],
     "Cumulative weekly beta-and-size-neutral weak-minus-strong return (Fama-MacBeth weak coefficient) and raw weakest-minus-strongest fifth, with BAA10Y.")



# ---------------------------------------------------------------- hedged weak-minus-strong (revised brief, 16 Dec 2026)
# Daily LS = Q1 - Q5. Hedge = OLS betas of LS on the benchmark(s) over the W trading days before the date (ex ante),
# benchmarks SPY, IWM, or SPY and IWM together; windows 252 and 504 days.
import pyarrow.parquet as pq
def etf_daily(sym):
    tb = pq.read_table(f"/Users/zach/Desktop/github/july-backtester/parquet_data/data/{sym}.parquet", columns=["Datetime", "Close"])
    c = pd.Series(tb.column("Close").to_numpy(), index=pd.DatetimeIndex(tb.column("Datetime").to_pandas()).tz_convert(None).normalize())
    return c[~c.index.duplicated(keep="last")].sort_index().pct_change()
FAC = pd.DataFrame({"SPY": spy, "IWM": etf_daily("IWM")}).reindex(ret.index)
LSd = (B.Q1 - B.Q5).rename("LS")
HEDGES = {"SPY, 1-year beta": (["SPY"], 252), "SPY, 2-year beta": (["SPY"], 504), "IWM, 1-year beta": (["IWM"], 252),
          "SPY + IWM, 1-year betas": (["SPY", "IWM"], 252), "SPY + IWM, 2-year betas": (["SPY", "IWM"], 504)}
D = pd.concat([LSd, FAC], axis=1).loc[:END]


def betas_at(t, cols, win, min_obs=150):
    """OLS betas of daily LS on cols, using the win days strictly before t (LS exists only from July 2010)."""
    h = D.loc[:t].iloc[:-1].dropna(subset=["LS"] + cols).iloc[-win:]
    if len(h) < min_obs: return None, len(h)
    X = np.column_stack([np.ones(len(h))] + [h[c].values for c in cols])
    return np.linalg.lstsq(X, h.LS.values, rcond=None)[0][1:], len(h)


def spy_window(lo, hi):
    c = (1 + FAC.SPY.loc[lo:hi].fillna(0)).cumprod(); pk = c.idxmax(); tr = c.loc[pk:].idxmin(); return pk, tr


EPI = {"2011 debt ceiling, euro crisis": spy_window("2011-03-01", "2011-12-31"),
       "2015-16 energy credit stress": spy_window("2015-04-01", "2016-03-31"),
       "Q4 2018": spy_window("2018-09-01", "2018-12-31"),
       "2020 Covid crash": spy_window("2020-01-01", "2020-04-30"),
       "2022 rate shock": spy_window("2022-01-01", "2022-12-31"),
       "2026, since the high-yield low": (pd.Timestamp("2026-08-28"), END)}
# episodes
eps = EPI
ep_rows = []
for k, (a, b_) in eps.items():
    a, b_ = pd.Timestamp(a), pd.Timestamp(b_)
    if B.loc[:a].shape[0] < 150: continue           # pre-window beta needs at least 150 days (2011 has ~210)
    r = B.loc[(B.index > a) & (B.index <= b_)]
    tot = (1 + r).prod() - 1
    # pre-window betas (252 days) of each basket to SPY, then hedge
    pre = B.loc[:a].iloc[-252:]
    bet = {q: float(np.cov(pre[q], pre.SPY)[0, 1] / pre.SPY.var()) for q in ("Q1", "Q5")}
    hedged = {q: float((1 + (r[q] - bet[q] * r.SPY)).prod() - 1) for q in ("Q1", "Q5")}
    ba0, ba1 = baa.loc[:a].iloc[-1], baa.loc[:b_].iloc[-1]
    ep_rows.append({"episode": k, "start": str(a.date()), "end": str(b_.date()), "weakest_pct": round(float(tot.Q1 * 100), 1),
                    "strongest_pct": round(float(tot.Q5 * 100), 1), "spy_pct": round(float(tot.SPY * 100), 1),
                    "beta_weakest": round(bet["Q1"], 2), "beta_strongest": round(bet["Q5"], 2),
                    "hedged_weakest_pct": round(hedged["Q1"] * 100, 1), "hedged_strongest_pct": round(hedged["Q5"] * 100, 1),
                    "baa10y_change_bp": round(float((ba1 - ba0) * 100)),
                    "hy_oas_change_bp": round(float((hy.loc[:b_].iloc[-1] - hy.loc[:a].iloc[-1]) * 100)) if a >= hy.index[0] else None,
                    "ccc_oas_change_bp": round(float((ccc.loc[:b_].iloc[-1] - ccc.loc[:a].iloc[-1]) * 100)) if a >= ccc.index[0] else None,
                    "pre_window_days": int(len(pre))})
save("episodes", ep_rows, "Cumulative basket returns over named stress windows; hedged = daily basket return minus pre-window 252-day beta x SPY, compounded. Same rule-based windows as episode_hedges.")

eh = []
for k, (a, b_) in EPI.items():
    seg = D.loc[(D.index > a) & (D.index <= b_)].dropna(subset=["LS"])
    n = len(seg)
    if n < 10: continue                              # episode outside this run's sample (e.g. 2011 in --from2012)
    for hname, (cols, win) in [("Unhedged", ([], 0))] + list(HEDGES.items()):
        if cols:
            b, used = betas_at(a, cols, win)
            if b is None: continue
            h = seg.LS - seg[cols].fillna(0).values @ b
        else:
            b, used, h = [], 0, seg.LS
        path = h.cumsum() * 100
        sd = h.std(ddof=1) * np.sqrt(n) * 100
        eh.append({"episode": k, "start": str(a.date()), "end": str(b_.date()), "days": int(n), "hedge": hname,
                   "betas": [round(float(x), 2) for x in b], "beta_days": int(used),
                   "gap_pts": round(float(path.iloc[-1]), 1), "ci_low": round(float(path.iloc[-1] - 1.96 * sd), 1),
                   "ci_high": round(float(path.iloc[-1] + 1.96 * sd), 1),
                   "path_min_pts": round(float(path.min()), 1), "path_min_date": str(path.idxmin().date()),
                   "path_max_pts": round(float(path.max()), 1), "path_max_date": str(path.idxmax().date())})
save("episode_hedges", eh, "Cumulative weak-minus-strong gap over each episode = sum of daily (Q1 - Q5) returns, in percentage points, before and after "
     "subtracting beta x benchmark; betas estimated on the days before the episode starts (fewer than the window when the sample is shorter: "
     "2011 has about 210 days). CI = +/-1.96 x daily SD x sqrt(days), treating days as independent. Path min/max = the extremes of the running sum. "
     "Episode windows: S&P 500 (SPY) closing peak to the following trough within each named period, found by rule; 2026 starts at the ICE HY OAS low.")

# weekly hedged gap with rolling ex-ante betas, by regime
roll = {}
for hname, (cols, win) in HEDGES.items():
    out = pd.Series(np.nan, index=D.index)
    # re-estimate at each month start, apply through the month (ex ante)
    for m0, idxs in D.groupby(D.index.to_period("M")).groups.items():
        t = idxs[0]
        b, _ = betas_at(t, cols, win)
        if b is None: continue
        seg = D.loc[idxs]
        out.loc[idxs] = seg.LS - seg[cols].fillna(0).values @ b
    wk = (1 + out).groupby(out.index.to_period("W-FRI")).prod(min_count=1) - 1
    wk.index = wk.index.to_timestamp(how="end").normalize()
    roll[hname] = wk.reindex(W.index)
rh = []
for hname, s_ in roll.items():
    for g in ORDER:
        m, l, h, n = ci(s_[W.regime == g])
        rh.append({"hedge": hname, "regime": g, "avg_weekly_pct": m, "ci_low": l, "ci_high": h, "weeks": n})
    a_, b2 = s_[W.regime == "Widening"].dropna(), s_[W.regime == "Tightening"].dropna()
    d_ = a_.mean() - b2.mean(); se_ = np.sqrt(a_.var() / len(a_) + b2.var() / len(b2))
    rh.append({"hedge": hname, "regime": "Widening minus Tightening", "avg_weekly_pct": round(float(d_ * 100), 3), "t": round(float(d_ / se_), 2)})
m, l, h, n = ci(W.LS); rh.append({"hedge": "Unhedged", "regime": "All weeks", "avg_weekly_pct": m, "ci_low": l, "ci_high": h, "weeks": n})
for g in ORDER:
    m, l, h, n = ci(W.LS[W.regime == g]); rh.append({"hedge": "Unhedged", "regime": g, "avg_weekly_pct": m, "ci_low": l, "ci_high": h, "weeks": n})
save("regime_hedged", rh, "Weekly weak-minus-strong return after hedging with betas re-estimated at each month start on the prior 252 or 504 days (ex ante), by Baa-Treasury regime; 95% CI.")
print(pd.DataFrame(eh).to_string()); print(pd.DataFrame(rh).to_string())

# recent overlay with ICE OAS, pilot definitions
S = pd.DataFrame({"hy": wk_level(hy), "ig": wk_level(ig), "ccc": wk_level(ccc)}).diff() * 100
J = W.join(S, how="inner").dropna(subset=["hy", "ig", "ccc"])
def pilot_regime(r):
    if r.hy >= 10 and r.ig >= 3: return "Broad widening"
    if r.ccc >= 20 and r.ig < 3: return "Narrow widening"
    if r.hy <= -10: return "Tightening"
    return "Quiet"
J["pr"] = J.apply(pilot_regime, axis=1)
rec = []
for g in ["Tightening", "Quiet", "Narrow widening", "Broad widening"]:
    x = J[J.pr == g]
    for q in ["Q1", "Q5", "weak"]:
        m, l, h, n = ci(x[q]); rec.append({"regime": g, "series": {"weak": "Weak minus strong, beta and size neutral"}.get(q, LAB.get(q)), "avg_weekly_pct": m, "ci_low": l, "ci_high": h, "weeks": n})
save("recent_overlay", {"rows": rec, "first_week": str(J.index[0].date()), "last_week": str(J.index[-1].date())},
     "Dec 2023 - Dec 2026 weeks with ICE BofA OAS (FRED), pilot regime definitions, long-window universe.")

# robustness: large vs rest
sub = []
for lab, sel in [("Largest 500 by dollar volume", lambda U: U.top500), ("Rest of universe", lambda U: ~U.top500)]:
    parts = []
    for U in members:
        U2 = U[sel(U)].copy()
        if len(U2) < 100: continue
        U2["q2"] = pd.qcut(U2.coverage.rank(method="first"), 5, labels=Q).astype(str)
        r = ret.loc[(ret.index > U2.start.iloc[0]) & (ret.index <= U2.stop.iloc[0])]
        parts.append(pd.DataFrame({q: r[U2.index[U2.q2 == q]].mean(axis=1) for q in ("Q1", "Q5")}))
    bb = pd.concat(parts); ww = (1 + bb).groupby(bb.index.to_period("W-FRI")).prod() - 1
    ww.index = ww.index.to_timestamp(how="end").normalize(); ww = ww.join(W[["regime", "SPY", "dBAA"]], how="inner")
    ls = ww.Q1 - ww.Q5
    b, se = nw_ols(ls * 100, [ww.SPY * 100, ww.dBAA / 10])
    sub.append({"universe": lab, **{f"LS_{g.lower()}_pct": ci(ls[ww.regime == g])[0] for g in ORDER},
                "LS_per_10bp_after_mkt": round(b[2], 3), "t": round(b[2] / se[2], 2)})
save("size_split", sub, "Weakest-minus-strongest fifth re-sorted inside each size group; regime averages and BAA10Y slope after SPY.")
save("universe_summary", {"unique_stocks": int(M.index.nunique()), "unique_delisted_files": int(sum("-" in x for x in M.index.unique())),
                          "stock_years": int(len(M)), "died_in_holding_year_pct": round(float(M.died.mean() * 100), 1),
                          "q1_lossmaking_pct": round(float((M.ebit[M.q == "Q1"] < 0).mean() * 100), 1),
                          "q1_beta_mean": round(float(M.beta[M.q == "Q1"].mean()), 2), "q5_beta_mean": round(float(M.beta[M.q == "Q5"].mean()), 2)},
     "Pooled across all yearly rebalances.")
save("universe_diagnostics", diag, "Per-rebalance universe size and fifth characteristics.")

print(pd.DataFrame(reg_rows).pivot(index="series", columns="regime", values="avg_weekly_pct")[ORDER].to_string())
print(json.dumps(dif)); print(json.dumps(ts, indent=0)); print(pd.DataFrame(ep_rows).to_string()); print(pd.DataFrame(sub).to_string())
print(pd.DataFrame(rec).pivot(index="series", columns="regime", values="avg_weekly_pct").to_string())
print("thresholds", lo, hi, "weeks", len(W))
