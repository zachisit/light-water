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

WORK = os.environ.get("JUNK_WORK", "/private/tmp/claude-501/s/858678149708/scratchpad/junk")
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


# ---------------------------------------------------------------- pass 2: renamed tickers and split-only fallback
# Rows with no valid raw price are mostly ticker renames (META traded as FB, BKNG as PCLN). Polygon's ticker-events
# endpoint lists earlier symbols; we refetch each one over its own period. Rows still missing fall back to the
# Norgate adjusted close with later splits undone (Polygon splits ledger for every symbol the company used);
# dividend adjustment is left in, so those rows are marked source="split_only" and counted in the diagnostics.
def events(sym):
    d = get(f"https://api.polygon.io/vX/reference/tickers/{sym.split('-')[0]}/events?types=ticker_change")
    ev = ((d or {}).get("results") or {}).get("events") or []
    return sorted([(pd.Timestamp(e["date"]), e["ticker_change"]["ticker"]) for e in ev if e.get("ticker_change")])


def splits(tk):
    d = get(f"https://api.polygon.io/v3/reference/splits?ticker={tk}&limit=1000")
    return [(pd.Timestamp(r["execution_date"]), r["split_from"] / r["split_to"]) for r in (d or {}).get("results") or []]


def fix(sym):
    bad = df[(df.sym == sym) & ~(df.raw_close.notna() & (df.ratio_cv <= 0.02))]
    ev = events(sym)
    tickers = sorted({t for _, t in ev} | {sym.split("-")[0]})
    out = []
    for _, row in bad.iterrows():
        R = row.R; c = close[sym]
        tk = next((t for d0, t in reversed(ev) if d0 <= R), ev[0][1] if ev else sym.split("-")[0])
        res = None
        if tk != sym.split("-")[0]:
            lo = WIN[R][0]
            d = get(f"https://api.polygon.io/v2/aggs/ticker/{tk}/range/1/day/{lo:%Y-%m-%d}/{R:%Y-%m-%d}?adjusted=false&sort=asc&limit=50000")
            res = (d or {}).get("results")
        if res:
            px = pd.DataFrame(res)
            px.index = pd.to_datetime(px.t, unit="ms").dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
            w = px[~px.index.duplicated(keep="last")].reindex(WIN[R])
            ratio = (c.loc[WIN[R]] / w.c).dropna()
            seg = (ratio.pct_change().abs() > 0.15).cumsum()
            dev = (ratio / ratio.groupby(seg).transform("median") - 1).abs()
            if len(dev) >= 20 and dev.median() <= 0.02 and R in w.index and pd.notna(w.c.get(R)):
                out.append({**row, "raw_close": float(w.c[R]), "raw_dvol": float((w.c * w.v).median()), "ratio_cv": float(dev.median()),
                            "n": int(w.c.notna().sum()), "source": f"polygon:{tk}"}); continue
        # split-only fallback from the Norgate adjusted series
        f = 1.0
        for t in tickers:
            for d0, k in splits(t):
                if d0 > R and d0 <= c.last_valid_index(): f *= k
        out.append({**row, "raw_close": float(c.get(R, np.nan) * f) if pd.notna(c.get(R, np.nan)) else np.nan,
                    "raw_dvol": np.nan, "ratio_cv": 0.0, "n": int(c.loc[WIN[R]].notna().sum()), "source": "split_only", "split_factor": f})
    return out


df["source"] = np.where(df.raw_close.notna() & (df.ratio_cv <= 0.02), "polygon", None)
badsyms = df.loc[df.source.isna(), "sym"].unique()
dvol_adj = pd.read_parquet(f"{WORK}/dvol.parquet", columns=list(badsyms))
fixed = []
with cf.ThreadPoolExecutor(20) as ex:
    for r in ex.map(fix, badsyms): fixed += r
fx = pd.DataFrame(fixed)
# split-only rows: dollar volume = adjusted close x adjusted volume is invariant to splits; use the corpus value
for i, r in fx[fx.source == "split_only"].iterrows():
    fx.at[i, "raw_dvol"] = float(dvol_adj[r.sym].loc[:r.R].iloc[-63:].median())
df = pd.concat([df[df.source.notna()], fx], ignore_index=True)
df.to_parquet(f"{WORK}/raw_screens.parquet")
print("pass 2:", df.source.str.split(":").str[0].value_counts().to_dict())
