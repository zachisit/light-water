"""Step 3c. Find splits the price corpus did not adjust for.

The corpus is back-adjusted by Norgate to 22 Apr 2026 and updated from Polygon afterwards; a few later reverse splits
appear as one-day jumps (VWAV: $0.0085 to $1.63 on 7 Dec 2026). For every security in the screens we fetch the Polygon
splits ledger (all tickers the company used) and flag a split as unadjusted when the close-to-close move over the
split date (allowing two bars either side) is within 25% of the split ratio. analyze.py divides that day's return by
the ratio. Output: $WORK/unadjusted_splits.parquet and out/unadjusted_splits.json (the list, for audit).
"""
import json, os, time, urllib.request, urllib.error, concurrent.futures as cf
import numpy as np, pandas as pd

WORK = os.environ.get("JUNK_WORK", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta"))
HERE = os.path.dirname(os.path.abspath(__file__))
KEY = [l.split("=", 1)[1].strip().strip("\"'") for l in open("/Users/zach/Desktop/github/july-backtester/.env") if l.startswith("POLYGON_API_KEY=")][0]
close = pd.read_parquet(f"{WORK}/close.parquet")
scr = pd.read_parquet(f"{WORK}/raw_screens.parquet")
tick = {k: v for k, v in scr.groupby("sym").tickers.first().items() if isinstance(v, str)}


def get(url):
    for i in range(6):
        try: return json.load(urllib.request.urlopen(url + "&apiKey=" + KEY, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2 ** i); continue
            if e.code in (400, 404): return None
            time.sleep(1)
        except Exception: time.sleep(1)
    return None


def one(sym):
    ts = set((tick.get(sym) or "").split("|")) - {""} | {sym.split("-")[0]}
    c = close[sym].dropna(); out = []
    if c.empty: return out
    seen = set()
    for t in ts:
        for r in (get(f"https://api.polygon.io/v3/reference/splits?ticker={t}&limit=1000") or {}).get("results") or []:
            d = pd.Timestamp(r["execution_date"]); k = r["split_from"] / r["split_to"]
            if d in seen or not (c.index[0] < d <= c.index[-1]) or abs(np.log(k)) < np.log(1.5): continue
            seen.add(d)
            i = c.index.searchsorted(d)
            for j in range(max(1, i - 2), min(len(c), i + 3)):      # the one-bar move closest to the ratio
                m = c.iloc[j] / c.iloc[j - 1]
                if abs(np.log(m / k)) < np.log(1.25):
                    out.append({"sym": sym, "date": c.index[j], "split_date": d, "ratio": k, "move": float(m)}); break
    return out


rows = []
with cf.ThreadPoolExecutor(20) as ex:
    for r in ex.map(one, [s for s in scr.sym.unique() if s in close.columns]): rows += r
df = pd.DataFrame(rows)
df.to_parquet(f"{WORK}/unadjusted_splits.parquet")
json.dump({"rows": [{**r, "date": str(r["date"].date()), "split_date": str(r["split_date"].date())} for r in rows],
           "meta": [{"label": "split_check.py", "value": open(os.path.abspath(__file__)).read(), "type": "code", "lang": "python"},
                    {"label": "Input", "value": "Polygon splits ledger vs corpus close; a split is unadjusted when the one-day move is within 25% of the ratio."}]},
          open(f"{HERE}/out/unadjusted_splits.json", "w"), indent=1)
print(len(df), "unadjusted splits;", df.date.dt.year.value_counts().sort_index().to_dict() if len(df) else {})
