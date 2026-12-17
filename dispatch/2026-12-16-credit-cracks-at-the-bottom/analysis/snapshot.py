"""Every number in the market read, written to out/snapshot.json.

Inputs
- FRED CSVs (ICE BofA option-adjusted spreads, Moody's Baa minus 10-year Treasury, 10-year Treasury) in $MR_DATA/fred/,
  downloaded with fetch.sh on 16 Dec 2026 (latest observation 15 Dec 2026).
- research_inputs/: outputs of the archived study "What's Left After Beta?" (branch archive/whats-left-after-beta,
  commit 331bfca), copied unchanged. members_2026.csv is the June 2026 interest-coverage fifth membership produced by
  that study's analyze.py (membership step only, same code).
- Daily total-return closes from the study's price panel ($JUNK_WORK/close.parquet, through 14 Dec 2026), with the
  study's repair for splits the price files missed after 22 Apr 2026.
- Polygon/Massive grouped daily bars (adjusted) for 14 and 15 Dec 2026 in $MR_DATA/, to extend the baskets by one day.
"""
import json, os
import numpy as np, pandas as pd, pyarrow.parquet as pq

HERE = os.path.dirname(os.path.abspath(__file__))
RI = f"{HERE}/research_inputs"
MR = os.environ.get("MR_DATA", os.path.expanduser("~/Desktop/github/light-water-research-data/market-read-2026-12"))
JW = os.environ.get("JUNK_WORK", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta"))
OUT = f"{HERE}/out"; os.makedirs(OUT, exist_ok=True)
YE, LOW = "2025-12-31", "2026-08-28"
END, PANEL_END = pd.Timestamp("2026-12-15"), pd.Timestamp("2026-12-14")   # pinned: this note is dated to these closes


def fred(i):
    d = pd.read_csv(f"{MR}/fred/{i}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    return pd.to_numeric(d, errors="coerce").dropna()


S0 = {k: fred(i) for k, i in [("CCC", "BAMLH0A3HYC"), ("B", "BAMLH0A2HYB"), ("BB", "BAMLH0A1HYBB"), ("HY", "BAMLH0A0HYM2"),
                              ("IG", "BAMLC0A0CM"), ("BAA10Y", "BAA10Y"), ("T10", "DGS10")]}
assert all(s.index[-1] >= END for s in S0.values()), "FRED data ends before the pinned date"
S = {k: s.loc[:END] for k, s in S0.items()}
last = END


def weekly_last(s):
    """Friday weeks, each labelled by its last actual observation (so an unfinished week is not dated in the future)."""
    g = s.groupby(s.index.to_period("W-FRI"))
    out = g.last(); out.index = pd.DatetimeIndex(g.apply(lambda x: x.index[-1]).values); return out
spreads = {}
for k, s in S.items():
    s = s.loc[:last]; y26 = s.loc["2026"]; win = s.loc["2023-12-18":]
    at = lambda d: float(s.loc[:d].iloc[-1])
    spreads[k] = {"last_date": str(s.index[-1].date()), "level": round(float(s.iloc[-1]), 2),
                  "year_end_2025": round(at(YE), 2), "change_ytd_bp": round((s.iloc[-1] - at(YE)) * 100),
                  "aug28": round(at(LOW), 2), "change_since_aug28_bp": round((s.iloc[-1] - at(LOW)) * 100),
                  "low_2026": round(float(y26.min()), 2), "low_2026_date": str(y26.idxmin().date()),
                  "high_2026": round(float(y26.max()), 2), "high_2026_date": str(y26.idxmax().date()),
                  "high_since_dec2023": round(float(win.max()), 2), "high_since_dec2023_date": str(win.idxmax().date())}
ccc_low = spreads["CCC"]["low_2026_date"]
for k in ("HY", "BB", "IG"):   # what the rest of the market did while CCC rose from its January low to 28 Aug
    spreads[k]["change_ccc_low_to_aug28_bp"] = round((S[k].loc[:LOW].iloc[-1] - S[k].loc[:ccc_low].iloc[-1]) * 100)
b = S["BAA10Y"].loc["2010":last]
spreads["BAA10Y"]["pct_of_days_since_2010_at_or_below"] = round(float((b <= b.iloc[-1]).mean() * 100), 1)
spreads["BAA10Y"]["episode_peaks"] = {k: {"peak": round(float(b.loc[a:z].max()), 2), "date": str(b.loc[a:z].idxmax().date())}
                                      for k, (a, z) in {"2015-16": ("2015-01-01", "2016-12-31"), "2018-19": ("2018-09-01", "2019-03-31"),
                                                        "2020": ("2020-01-01", "2020-12-31"), "2022": ("2022-01-01", "2022-12-31")}.items()}
ccc = S["CCC"].loc[LOW:last]
spreads["CCC"]["weekly_since_aug28"] = {str(d.date()): round(float(v), 2) for d, v in weekly_last(ccc).items()}

# ---------------------------------------------------------------- stocks: June 2026 fifths since 28 Aug
m = pd.read_csv(f"{RI}/members_2026.csv", index_col=0)
close = pd.read_parquet(f"{JW}/close.parquet", columns=list(m.index) + ["SPY"]).astype(float).loc[:PANEL_END]
assert close.index[-1] == PANEL_END, "price panel does not end on the pinned date"
r = close.pct_change(fill_method=None)
for _, u in pd.read_parquet(f"{JW}/unadjusted_splits.parquet").query("date >= '2026-04-22'").iterrows():
    if u.sym in r.columns and u.date in r.index and pd.notna(r.loc[u.date, u.sym]):
        r.loc[u.date, u.sym] = (1 + r.loc[u.date, u.sym]) / u.ratio - 1
r = r.loc["2026-08-29":]
g = {d: {x["T"]: x["c"] for x in json.load(open(f"{MR}/grouped_{d}.json"))["results"]} for d in ("2026-12-14", "2026-12-15")}
alive = close.iloc[-1].notna()
d15 = pd.Series({s: g["2026-12-15"][s] / g["2026-12-14"][s] - 1 for s in m.index[alive.reindex(m.index).values]
                 if s in g["2026-12-14"] and s in g["2026-12-15"]})
assert len(d15) == int(alive.reindex(m.index).sum()), "a held stock is missing from the 15 Dec bars"
daily = pd.DataFrame({q: r[m.index[m.q == q]].mean(axis=1) for q in ("Q1", "Q5")})
daily.loc[pd.Timestamp("2026-12-15")] = [d15.reindex(m.index[m.q == q]).mean() for q in ("Q1", "Q5")]
etf = {}
for e in ("SPY", "IWM"):
    tb = pq.read_table(os.path.expanduser(f"~/Desktop/github/july-backtester/parquet_data/data/{e}.parquet"), columns=["Datetime", "Close"])
    c = pd.Series(tb.column("Close").to_numpy(), index=pd.DatetimeIndex(tb.column("Datetime").to_pandas()).tz_convert(None).normalize())
    c = c[~c.index.duplicated(keep="last")].sort_index()
    er = c.loc[:PANEL_END].pct_change().loc["2026-08-29":]
    er.loc[pd.Timestamp("2026-12-15")] = g["2026-12-15"][e] / g["2026-12-14"][e] - 1
    daily[e] = er
path = (1 + daily.fillna(0)).cumprod() * 100
stocks = {"from": LOW, "to": str(path.index[-1].date()),
          "total_pct": {k: round(float(path[k].iloc[-1] - 100), 1) for k in path.columns},
          "total_pct_to_dec14": {k: round(float(path[k].loc[:"2026-12-14"].iloc[-1] - 100), 1) for k in path.columns},
          "names": {q: int(((m.q == q) & alive.reindex(m.index).values).sum()) for q in ("Q1", "Q5")},
          "path": [{"date": str(d.date()), **{k: round(float(v), 2) for k, v in row.items()}} for d, row in path.iterrows()]}
diag = json.load(open(f"{RI}/universe_diagnostics.json"))["rows"][-1]
stocks["june2026"] = {k: diag[k] for k in ("names", "Q1_beta", "Q5_beta", "Q1_lossmaking_pct", "Q5_lossmaking_pct",
                                           "Q1_median_coverage", "Q5_median_coverage", "ebit_from_pretax_pct")}
eh = pd.DataFrame(json.load(open(f"{RI}/episode_hedges.json"))["rows"])
h26 = eh[eh.episode.str.startswith("2026")]
stocks["hedged_2026_to_dec14"] = h26[["hedge", "gap_pts", "ci_low", "ci_high", "betas"]].to_dict("records")
un = eh[(eh.episode.str.startswith("2026")) & (eh.hedge == "Unhedged")].iloc[0]
stocks["unhedged_daily_sum_2026_to_dec14_pts"] = float(un.gap_pts)
stocks["hedge_windows"] = h26[["hedge", "beta_days"]].to_dict("records")

# ---------------------------------------------------------------- history: the study's episodes
ep = pd.DataFrame(json.load(open(f"{RI}/episodes.json"))["rows"])
ehp = pd.DataFrame(json.load(open(f"{RI}/episode_hedges_profitable.json"))["rows"])
hist = []
for _, e in ep.iterrows():
    a = eh[(eh.episode == e.episode) & (eh.hedge != "Unhedged")]; p = ehp[(ehp.episode == e.episode) & (ehp.hedge != "Unhedged")]
    hist.append({"episode": e.episode, "start": e.start, "end": e.end, "weakest_pct": e.weakest_pct, "strongest_pct": e.strongest_pct,
                 "spy_pct": e.spy_pct, "baa10y_change_bp": int(e.baa10y_change_bp),
                 "hedged_gap_range_pts": [float(a.gap_pts.min()), float(a.gap_pts.max())],
                 "hedged_clearly_negative": int((a.ci_high < 0).sum()), "hedged_clearly_positive": int((a.ci_low > 0).sum()), "hedges": int(len(a)),
                 "profitable_hedged_gap_range_pts": [float(p.gap_pts.min()), float(p.gap_pts.max())],
                 "profitable_hedged_clearly_negative": int((p.ci_high < 0).sum())})
full = {}
for tag, fn in (("all", "regime_hedged"), ("profitable", "regime_hedged_profitable")):
    rh = json.load(open(f"{RI}/{fn}.json"))["rows"]
    w = [r for r in rh["rows"] if r["regime"] == "Widening"]
    full[tag] = {"weeks": rh["weeks"], "first_week": rh["first_week"], "unhedged": next(r for r in w if r["hedge"] == "Unhedged"),
                 "spy_iwm_1y": next(r for r in w if r["hedge"] == "SPY + IWM, 1-year betas"),
                 "hedged_range": [min(r["avg_weekly_pct"] for r in w if r["hedge"] != "Unhedged"), max(r["avg_weekly_pct"] for r in w if r["hedge"] != "Unhedged")]}
full["widening_threshold_bp"] = json.load(open(f"{RI}/regime_returns.json"))["rows"]["thresholds_bp"]["widening_at_or_above"]
baa_m = weekly_last(S["BAA10Y"].loc["2010-07-01":last])
json.dump({"spreads": spreads, "stocks": stocks, "history": hist, "full_period_widening_weeks": full,
           "baa10y_weekly": [{"date": str(d.date()), "v": round(float(v), 2)} for d, v in baa_m.items()],
           "spread_changes_daily": [{"date": str(d.date()), **{k: round(float((S[k].loc[:d].iloc[-1] - S[k].loc[:YE].iloc[-1]) * 100), 1) for k in ("CCC", "HY", "IG")}}
                                    for d in S["HY"].loc["2026-01-01":last].index]},
          open(f"{OUT}/snapshot.json", "w"), indent=1)
print(json.dumps({"spreads": {k: {kk: v[kk] for kk in ("level", "change_ytd_bp", "change_since_aug28_bp", "high_2026", "high_2026_date", "high_since_dec2023", "high_since_dec2023_date")} for k, v in spreads.items()},
                  "stocks": {k: stocks[k] for k in ("total_pct", "total_pct_to_dec14", "names", "june2026")}, "history": hist}, indent=1))
