"""Step 4. Daily total-return closes and dollar volume for every mapped stock, 2009-06 to the last bar, plus SPY.

Norgate files are total-return, back-adjusted (splits and distributions), listed and delisted.
Output: $WORK/close.parquet, $WORK/dvol.parquet (wide: date x symbol)
"""
import json, os, concurrent.futures as cf
import pandas as pd, pyarrow.parquet as pq

WORK = os.environ.get("JUNK_WORK", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta"))
PQ = "/Users/zach/Desktop/github/july-backtester/parquet_data/data"
START = "2009-01-01"
cmap = json.load(open(f"{WORK}/cikmap.json"))
syms = sorted(k for k, v in cmap.items() if v["cik"] and v["type"] in ("CS", None)) + ["SPY"]


def load(sym):
    tb = pq.read_table(f"{PQ}/{sym}.parquet", columns=["Datetime", "Close", "Volume"])
    t = pd.DataFrame({"Close": tb.column("Close").to_numpy(), "Volume": tb.column("Volume").to_numpy()},
                     index=pd.DatetimeIndex(tb.column("Datetime").to_pandas()).tz_convert(None).normalize())
    t = t.sort_index()
    t = t[~t.index.duplicated(keep="last")].loc[START:]
    return sym, t.Close, t.Close * t.Volume


C, V = {}, {}
with cf.ThreadPoolExecutor(16) as ex:
    for sym, c, v in ex.map(load, syms):
        if len(c): C[sym], V[sym] = c, v
close = pd.DataFrame(C).sort_index().astype("float32")
dvol = pd.DataFrame(V).sort_index().astype("float32")
close.to_parquet(f"{WORK}/close.parquet"); dvol.to_parquet(f"{WORK}/dvol.parquet")
print(close.shape, close.index.min(), close.index.max())
