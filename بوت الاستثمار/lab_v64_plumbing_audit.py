#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v64_plumbing_audit.py -- forensic plumbing audit (no strategy
change): (1) documents the actual Step3/Step4 fill code paths, (2)
time_in_book distribution, (3) narrows the [19/110, 85/110] fill bracket
by measuring penetration in the TRUE touch bar (the exec bar ending at
entry_time, length = exec_tf) and in a TTL window t=0..+15m, at
thresholds >0 tick / >=1 / >=2 / >=5 bps, for all 1,623 trades and the
110 tails (R>=5) / 52 mega-tails (R>=10). Writes v64_plumbing.json."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
DATA = HERE / "data" / "binance_5m"
WINS = ("W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2")
TF_MIN = {"5min": 5, "15min": 15, "30min": 30, "1h": 60}
_cache: dict = {}


def tape(sym):
    if sym in _cache:
        return _cache[sym]
    fr = [pd.read_csv(f, usecols=["Datetime", "High", "Low", "Close"])
          for f in sorted((DATA / f"{sym}_5m").glob("*.csv.gz"))]
    t = pd.concat(fr, ignore_index=True)
    t["Datetime"] = pd.to_datetime(t.Datetime, utc=True, format="mixed")
    t = t.drop_duplicates("Datetime").sort_values("Datetime").set_index("Datetime")
    _cache[sym] = t
    return t


def pen_in_window(tr, t0, t1):
    sym = str(tr.symbol).replace("_5m", "")
    t = tape(sym)
    win = t[(t.index > t0) & (t.index <= t1)]
    if not len(win):
        return np.nan
    if tr.side == "LONG":
        e = float(tr.entry_price)
        return (e - float(win.Low.min())) / e * 10000.0
    e = 1.0 / float(tr.entry_price)
    return (float(win.High.max()) - e) / e * 10000.0


def dist(x):
    x = pd.Series(x).dropna()
    return {"n": int(len(x)), "median": round(float(x.median()), 1),
            "p25": round(float(x.quantile(.25)), 1), "p75": round(float(x.quantile(.75)), 1),
            "p90": round(float(x.quantile(.90)), 1), "mean": round(float(x.mean()), 1)}


def main():
    d = pd.concat([pd.read_csv(RES / "v61_engine" / f"k1_bi_anchored_1x__{w}__0.csv")
                   for w in WINS], ignore_index=True)
    d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
    d = d.sort_values("entry_time").reset_index(drop=True)
    d["tf_min"] = d.exec_tf.map(TF_MIN).fillna(5)
    d["time_in_book_bars"] = d.entry_idx - d.setup_completion_idx
    d["time_in_book_min"] = d.time_in_book_bars * d.tf_min
    tails, mega = d[d.R >= 5], d[d.R >= 10]
    out = {"time_in_book_bars_all": dist(d.time_in_book_bars),
           "time_in_book_min_all": dist(d.time_in_book_min),
           "time_in_book_bars_tails": dist(tails.time_in_book_bars),
           "time_in_book_min_tails": dist(tails.time_in_book_min),
           "exec_tf_mix_all": {k: int(v) for k, v in d.exec_tf.value_counts().items()},
           "exec_tf_mix_tails": {k: int(v) for k, v in tails.exec_tf.value_counts().items()}}
    print("computing t=0 penetration (exec-bar window)...", flush=True)
    d["pen_t0_bps"] = [pen_in_window(tr, tr.entry_time - pd.Timedelta(minutes=float(tr.tf_min)),
                                     tr.entry_time) for tr in d.itertuples()]
    print("computing TTL window penetration (t=0..+15m)...", flush=True)
    d["pen_ttl_bps"] = [pen_in_window(tr, tr.entry_time - pd.Timedelta(minutes=float(tr.tf_min)),
                                      tr.entry_time + pd.Timedelta(minutes=15)) for tr in d.itertuples()]
    # previous harsh check reproduction: single 5m bar STARTING at stamp
    d["pen_next5_bps"] = [pen_in_window(tr, tr.entry_time,
                                        tr.entry_time + pd.Timedelta(minutes=5)) for tr in d.itertuples()]
    tabs = {}
    for col, label in (("pen_t0_bps", "t0_exec_bar"), ("pen_ttl_bps", "t0_plus_15m_ttl"),
                       ("pen_next5_bps", "next_5m_bar_HARSH_prev")):
        tab = {}
        for th, tname in ((0.0, "gt0_tick"), (1.0, "ge1bps"), (2.0, "ge2bps"), (5.0, "ge5bps")):
            s = d[d[col] > th] if th == 0.0 else d[d[col] >= th]
            tab[tname] = {"fills": int(len(s)),
                          "tails_R5": int((s.R >= 5).sum()),
                          "mega_R10": int((s.R >= 10).sum()),
                          "net_no_refill": round(float(s.net_pnl.sum()), 2)}
        tabs[label] = tab
    out["penetration_tables"] = tabs
    d.to_csv(RES / "v64_plumbing_trades.csv", index=False)
    (RES / "v64_plumbing.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
