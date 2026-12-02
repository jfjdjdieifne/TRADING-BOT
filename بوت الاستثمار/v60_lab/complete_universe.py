#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""complete_universe.py -- fills universe_v1.json eligibility fields
STRICTLY by the pre-registered criterion (spec 0.6, no discretion):
  * avg daily QUOTE volume over 2023-01 (USDT) > 20,000,000
  * listing age at 2023-01-01 > 12 months (first candle <= 2021-12-31)
Both at the fixed reference date 2023-01-01. A coin failing either is
EXCLUDED; no coin may be admitted later even if it qualifies later.
Computes NO returns and NO performance of any candidate. If candidate
parquet data is absent it prints NO_DATA and changes nothing."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
PQ = HERE.parent / "data" / "binance_5m_v60"
UNI = HERE / "universe_v1.json"
REF = pd.Timestamp("2023-01-01", tz="UTC")


def main():
    u = json.loads(UNI.read_text(encoding="utf-8"))
    missing = []
    for c in u["candidates"]:
        p = PQ / f"{c['symbol']}_5m.parquet"
        if not p.exists():
            missing.append(c["symbol"]); continue
        d = pd.read_parquet(p, columns=["Datetime", "QuoteVolume"])
        d["Datetime"] = pd.to_datetime(d.Datetime, utc=True)
        first = d.Datetime.iloc[0]
        jan = d[(d.Datetime >= REF) & (d.Datetime < REF + pd.Timedelta(days=31))]
        daily = jan.set_index("Datetime").QuoteVolume.resample("1D").sum()
        avg_daily = float(daily.mean()) if len(daily) else 0.0
        age_months = (REF - first).days / 30.4375
        c["avg_daily_quote_volume_2023_01"] = round(avg_daily, 2)
        c["listing_first_month"] = str(first)[:7]
        c["listing_age_months_at_2023_01_01"] = round(age_months, 2)
        c["volume_ok"] = bool(avg_daily > 20_000_000)
        c["listing_age_ok"] = bool(age_months > 12)
        c["eligible"] = bool(c["volume_ok"] and c["listing_age_ok"])
    if missing:
        print("NO_DATA for:", missing, "-- universe_v1.json NOT modified")
        return
    UNI.write_text(json.dumps(u, indent=1, ensure_ascii=False), encoding="utf-8")
    print("universe_v1.json completed -- COMMIT IT BEFORE ANY run()")


if __name__ == "__main__":
    main()
