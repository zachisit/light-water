"""The market read's three charts and its social card, drawn only from out/snapshot.json."""
import json, os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

HERE = os.path.dirname(os.path.abspath(__file__)); POST = os.path.dirname(HERE)
ORANGE, TEAL, BLUE, GREY, INK, MUTED, GRID = "#D9622B", "#1F9E89", "#2373D0", "#8C8C86", "#1A1A1A", "#5E5E5B", "#E6E6E3"
SHADE = "#F6E3E0"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Helvetica", "Arial"], "font.size": 8.5, "axes.edgecolor": "#9A9A94",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "y",
                     "grid.color": GRID, "grid.linewidth": 0.8, "xtick.major.size": 0, "ytick.major.size": 0})
J = json.load(open(f"{HERE}/out/snapshot.json"))
SP, ST = J["spreads"], J["stocks"]
AUG = pd.Timestamp("2026-08-28")


def frame(fig, title, sub, foot, big=False):
    fig.text(0.02, 0.965, title, fontsize=15 if big else 13, fontweight="bold", color=INK, va="top")
    fig.text(0.02, 0.885 if big else 0.895, sub, fontsize=9 if big else 7.8, color=MUTED, va="top", linespacing=1.5)
    fig.text(0.02, 0.025, foot, fontsize=7.5 if big else 7, color=MUTED, va="bottom", linespacing=1.4)


def end_labels(ax, items, x, gap):
    """items: (y, color, text). Spread labels vertically so they never overlap."""
    items = sorted(items, key=lambda t: t[0]); ys = []
    for y, c, t in items:
        ys.append(max(y, ys[-1] + gap) if ys else y)
    for (y, c, t), yy in zip(items, ys):
        ax.text(x, yy, t, color=INK, fontsize=8, va="center", fontweight="bold")
        ax.plot([x - pd.Timedelta(days=9), x - pd.Timedelta(days=2)], [yy, yy], color=c, lw=3, clip_on=False, solid_capstyle="butt")


# ---------------------------------------------------------------- (a) spreads since 31 Dec 2025
d = pd.DataFrame(J["spread_changes_daily"]).assign(date=lambda x: pd.to_datetime(x.date)).set_index("date")


def chart_a(path, w, h, dpi, og=False):
    fig = plt.figure(figsize=(w, h), dpi=dpi)
    ax = fig.add_axes([0.07, 0.15, 0.68, 0.58] if not og else [0.06, 0.13, 0.70, 0.60])
    ax.axvspan(AUG, d.index[-1], color=SHADE, lw=0, zorder=0)
    ax.text(AUG + pd.Timedelta(days=4), 560, "Since the high-yield\nlow on 28 Aug", fontsize=7.5 if not og else 9, color=MUTED, va="top")
    cols = {"CCC": ORANGE, "HY": BLUE, "IG": GREY}
    lab = {"CCC": "CCC & lower", "HY": "All high yield", "IG": "Investment grade"}
    for k in ("IG", "HY", "CCC"):
        ax.plot(d.index, d[k], color=cols[k], lw=2, zorder=3)
    ax.axhline(0, color="#9A9A94", lw=0.8)
    ax.set_ylim(-80, 580); ax.set_xlim(d.index[0], d.index[-1])
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 3, 5, 7, 9, 11])); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_ylabel("Change since 31 Dec 2025, basis points")
    end_labels(ax, [(d[k].iloc[-1], cols[k], f"{lab[k]}  {d[k].iloc[-1]:+.0f}bp\nnow {SP[k]['level']:.2f}%") for k in cols],
               d.index[-1] + pd.Timedelta(days=14), 62)
    t = "The weakest borrowers' spreads blew out; investment grade barely moved"
    s = ("Option-adjusted spread over Treasuries, change since 31 Dec 2025, basis points. ICE BofA US indices, daily, "
         f"2 Jan to {pd.Timestamp(SP['HY']['last_date']):%-d %b} 2026.\nShaded: since 28 Aug, the 2026 low for the high-yield spread.")
    if og:
        t = "Credit Is Cracking at the Bottom"
        s = "Change in US corporate bond spreads since 31 Dec 2025, basis points. Shaded: since the 28 Aug high-yield low."
    frame(fig, t, s, "Data: ICE BofA US Corporate, High Yield and CCC & Lower option-adjusted spreads via FRED. Light Water Capital analysis.", big=og)
    fig.savefig(path, facecolor="white"); plt.close(fig)


chart_a(f"{POST}/fig-spreads.png", 6.72, 3.9, 200)
chart_a(f"{POST}/og-preview.png", 8.0, 4.2, 150, og=True)

# ---------------------------------------------------------------- (b) stocks since 28 Aug
p = pd.DataFrame(ST["path"]).assign(date=lambda x: pd.to_datetime(x.date)).set_index("date")
p.loc[AUG] = 100.0; p = p.sort_index() - 100
fig = plt.figure(figsize=(6.72, 3.9), dpi=200)
ax = fig.add_axes([0.07, 0.15, 0.66, 0.58])
cols = {"Q1": ORANGE, "IWM": GREY, "SPY": INK, "Q5": BLUE}
lab = {"Q1": "Weakest fifth", "Q5": "Strongest fifth", "SPY": "S&P 500 (SPY)", "IWM": "Russell 2000 (IWM)"}
for k in ("IWM", "SPY", "Q5", "Q1"):
    ax.plot(p.index, p[k], color=cols[k], lw=2 if k in ("Q1", "Q5") else 1.4, ls="-" if k in ("Q1", "Q5") else (0, (4, 2)), zorder=3)
ax.axhline(0, color="#9A9A94", lw=0.8)
ax.set_xlim(AUG, p.index[-1]); ax.set_ylim(-32, 6)
ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.set_ylabel("Total return since 28 Aug, %")
end_labels(ax, [(p[k].iloc[-1], cols[k], f"{lab[k]}  {p[k].iloc[-1]:+.1f}%") for k in cols], p.index[-1] + pd.Timedelta(days=6), 2.6)
frame(fig, "The weakest balance sheets fell more than twice as far as the market",
      f"Total return since 28 Aug 2026, daily, to {pd.Timestamp(ST['to']):%-d %b}. US stocks ranked in June 2026 by interest coverage (EBIT / interest);\n"
      f"weakest and strongest fifths, equal-weight ({ST['names']['Q1']} and {ST['names']['Q5']} names still trading). The weakest fifth is all loss-making, "
      f"average beta {ST['june2026']['Q1_beta']:.2f}.",
      "Data: Norgate and Massive daily prices, SEC XBRL filings. Light Water Capital analysis.")
fig.savefig(f"{POST}/fig-stocks.png", facecolor="white"); plt.close(fig)

# ---------------------------------------------------------------- (c) Baa-10y history
b = pd.DataFrame(J["baa10y_weekly"]).assign(date=lambda x: pd.to_datetime(x.date)).set_index("date").v
fig = plt.figure(figsize=(6.72, 3.9), dpi=200)
ax = fig.add_axes([0.07, 0.15, 0.80, 0.58])
for e in J["history"]:
    ax.axvspan(pd.Timestamp(e["start"]), pd.Timestamp(e["end"]), color=SHADE, lw=0, zorder=0)
ax.plot(b.index, b.values, color=BLUE, lw=1.6, zorder=3)
short = {"2011 debt ceiling, euro crisis": "2011", "2015-16 energy credit stress": "2015-16\nenergy", "Q4 2018": "Q4\n2018",
         "2020 Covid crash": "2020\nCovid", "2022 rate shock": "2022\nrates", "2026, since the high-yield low": "2026"}
for e in J["history"]:
    a_, z = pd.Timestamp(e["start"]), pd.Timestamp(e["end"])
    seg = b.loc[a_:z]; y = seg.max() if len(seg) else b.loc[:z].iloc[-1]
    ax.text(a_ + (z - a_) / 2, min(y + 0.18, 4.55), short[e["episode"]], ha="center", va="bottom", fontsize=7, color=MUTED, linespacing=1.1)
now = SP["BAA10Y"]
ax.scatter([b.index[-1]], [now["level"]], color=ORANGE, s=18, zorder=4)
ax.annotate(f"Now {now['level']:.2f}%", (b.index[-1], now["level"]), xytext=(-6, -16), textcoords="offset points", ha="right", fontsize=8, color=INK, fontweight="bold")
ax.set_ylim(0.8, 5.0); ax.set_xlim(b.index[0], b.index[-1] + pd.Timedelta(days=30))
ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_ylabel("Percentage points")
frame(fig, "The broad corporate spread is near the low end of its 16-year range",
      "Moody's Baa corporate yield minus the 10-year Treasury yield, weekly, July 2010 to December 2026. Shaded: the six\n"
      "stock-market sell-offs in our study (S&P 500 peak to trough; 2026 from 28 Aug). ICE spreads on FRED start only in Dec 2023.",
      "Data: Moody's via FRED (BAA10Y). Light Water Capital analysis.")
fig.savefig(f"{POST}/fig-history.png", facecolor="white"); plt.close(fig)
print("charts written")
