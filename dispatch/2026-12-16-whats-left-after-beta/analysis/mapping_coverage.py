"""How many Norgate delistings since mid-2009 could be linked to an SEC filer (CIK)? Output: out/mapping_coverage.json"""
import json, os, collections
WORK = os.environ.get("JUNK_WORK", os.path.expanduser("~/Desktop/github/light-water-research-data/whats-left-after-beta"))
HERE = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(f"{WORK}/cikmap.json"))
tot, hit, cs = collections.Counter(), collections.Counter(), collections.Counter()
for k, v in r.items():
    if "-" not in k: continue
    y = k.split("-")[1][:4]; tot[y] += 1
    if v["cik"] and v["type"] in ("CS", None): hit[y] += 1
    if v["type"] == "CS": cs[y] += 1
rows = [{"delisting_year": y, "norgate_delisted_files": tot[y], "linked_to_cik": hit[y], "polygon_type_common": cs[y]} for y in sorted(tot)]
listed = [k for k in r if "-" not in k]
summary = {"listed_files": len(listed), "listed_linked": sum(1 for k in listed if r[k]["cik"] and r[k]["type"] in ("CS", None)),
           "delisted_files": sum(tot.values()), "delisted_linked": sum(hit.values())}
json.dump({"rows": rows, "summary": summary, "meta": [{"label": "Input", "value": "Norgate files that traded at least 60 days since 2009-06-01 (all security types: stocks, ETFs, units, warrants, OTC), and Polygon's ticker-as-of-date lookup."}]},
          open(f"{HERE}/out/mapping_coverage.json", "w"), indent=1)
print(summary); print(rows)
