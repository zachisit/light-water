"""Step 2. Link each Norgate price file (listed and delisted, survivorship-free) to an SEC filer (CIK) and SIC code.

Norgate keeps a delisted stock's history as TICKER-YYYYMM.parquet. For each file that traded at any point since
2009-06-01 we ask Polygon (Massive) who held that ticker shortly before its last bar:
/v3/reference/tickers/{TICKER}?date=... returns the company, CIK, SIC and security type as of that date, which works
for dead companies too (e.g. EK on 2011-06-30 -> Eastman Kodak). Only common stocks (type CS) are kept.
Output: $WORK/cikmap.json
"""
import json, os, re, time, urllib.request, urllib.error, concurrent.futures as cf
import pandas as pd, pyarrow.parquet as pq

WORK = os.environ.get("JUNK_WORK", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta"))
PQ = "/Users/zach/Desktop/github/july-backtester/parquet_data/data"
ENV = "/Users/zach/Desktop/github/july-backtester/.env"
KEY = [l.split("=", 1)[1].strip().strip("\"'") for l in open(ENV) if l.startswith("POLYGON_API_KEY=")][0]
START = pd.Timestamp("2009-06-01", tz="UTC")


def get(url):
    for i in range(6):
        try:
            return json.load(urllib.request.urlopen(url + "&apiKey=" + KEY, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(2 ** i); continue
            if e.code == 404: return None
            time.sleep(1)
        except Exception:
            time.sleep(1)
    return None


def span(f):
    idx = pd.DatetimeIndex(pq.read_table(f"{PQ}/{f}", columns=["Datetime"]).column("Datetime").to_pandas())
    return (idx.min(), idx.max(), len(idx)) if len(idx) else (None, None, 0)


files = [f for f in os.listdir(PQ) if f.endswith(".parquet") and re.match(r"^[A-Z][A-Z0-9.]*(-\d{6})?\.parquet$", f)]
print("candidate files", len(files), flush=True)
cache_f = f"{WORK}/spans.json"
spans = json.load(open(cache_f)) if os.path.exists(cache_f) else {}
todo = [f for f in files if f not in spans]
with cf.ThreadPoolExecutor(16) as ex:
    for f, s in zip(todo, ex.map(span, todo)):
        spans[f] = [str(s[0].date()) if s[0] is not None else None, str(s[1].date()) if s[1] is not None else None, s[2]]
json.dump(spans, open(cache_f, "w"))
live = [f for f in files if spans[f][1] and pd.Timestamp(spans[f][1], tz="UTC") >= START and spans[f][2] >= 60]
print("traded since 2009-06", len(live), flush=True)


def one(f):
    sym = f[:-8]
    tick = sym.split("-")[0]
    last = pd.Timestamp(spans[f][1]) - pd.Timedelta(days=3)
    first = pd.Timestamp(spans[f][0])
    when = max(last, first).strftime("%Y-%m-%d")
    d = get(f"https://api.polygon.io/v3/reference/tickers/{tick}?date={when}")
    r = (d or {}).get("results") or {}
    return sym, {"ticker": tick, "asof": when, "cik": r.get("cik"), "sic": r.get("sic_code"), "type": r.get("type"),
                 "name": r.get("name"), "first": spans[f][0], "last": spans[f][1]}


out_f = f"{WORK}/cikmap.json"
res = json.load(open(out_f)) if os.path.exists(out_f) else {}
todo = [f for f in live if f[:-8] not in res]
with cf.ThreadPoolExecutor(20) as ex:
    for i, (sym, r) in enumerate(ex.map(one, todo)):
        res[sym] = r
        if i % 1000 == 0:
            print(i, sym, r["type"], r["cik"], flush=True)
            json.dump(res, open(out_f, "w"))
json.dump(res, open(out_f, "w"))
cs = {k: v for k, v in res.items() if v["type"] == "CS" and v["cik"]}
print("done", len(res), "common stocks with CIK", len(cs), "delisted", sum(1 for k in cs if "-" in k))
