"""Step 6. The article's three charts and the social preview, drawn only from ./out/*.json."""
import json, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = f"{HERE}/out"; POST = os.path.dirname(HERE)
ORANGE, TEAL, BLUE, GREY, INK, MUTED, GRID = "#D9622B", "#1F9E89", "#2373D0", "#B9B9B2", "#1A1A1A", "#5E5E5B", "#E6E6E3"
SHADE = "#F6E3E0"
plt.rcParams.update({"font.family": ["Helvetica Neue", "Helvetica", "Arial"], "font.size": 8.5, "axes.edgecolor": "#9A9A94",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "y",
                     "grid.color": GRID, "grid.linewidth": 0.8, "xtick.major.size": 0, "ytick.major.size": 0})
J = lambda n: json.load(open(f"{OUT}/{n}.json"))["rows"]


def frame(fig, title, sub, foot):
    fig.text(0.02, 0.965, title, fontsize=13, fontweight="bold", color=INK, va="top")
    fig.text(0.02, 0.895, sub, fontsize=7.8, color=MUTED, va="top", linespacing=1.5)
    fig.text(0.02, 0.025, foot, fontsize=7, color=MUTED, va="bottom")


def stress_spans(weeks):
    w = pd.to_datetime(sorted(weeks))
    if not len(w): return []
    spans, s, p = [], w[0], w[0]
    for d in w[1:]:
        if (d - p).days > 7: spans.append((s - pd.Timedelta(days=7), p)); s = d
        p = d
    spans.append((s - pd.Timedelta(days=7), p))
    return spans


# ---------------------------------------------------------------- chart 1: growth of 100
idx, idxp = J("index"), J("index_profitable")
a = pd.DataFrame(idx["rows"]).assign(date=lambda d: pd.to_datetime(d.date)).set_index("date")
p = pd.DataFrame(idxp["rows"]).assign(date=lambda d: pd.to_datetime(d.date)).set_index("date")


def chart1(path, w, h, dpi, og=False):
    fig = plt.figure(figsize=(w, h), dpi=dpi)
    ax = fig.add_axes([0.065, 0.12, 0.70, 0.62] if not og else [0.06, 0.12, 0.91, 0.56])
    for s0, s1 in stress_spans(idx["stress_weeks"]):
        ax.axvspan(s0, s1, color=SHADE, lw=0, zorder=0)
    series = [(a.strongest, BLUE, "Strongest fifth,\nall firms", idx["cagr"]["Q5"]),
              (p.weakest, TEAL, "Weakest fifth,\nprofitable firms only", idxp["cagr"]["Q1"]),
              (a.weakest, ORANGE, "Weakest fifth,\nall firms", idx["cagr"]["Q1"])]
    for s, c, lab, cg in series:
        ax.plot(s.index, s.values, color=c, lw=2, zorder=3)
    ax.set_yscale("log")
    ticks = [100, 200, 400, 800]
    ax.set_yticks(ticks); ax.set_yticklabels([str(t) for t in ticks]); ax.minorticks_off()
    ax.set_ylim(70, 1300)
    ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("'%y"))
    ends = sorted([(s.iloc[-1], c, lab, cg) for s, c, lab, cg in series], key=lambda x: x[0])
    if og:   # social card: one-line legend above the plot instead of end labels, so nothing collides or runs off
        short = {BLUE: "Strongest, all firms", TEAL: "Weakest, profitable firms", ORANGE: "Weakest, all firms"}
        x0 = 0.06
        for v, c, lab, cg in sorted(ends, key=lambda x: -x[0]):
            fig.add_artist(plt.Line2D([x0, x0 + 0.028], [0.765, 0.765], color=c, lw=3, transform=fig.transFigure))
            t = fig.text(x0 + 0.036, 0.765, f"{short[c]}  {cg:.1f}%/yr", fontsize=9.5, color=INK, va="center")
            x0 = fig.transFigure.inverted().transform(t.get_window_extent(fig.canvas.get_renderer()))[1][0] + 0.035
        ax.set_xlim(a.index[0], a.index[-1] + pd.Timedelta(days=10))
        ends = []
    ypos = [ends[0][0] * 0.80] if ends else []
    for e in ends[1:]: ypos.append(max(e[0], ypos[-1] * 1.55))
    for (v, c, lab, cg), y in zip(ends, ypos):
        ax.text(a.index[-1] + pd.Timedelta(days=60), y, f"{lab}\n{cg:.1f}% a year", fontsize=7.8 if not og else 9, color=INK, va="center")
        ax.plot([a.index[-1] + pd.Timedelta(days=15), a.index[-1] + pd.Timedelta(days=50)], [y, y], color=c, lw=3, solid_capstyle="butt", clip_on=False)
    ax.set_xlim(a.index[0], a.index[-1] + pd.Timedelta(days=10))
    t1 = "The weakest fifth lagged; weak but profitable firms kept up"
    s1 = ("Growth of 100, July 2010 to December 2026, log scale. US stocks ranked each June by interest coverage (EBIT / |interest|)\n"
          "from 10-K data filed before then. Equal-weight, total return, delisted names included. Weekly closes, 2 Jul 2010 to 14 Dec 2026.\nShaded: credit-spread stress (Baa-Treasury spread 0.5 points or more above its 1-year low).")
    if og:
        t1 = "What's Left After Beta? Weak Balance Sheets When Credit Spreads Widen"
        s1 = "Growth of 100, July 2010 to December 2026, log scale: US stocks ranked each June by interest coverage. Shaded: credit-spread stress."
    frame(fig, t1, s1, "Data: Norgate (listed and delisted; Massive after 22 Apr 2026), SEC XBRL filings, FRED. Light Water Capital analysis.")
    fig.savefig(path, facecolor="white"); plt.close(fig)


chart1(f"{POST}/fig-index.png", 6.72, 3.9, 200)
chart1(f"{POST}/og-preview.png", 8.0, 4.2, 150, og=True)

# ---------------------------------------------------------------- chart 2: episodes, before and after hedging
EH, EHP = pd.DataFrame(J("episode_hedges")), pd.DataFrame(J("episode_hedges_profitable"))
SHOW = [("Unhedged", "No hedge", "o", "white"), ("SPY, 1-year beta", "SPY", "s", None), ("IWM, 1-year beta", "IWM", "D", None),
        ("SPY + IWM, 1-year betas", "SPY + IWM", "^", None)]
eps = list(dict.fromkeys(EH.episode))
short = {"2011 debt ceiling, euro crisis": "2011 debt ceiling", "2015-16 energy credit stress": "2015-16 energy",
         "Q4 2018": "Q4 2018", "2020 Covid crash": "2020 Covid", "2022 rate shock": "2022 rates",
         "2026, since the high-yield low": "2026 since 28 Aug"}
fig = plt.figure(figsize=(6.72, 4.3), dpi=200)
axes = [fig.add_axes([0.16, 0.13, 0.38, 0.54]), fig.add_axes([0.60, 0.13, 0.38, 0.54])]
for ax, d, c, ttl in [(axes[0], EH, ORANGE, "All firms"), (axes[1], EHP, TEAL, "Profitable firms only")]:
    for i, e in enumerate(eps):
        for j, (h, lab, mk, fc) in enumerate(SHOW):
            r = d[(d.episode == e) & (d.hedge == h)]
            if r.empty: continue
            r = r.iloc[0]; y = i + (j - 1.5) * 0.18
            col = GREY if h == "Unhedged" else c
            ax.plot([r.ci_low, r.ci_high], [y, y], color=col, lw=1.1, zorder=2)
            ax.plot(r.gap_pts, y, marker=mk, ms=4.5, color=col, mec="white" if h != "Unhedged" else MUTED, mew=0.6, ls="none", zorder=3)
    ax.axvline(0, color="#9A9A94", lw=0.8)
    ax.set_yticks(range(len(eps))); ax.set_yticklabels([short[e] for e in eps] if ax is axes[0] else [])
    ax.invert_yaxis(); ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    ax.set_title(ttl, fontsize=8.5, color=INK, loc="left"); ax.set_xlabel("Weak minus strong, percentage points")
    ax.set_xlim(-55, 50)
from matplotlib.lines import Line2D
fig.legend(handles=[Line2D([], [], marker=m, color=MUTED if h == "Unhedged" else INK, ls="none", ms=5, mfc="white" if h == "Unhedged" else INK, label=("Hedged with " + l) if h != "Unhedged" else l)
                    for h, l, m, _ in SHOW], loc="upper left", bbox_to_anchor=(0.015, 0.79), ncol=4, frameon=False, fontsize=7.8, handletextpad=0.3)
frame(fig, "After hedging, clearly negative gaps appear only in profitable firms",
      "Weakest minus strongest fifth over each episode (sum of daily gaps), before and after hedging the gap's own beta over the\n"
      "prior year. Episodes: S&P 500 peak to trough by rule, picked after seeing the data; 2026 from the high-yield spread low.\nLines: 95% intervals (Newey-West; beta estimation error not included).",
      "2-year betas in the table. Data: Norgate (Massive after 22 Apr 2026), SEC XBRL filings, FRED. Light Water Capital analysis.")
fig.savefig(f"{POST}/fig-episodes.png", facecolor="white"); plt.close(fig)

# ---------------------------------------------------------------- chart 3: hedged gap by regime
RH, RHP = pd.DataFrame(J("regime_hedged")["rows"]), pd.DataFrame(J("regime_hedged_profitable")["rows"])
ORDER = ["Tightening", "Quiet", "Widening"]
HEDGE = "SPY + IWM, 1-year betas"
fig = plt.figure(figsize=(6.72, 3.9), dpi=200)
axes = [fig.add_axes([0.085, 0.15, 0.41, 0.52]), fig.add_axes([0.58, 0.15, 0.41, 0.52])]
for ax, d, c, ttl in [(axes[0], RH, ORANGE, "All firms"), (axes[1], RHP, TEAL, "Profitable firms only")]:
    for j, (h, col) in enumerate([("Unhedged", GREY), (HEDGE, c)]):
        x = d[(d.hedge == h) & d.regime.isin(ORDER)].set_index("regime").loc[ORDER]
        xs = np.arange(3) + (j - 0.5) * 0.34
        ax.bar(xs, x.avg_weekly_pct, 0.30, color=col, zorder=3)
        ax.errorbar(xs, x.avg_weekly_pct, yerr=[x.avg_weekly_pct - x.ci_low, x.ci_high - x.avg_weekly_pct], fmt="none", ecolor=INK, elinewidth=0.8, capsize=2, zorder=4)
    n = d[(d.hedge == HEDGE) & d.regime.isin(ORDER)].set_index("regime").loc[ORDER].weeks.astype(int)
    ax.set_xticks(range(3)); ax.set_xticklabels([f"{g}\n{k} weeks" for g, k in zip(ORDER, n)])
    ax.axhline(0, color="#9A9A94", lw=0.8); ax.set_ylim(-1.25, 0.95)
    ax.set_title(ttl, fontsize=8.5, color=INK, loc="left")
axes[0].set_ylabel("Weak minus strong, % a week")
fig.legend(handles=[Patch(color=GREY, label="Before hedging"), Patch(color=ORANGE, label="After hedging, all firms"), Patch(color=TEAL, label="After hedging, profitable firms")],
           loc="upper left", bbox_to_anchor=(0.015, 0.815), ncol=3, frameon=False, fontsize=7.8, handlelength=1, handleheight=1)
th = J("regime_returns")["thresholds_bp"]
frame(fig, "Hedging cuts the widening-week gap more for all firms",
      f"Weekly weakest-minus-strongest return by the week's Baa-Treasury spread change (Widening: top 10%, +{th['widening_at_or_above']:.1f}bp or more;\n"
      f"Tightening: bottom 10%, {th['tightening_at_or_below']:.1f}bp or less; rule set in advance). Hedge: SPY and IWM betas, re-estimated monthly on the prior year.",
      f"{J('regime_hedged')['first_week'][:4]}-2026, same weeks before and after hedging. Lines: 95% intervals (Newey-West). Data: Norgate/Massive, SEC XBRL, FRED BAA10Y.")
fig.savefig(f"{POST}/fig-regimes.png", facecolor="white"); plt.close(fig)
print("charts written")
