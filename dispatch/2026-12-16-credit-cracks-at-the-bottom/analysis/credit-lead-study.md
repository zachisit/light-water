# Does the Baa spread warn ahead of stocks? — study note

The section "Does the Spread Warn Ahead of Stocks?", the last two sentences of "What to Watch" and the FAQ entry "Do credit spreads warn of a stock market sell-off?" all come from a Light Water research study. The study is an internal record and its code is not published. This note gives the inputs, definitions, settings and results needed to reproduce the figures independently.

**What was fixed in advance, and what wasn't unseen.** The samples, thresholds, timing and pass/fail tests were written down before any results were computed, and nothing was tuned afterwards. The 2015–2026 sample is not entirely unseen, though. The Baa moves in the 2015–22 sell-offs were already known from the history table in this article when the design was written. Treat 2015–2026 as an out-of-sample check, not a blind one.

## Inputs

| Input | Source | Coverage |
|---|---|---|
| Baa spread | FRED `BAA10Y` (Moody's seasoned Baa corporate bond yield minus the 10-year Treasury yield), daily, pulled 16 Dec 2026 | to 15 Dec 2026 |
| Stocks | SPY daily open and close, dividend-adjusted (total return), from Norgate Data | 29 Jan 1993 to 14 Dec 2026 |
| Cash | FRED `DTB3`, the 3-month Treasury bill rate | — |

FRED values are aligned to SPY trading days by date and carried forward over FRED holidays. The first SPY day, 29 Jan 1993, is used only to set the starting position. The samples begin on 1 Feb 1993.

## Definitions and settings

- **Samples:** 1 Feb 1993 to 31 Dec 2014, and 1 Jan 2015 to 14 Dec 2026, the last SPY day.
- **Timing:** a signal dated day *t* is acted on at the open of trading day *t*+2. That allows one day for the spread to be published and fills at the next open.
- **Weekly data:** the last trading day of each week.
- **Four-week rise:** the change in `BAA10Y` over four weeks, in basis points.
- **Sharpest rises:** the top tenth of weeks by four-week rise. The cut-off, 18bp, is set on 1993–2014 data only and then applied to both samples.
- **Following month:** SPY return from the open two trading days after the week's last trading day, to the close four weeks later.
- **Lead-lag:** the correlation of each week's one-week spread change with SPY's weekly return *k* weeks earlier or later.
- **Predictive regression:** OLS of the next-4-week SPY return on the four-week spread change, controlling for SPY's own past four-week return. Newey-West standard errors with lags equal to the horizon (4).
- **Confidence range for the "sharpest rises" gap:** moving-block bootstrap, 13-week blocks, 2,000 resamples, random seed 288.
- **Timing rule:**
  - Hold SPY.
  - Sell when the change in `BAA10Y` over the last 20 trading days is +25bp or more.
  - Buy back when that change is back to 0bp or less.
  - Out of the market, cash earns T-bills.
  - Costs: 5bp per side on each switch.
- **Sharpe ratio:** daily return over T-bills, annualised by √252.
- **Random-timing check:** the rule's own in-and-out schedule, shifted by a random number of days within each sample, wrapping around at the end. That keeps the share of time out and the length of each spell the same. 1,000 draws, seed 288.

## Results

**Lead-lag correlation** of the weekly spread change with SPY's weekly return *k* weeks later (negative *k* = SPY's return before the spread change):

| k (weeks) | −2 | −1 | 0 | +1 | +2 | +3 | +4 |
|---|---|---|---|---|---|---|---|
| 1993–2014 | −0.16 | −0.20 | −0.28 | −0.02 | +0.04 | +0.03 | +0.06 |
| 2015–2026 | −0.17 | −0.21 | −0.50 | +0.01 | +0.01 | +0.05 | +0.13 |

**Predictive regression,** coefficient per +10bp of four-week widening:
- 1993–2014: −0.03% (t = −0.17)
- 2015–2026: +0.32% (t = +1.48)

**After the sharpest rises:**

| Sample | Weeks | SPY next 4 weeks after a sharp rise | All weeks | Difference, 95% range |
|---|---|---|---|---|
| 1993–2014 | 115 | +1.5% | +0.7% | +0.8% (−1.0% to +2.6%) |
| 2015–2026 | 48 | +2.0% | +0.9% | +1.1% (−0.7% to +2.6%) |

**Timing rule vs buy-and-hold:**

| | CAGR 1993–2014 | Sharpe | Max drawdown | CAGR 2015–2026 | Sharpe | Max drawdown |
|---|---|---|---|---|---|---|
| SPY buy-and-hold | 9.3% | 0.42 | −55.2% (2007–09) | 12.6% | 0.64 | −33.7% (2020) |
| Timing rule | 7.9% | 0.41 | −54.8% (2000–03) | 10.3% | 0.62 | −29.9% (2022) |

**Loss over each crash,** measured from SPY's peak to its trough:

| Crash | Buy-and-hold | Timing rule |
|---|---|---|
| 2000–02 bear (24 Mar 2000 → 9 Oct 2002) | −47.5% | −44.3% |
| 2007–09 (9 Oct 2007 → 9 Mar 2009) | −55.2% | −34.3% |
| 2020 Covid (19 Feb → 23 Mar 2020) | −33.7% | −8.5% |
| 2022 (3 Jan → 12 Oct 2022) | −24.5% | −29.9% |

**Random-timing check:** shifted schedules produced a higher Sharpe than the real rule in 32% of draws in 1993–2014 and 38% in 2015–2026.

**2026 (data to 14 Dec):** the largest 20-trading-day rise in `BAA10Y` was +20bp, on 25 Nov 2026. The rule was invested on all 239 trading days.

## Limits

- **Index level only.** It doesn't test whether a single company's bonds or credit default swaps lead its own stock, which is where academic studies find a lead (Acharya & Johnson, 2007).
- **CCC and high-yield spreads aren't tested as a signal.** FRED keeps only about three years of the ICE rating-tier series.
- **One rule.** Results for the timing rule apply to that rule. Two other thresholds, 15bp and 35bp, were checked as sensitivity and gave the same conclusion.
