#!/bin/sh
# Downloads the FRED series and the two Massive (Polygon) grouped-daily files snapshot.py reads.
# Run on the day of writing; this note used data downloaded on 16 Dec 2026 (latest observation 15 Dec 2026).
D=${MR_DATA:-$HOME/Desktop/github/light-water-research-data/market-read-2026-12}
mkdir -p "$D/fred"
for id in BAMLH0A3HYC BAMLH0A2HYB BAMLH0A1HYBB BAMLH0A0HYM2 BAMLC0A0CM BAA10Y DGS10; do
  curl -s -o "$D/fred/$id.csv" "https://fred.stlouisfed.org/graph/fredgraph.csv?id=$id"
done
: "${POLYGON_API_KEY:?set POLYGON_API_KEY}"
for d in 2026-12-14 2026-12-15; do
  curl -s -o "$D/grouped_$d.json" "https://api.polygon.io/v2/aggs/grouped/locale/us/market/stocks/$d?adjusted=true&apiKey=$POLYGON_API_KEY"
done
