"""Step 3b. Prices as they actually traded, for the yearly eligibility screens.

The Norgate corpus is back-adjusted for later splits and dividends, so a stock that later reverse-split shows a
historical price far above what it traded at (BYND on 30 Jun 2026: $22.50 adjusted, $0.75 actual). The $1 filter and
the dollar-volume ranking must use contemporaneous prices. For every mapped security we fetch Polygon (Massive)
unadjusted daily bars over that security's own trading span, and at each June rebalance R record:
  raw_close  the unadjusted close on R
  raw_dvol   median of unadjusted close x unadjusted volume over the 63 trading days to R
  ratio_cv   coefficient of variation of (Norgate adjusted close / Polygon raw close) over those days, after removing
             split steps; a large value means Polygon's ticker history belongs to a different security (flagged)
Output: $WORK/raw_screens.parquet (one row per symbol x rebalance)
"""
import json, os, time, urllib.request, urllib.error, concurrent.futures as cf
import numpy as np, pandas as pd

WORK = os.environ.get("JUNK_WORK", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta"))
ENV = "/Users/zach/Desktop/github/july-backtester/.env"
KEY = [l.split("=", 1)[1].strip().strip("\"'") for l in open(ENV) if l.startswith("POLYGON_API_KEY=")][0]
close = pd.read_parquet(f"{WORK}/close.parquet").drop(columns="SPY")
days = close.index
REB = [days[days <= f"{y}-06-30"][-1] for y in range(2010, 2027)]
WIN = {R: days[days <= R][-63:] for R in REB}


def get(url):
    for i in range(6):
        try:
            return json.load(urllib.request.urlopen(url + "&apiKey=" + KEY, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2 ** i); continue
            if e.code in (400, 404): return None
            time.sleep(1)
        except Exception:
            time.sleep(1)
    return None


def one(sym):
    c = close[sym]
    need = [R for R in REB if c.loc[WIN[R]].notna().sum() >= 20]
    if not need: return sym, []
    lo, hi = WIN[need[0]][0], need[-1]
    d = get(f"https://api.polygon.io/v2/aggs/ticker/{sym.split('-')[0]}/range/1/day/{lo:%Y-%m-%d}/{hi:%Y-%m-%d}?adjusted=false&sort=asc&limit=50000")
    res = (d or {}).get("results") or []
    if not res: return sym, [{"sym": sym, "R": R, "raw_close": np.nan, "raw_dvol": np.nan, "ratio_cv": np.nan, "n": 0} for R in need]
    px = pd.DataFrame(res)
    px.index = pd.to_datetime(px.t, unit="ms").dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    px = px[~px.index.duplicated(keep="last")]
    out = []
    for R in need:
        w = px.reindex(WIN[R])
        ratio = (c.loc[WIN[R]] / w.c).dropna()
        # remove split steps: compare each ratio with the median of its own segment between large jumps
        seg = (ratio.pct_change().abs() > 0.15).cumsum()
        dev = (ratio / ratio.groupby(seg).transform("median") - 1).abs()
        out.append({"sym": sym, "R": R, "raw_close": float(w.c.get(R, np.nan)) if R in w.index else np.nan,
                    "raw_dvol": float((w.c * w.v).median()) if w.c.notna().sum() >= 20 else np.nan,
                    "ratio_cv": float(dev.median()) if len(dev) else np.nan, "n": int(w.c.notna().sum())})
    return sym, out


rows = []
syms = list(close.columns)
with cf.ThreadPoolExecutor(20) as ex:
    for i, (s, r) in enumerate(ex.map(one, syms)):
        rows += r
        if i % 1000 == 0: print(i, s, len(rows), flush=True)
df = pd.DataFrame(rows)
df.to_parquet(f"{WORK}/raw_screens.parquet")
print("done", len(df), "with raw close", int(df.raw_close.notna().sum()), "flagged", int((df.ratio_cv > 0.02).sum()))


# ---------------------------------------------------------------- pass 2: renamed tickers
# Rows with no valid raw price are mostly ticker renames (META traded as FB, BKNG as PCLN). Polygon's ticker-events
# endpoint lists earlier symbols; we refetch each one over its own period. Rows still missing go to pass 3.
def events(sym):
    d = get(f"https://api.polygon.io/vX/reference/tickers/{sym.split('-')[0]}/events?types=ticker_change")
    ev = ((d or {}).get("results") or {}).get("events") or []
    return sorted([(pd.Timestamp(e["date"]), e["ticker_change"]["ticker"]) for e in ev if e.get("ticker_change")])


def fit_bars(res, c, R):
    px = pd.DataFrame(res)
    px.index = pd.to_datetime(px.t, unit="ms").dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    w = px[~px.index.duplicated(keep="last")].reindex(WIN[R])
    ratio = (c.loc[WIN[R]] / w.c).dropna()
    seg = (ratio.pct_change().abs() > 0.15).cumsum()
    dev = (ratio / ratio.groupby(seg).transform("median") - 1).abs()
    if len(dev) >= 20 and dev.median() <= 0.02 and R in w.index and pd.notna(w.c.get(R)):
        return float(w.c[R]), float((w.c * w.v).median()), float(dev.median()), int(w.c.notna().sum())
    return None


def rename_pass(sym):
    bad = df[(df.sym == sym) & df.source.isna()]
    ev = events(sym); base = sym.split("-")[0]; out = []
    for _, row in bad.iterrows():
        R = row.R
        tk = next((t for d0, t in reversed(ev) if d0 <= R), ev[0][1] if ev else base)
        got = None
        if tk != base:
            d = get(f"https://api.polygon.io/v2/aggs/ticker/{tk}/range/1/day/{WIN[R][0]:%Y-%m-%d}/{R:%Y-%m-%d}?adjusted=false&sort=asc&limit=50000")
            if (d or {}).get("results"): got = fit_bars(d["results"], close[sym], R)
        if got:
            out.append({**row, "raw_close": got[0], "raw_dvol": got[1], "ratio_cv": got[2], "n": got[3], "source": f"polygon:{tk}"})
        else:
            out.append({**row, "raw_close": np.nan, "raw_dvol": np.nan, "ratio_cv": np.nan, "source": "fallback", "tickers": "|".join(sorted({t for _, t in ev} | {base}))})
    return out


# ---------------------------------------------------------------- pass 3: undo later splits and cash dividends
# For rows still without matching unadjusted bars, rebuild the as-traded price from the corpus total-return close by
# walking backwards from the last bar through every later split (price / (split_from/split_to)) and cash dividend
# (raw(e-1) = adjusted(e-1)/F + D, factor 1 - D/raw(e-1)) on any ticker the company used (deduplicated by date).
# Dollar volume: corpus close x volume is already as-traded (price and volume adjustments cancel). Checked against
# rows that do have unadjusted bars (out/raw_fallback_validation.json); rows whose rebuilt history cannot be
# checked stay flagged source="rebuilt".
def corp_actions(tickers):
    sp, dv = {}, {}
    for t in tickers:
        for r in (get(f"https://api.polygon.io/v3/reference/splits?ticker={t}&limit=1000") or {}).get("results") or []:
            sp[pd.Timestamp(r["execution_date"])] = r["split_from"] / r["split_to"]
        for r in (get(f"https://api.polygon.io/v3/reference/dividends?ticker={t}&limit=1000") or {}).get("results") or []:
            if r.get("dividend_type") in ("CD", "SC", None) and r.get("cash_amount"):
                dv[pd.Timestamp(r["ex_dividend_date"])] = float(r["cash_amount"])
    return sp, dv


UNADJ = set()
if os.path.exists(f"{WORK}/unadjusted_splits.parquet"):          # split_check.py: splits the price files never applied
    _u = pd.read_parquet(f"{WORK}/unadjusted_splits.parquet").query("date >= '2026-04-22'")   # same post-seam set analyze.py repairs
    UNADJ = set(zip(_u.sym, _u.split_date))


def rebuild(sym, tickers):
    """Daily factors F (splits and dividends) and Fd (dividends only) such that as-traded = corpus / F."""
    c = close[sym].dropna()
    sp, dv = corp_actions(tickers)
    ev = sorted([(d, "s", k) for d, k in sp.items() if d <= c.index[-1] and (sym, d) not in UNADJ] +
                [(d, "d", a) for d, a in dv.items() if d <= c.index[-1]], reverse=True)
    F = Fd = 1.0; steps = []                                     # (date, F, Fd): factors for dates before `date`
    for d, kind, v in ev:
        if kind == "s": F *= v
        else:
            prev = c.loc[:d - pd.Timedelta(days=1)]
            if not len(prev): continue
            f = 1 - v / (prev.iloc[-1] / F + v)
            if not 0.2 < f < 1: continue
            F *= f; Fd *= f
        steps.append((d, F, Fd))
    fF = pd.Series(1.0, index=c.index); fD = pd.Series(1.0, index=c.index)
    for d, F_, Fd_ in steps:                                     # descending dates: later assignment = earlier dates
        fF[fF.index < d] = F_; fD[fD.index < d] = Fd_
    return fF, fD


def apply_rebuild(item):
    sym, g = item
    tick = g.tickers.dropna().iloc[0].split("|") if g.tickers.notna().any() else [sym.split("-")[0]]
    fF, fD = rebuild(sym, tick)
    # corpus close x volume is already as-traded dollar volume (the adjustment of price and volume cancels);
    # checked against Polygon unadjusted bars in out/raw_fallback_validation.json
    dv_raw = dvol_adj[sym].reindex(fD.index)
    out = []
    for _, row in g.iterrows():
        adj = close[sym].get(row.R, np.nan)
        w = WIN[row.R]
        out.append({**row, "raw_close": float(adj / fF[row.R]) if pd.notna(adj) and row.R in fF.index else np.nan,
                    "raw_dvol": float(dv_raw.reindex(w).median()), "ratio_cv": 0.0,
                    "split_div_factor": float(fF.get(row.R, np.nan)), "div_factor": float(fD.get(row.R, np.nan)), "source": "rebuilt"})
    return out


if "source" not in df:                                    # fresh run: pass 1 output
    df["source"] = np.where(df.raw_close.notna() & (df.ratio_cv <= 0.02), "polygon", None)
    df["tickers"] = None
    fixed = []
    with cf.ThreadPoolExecutor(20) as ex:
        for r in ex.map(rename_pass, df.loc[df.source.isna(), "sym"].unique()): fixed += r
    df = pd.concat([df[df.source.notna()], pd.DataFrame(fixed)], ignore_index=True)
else:                                                     # rerun of pass 3 only
    redo = df.source.isin(["split_only", "fallback", "rebuilt"])
    syms = df.loc[redo, "sym"].unique()
    with cf.ThreadPoolExecutor(20) as ex:
        tk = dict(zip(syms, ex.map(lambda s: "|".join(sorted({t for _, t in events(s)} | {s.split("-")[0]})), syms)))
    df.loc[redo, "source"] = "fallback"; df.loc[redo, "tickers"] = df.loc[redo, "sym"].map(tk)
df = df.drop(columns=[c for c in ("split_factor", "split_div_factor", "div_factor") if c in df])
fb = df[df.source == "fallback"]
dvol_adj = pd.read_parquet(f"{WORK}/dvol.parquet", columns=list(fb.sym.unique()) + ["AAPL"])
rebuilt = []
with cf.ThreadPoolExecutor(20) as ex:
    for r in ex.map(apply_rebuild, fb.groupby("sym")): rebuilt += r
df = pd.concat([df[df.source != "fallback"], pd.DataFrame(rebuilt)], ignore_index=True)

# validation: rebuild rows that do have unadjusted bars and compare
rng = np.random.default_rng(0)
pol = df[df.source == "polygon"]
vs = rng.choice(pol.sym.unique(), 500, replace=False)
val = pol[pol.sym.isin(vs)].copy(); val["tickers"] = val.sym.str.split("-").str[0]
dvol_adj = pd.read_parquet(f"{WORK}/dvol.parquet", columns=list(vs))
chk = []
with cf.ThreadPoolExecutor(20) as ex:
    for r in ex.map(apply_rebuild, val.groupby("sym")): chk += r
chk = pd.DataFrame(chk).set_index(["sym", "R"]).join(val.set_index(["sym", "R"])[["raw_close", "raw_dvol"]], rsuffix="_true")
chk["px_err"] = chk.raw_close / chk.raw_close_true - 1
chk["dv_err"] = chk.raw_dvol / chk.raw_dvol_true - 1
chk["floor_disagree"] = (chk.raw_close >= 1) != (chk.raw_close_true >= 1)
summary = {"rows": int(len(chk)), "symbols": int(len(vs)),
           "price_abs_err_median_pct": round(float(chk.px_err.abs().median() * 100), 2),
           "price_within_5pct": round(float((chk.px_err.abs() <= 0.05).mean() * 100), 1),
           "price_within_20pct": round(float((chk.px_err.abs() <= 0.20).mean() * 100), 1),
           "dvol_abs_err_median_pct": round(float(chk.dv_err.abs().median() * 100), 2),
           "dvol_within_20pct": round(float((chk.dv_err.abs() <= 0.20).mean() * 100), 1),
           "one_dollar_floor_disagreements": int(chk.floor_disagree.sum())}
HERE = os.path.dirname(os.path.abspath(__file__))
json.dump({"rows": summary, "meta": [{"label": "fetch_raw.py", "value": open(os.path.abspath(__file__)).read(), "type": "code", "lang": "python"},
          {"label": "Input", "value": "Rows with matching Polygon unadjusted bars (500 random securities), price rebuilt from the corpus close by undoing later splits and cash dividends, compared with the actual unadjusted close and 63-day median dollar volume."}]},
          open(f"{HERE}/out/raw_fallback_validation.json", "w"), indent=1)
df.to_parquet(f"{WORK}/raw_screens.parquet")
print("sources:", df.source.str.split(":").str[0].value_counts().to_dict()); print(summary)
