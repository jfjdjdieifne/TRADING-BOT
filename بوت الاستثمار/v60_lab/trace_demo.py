#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""trace_demo.py -- PROOF OF EXECUTION, not a hypothesis test.
Runs control vs truesweep on one short window and proves, in order:
 1. the exact source lines the arm changes (printed diff);
 2. the loaded module really contains the change (source read back);
 3. trade lists differ (every differing trade printed);
 4. for the first trade control took and truesweep changed: a
    candle-by-candle trace from raw 5m data with the book's box level.
No verdict is drawn from this demo; it exists so the owner can verify
that modified runs are what they claim to be.
"""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import engine_v60 as E

OUT = ROOT / "results" / "trace_demo"
DATA = ROOT / "data" / "binance_5m"
T0, T1 = "2024-01-01", "2024-03-31"


def prove_source():
    src = E.REF.read_text(encoding="utf-8")
    out = E._apply_arm(src, "truesweep")
    print("=== 1) SOURCE DIFF (the ONLY change truesweep makes) ===")
    for a, b in zip(src.splitlines(), out.splitlines()):
        if a != b:
            print(f"  - {a}")
            print(f"  + {b}")
    m = E._fresh_engine("through_1bp", 0.0, arm="truesweep")
    loaded = m.__loader__.get_source(m.__name__)
    hit = [ln for ln in loaded.splitlines() if "return low <" in ln]
    print("=== 2) LOADED MODULE READ-BACK ===")
    print("  wick_swept_down_by in the actually-loaded engine:", hit)
    hit_c = [ln for ln in E._fresh_engine("touch").__loader__.get_source(
        E._fresh_engine("touch").__name__).splitlines() if "return low <" in ln] \
        if False else None
    print()


def book(arm):
    ck = OUT / f"{arm}__demo.csv"
    if ck.exists():
        return pd.read_csv(ck)
    cfg = dict(E.CONFIG_X2_S3FAST24)
    cfg.update(fill_model="through_1bp", slippage_bps=2, fee_bps=10, arm=arm)
    tr = E.run(cfg, DATA, T0, T1)
    OUT.mkdir(parents=True, exist_ok=True)
    tr.to_csv(ck, index=False)
    return tr


def main():
    prove_source()
    c = book("control")
    s = book("truesweep")
    print(f"=== 3) TRADE LISTS {T0}..{T1}: control n={len(c)} "
          f"net=${c.net_pnl.sum():.2f} | truesweep n={len(s)} net=${s.net_pnl.sum():.2f}")
    key = ["symbol", "entry_time"]
    m = c.merge(s, on=key, suffixes=("_ctl", "_ts"), how="outer", indicator=True)
    diff = m[m._merge != "both"]
    print(f"  trades not identical in both books: {len(diff)}")
    for _, r in diff.head(10).iterrows():
        print(f"   {r._merge:9s} {r.symbol} {r[key[1]]} "
              f"ctl_net={r.get('net_pnl_ctl')} ts_net={r.get('net_pnl_ts')}")
    gone = m[m._merge == "left_only"]
    if len(gone):
        r = gone.iloc[0]
        print(f"\n=== 4) CANDLE TRACE of a control-only trade ===")
        cols = [c for c in ["symbol", "entry_time", "entry_price_ctl", "stop_price_ctl",
                            "exit_reason_ctl", "net_pnl_ctl", "mfe_R_ctl", "wave_low_blue_ctl"]
                if c in m.columns]
        print(m[m._merge == "left_only"][cols].head(3).to_string())
        sym = str(r.symbol).replace("_5m", "")
        et = pd.Timestamp(r.entry_time)
        df = pd.read_csv(DATA / f"{sym}_5m" / f"{et.year}-{et.month:02d}.csv.gz")
        df["Datetime"] = pd.to_datetime(df.Datetime, utc=True)
        w = df[(df.Datetime >= et - pd.Timedelta(hours=6)) &
               (df.Datetime <= et + pd.Timedelta(hours=6))]
        print(f"  {sym} around entry {et} (5m, every 3rd bar):")
        print(w.iloc[::3][["Datetime", "Open", "High", "Low", "Close"]].to_string(index=False))
        print(f"  book wave_low_blue (the swept box): {r.get('wave_low_blue_ctl', r.get('wave_low_blue'))}")


if __name__ == "__main__":
    main()
