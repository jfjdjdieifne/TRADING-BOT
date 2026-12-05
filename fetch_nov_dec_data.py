#!/usr/bin/env python3
"""Fetch Binance 5m klines 2026-11-22..2026-12-01 from the public
data.binance.vision daily archives and extend the repo data files:
append to <SYM>_5m/2026-11.csv.gz, create <SYM>_5m/2026-12.csv.gz.
Run in GitHub Actions (sandbox cannot reach Binance)."""
import io, sys, zipfile
from pathlib import Path
import pandas as pd
import requests

BASE = "https://data.binance.vision/data/spot/daily/klines"
DAYS = [f"2026-11-{d:02d}" for d in range(22, 31)] + ["2026-12-01"]


def day_frame(sym, day):
    url = f"{BASE}/{sym}/5m/{sym}-5m-{day}.zip"
    r = requests.get(url, timeout=60); r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    raw = z.read(z.namelist()[0]).decode()
    lines = [ln for ln in raw.splitlines() if ln and not ln.startswith("open_time")]
    rows = []
    for ln in lines:
        p = ln.split(",")
        ts = pd.to_datetime(int(p[0]), unit="ms", utc=True)
        rows.append({"Datetime": ts.strftime("%Y-%m-%d %H:%M:%S+00:00"),
                     "Open": float(p[1]), "High": float(p[2]), "Low": float(p[3]),
                     "Close": float(p[4]), "Volume": float(p[5])})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    data = Path(sys.argv[1])
    for symdir in sorted(data.glob("*_5m")):
        sym = symdir.name.replace("_5m", "")
        new = pd.concat([day_frame(sym, d) for d in DAYS], ignore_index=True)
        nov_new = new[new.Datetime < "2026-12-01"].copy()
        dec_new = new[new.Datetime >= "2026-12-01"].copy()
        p11 = symdir / "2026-11.csv.gz"
        old = pd.read_csv(p11)
        merged = (pd.concat([old, nov_new], ignore_index=True)
                  .drop_duplicates("Datetime").sort_values("Datetime"))
        merged.to_csv(p11, index=False, compression="gzip")
        dec_new.to_csv(symdir / "2026-12.csv.gz", index=False, compression="gzip")
        print(f"{sym}: Nov rows {len(old)} -> {len(merged)} (last {merged.Datetime.iloc[-1]}), Dec rows {len(dec_new)}", flush=True)
    print("ALL DONE")
