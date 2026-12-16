"""Step 3. Point-in-time interest coverage from SEC XBRL companyfacts (free, covers dead companies, ~2009 onward).

Reads companyfacts.zip (https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip) for the CIKs that
map_cik.py linked to a Norgate price file, keeps annual 10-K facts with their `filed` date, and writes one row per
(cik, fiscal period end, filed date): EBIT, interest expense and their tags. Output: $WORK/fundamentals.parquet
"""
import json, os, zipfile
import pandas as pd

WORK = os.environ.get("JUNK_WORK", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta"))
ZIP = os.environ.get("COMPANYFACTS_ZIP", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta/sec/companyfacts.zip"))
IE_TAGS = ["InterestExpense", "InterestAndDebtExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"]
OI_TAG = "OperatingIncomeLoss"
PRETAX_TAGS = ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"]

cmap = json.load(open(f"{WORK}/cikmap.json"))
ciks = {int(v["cik"]) for v in cmap.values() if v["cik"] and v["type"] in ("CS", None)}
print("CIKs", len(ciks), flush=True)


def annual(g, tag):
    """{(end, filed): val} for full-year 10-K facts of one tag (duration 330-400 days)."""
    out = {}
    for unit, rows in (g.get(tag, {}).get("units") or {}).items():
        if unit != "USD": continue
        for x in rows:
            if not str(x.get("form", "")).startswith("10-K") or "start" not in x: continue
            days = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
            if 330 <= days <= 400:
                out.setdefault((x["end"], x["filed"]), x["val"])
    return out


rows = []
z = zipfile.ZipFile(ZIP)
for i, name in enumerate(z.namelist()):
    try: cik = int(name[3:13])
    except ValueError: continue
    if cik not in ciks: continue
    g = json.loads(z.read(name)).get("facts", {}).get("us-gaap", {})
    oi = annual(g, OI_TAG)
    pre = {}
    for t in PRETAX_TAGS:
        for k, v in annual(g, t).items(): pre.setdefault(k, v)
    ie, ie_tag = {}, {}
    for t in IE_TAGS:
        for k, v in annual(g, t).items():
            if k not in ie: ie[k] = v; ie_tag[k] = t
    for k in set(oi) | set(pre) | set(ie):
        rows.append({"cik": cik, "end": k[0], "filed": k[1], "oi": oi.get(k), "pretax": pre.get(k),
                     "ie": ie.get(k), "ie_tag": ie_tag.get(k)})
    if i % 2000 == 0: print(i, len(rows), flush=True)
df = pd.DataFrame(rows)
df["end"] = pd.to_datetime(df.end); df["filed"] = pd.to_datetime(df.filed)
df.to_parquet(f"{WORK}/fundamentals.parquet")
print("done", len(df), df.cik.nunique())
