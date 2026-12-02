#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 2.4a -- adverse-selection diagnosis from the preserved touch book.

NO engine run. For every one of the 973 preserved x2_s3_fast24 trades:
  depth_bps = (limit - low_of_touch_bar) / limit * 10000
where limit = entry_price and the fill bar is the engine execution bar
(5min/15min/30min/1h, low = min of its 5m lows) ending at entry_time; if
the touch that set the engine's touched flag fell in an earlier execution
bar (30 trades), the most recent prior touching execution bar is used and
flagged. All outputs are checkpoints.
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import lab_spot_mfe_forensics as F

OUT = ROOT / "results" / "v60"
DUR = {"5min": 5, "15min": 15, "30min": 30, "1h": 60}
BINS = [(-1e-12, 0.0, "0"), (0.0, 1.0, "(0,1]"), (1.0, 2.0, "(1,2]"),
        (2.0, 5.0, "(2,5]"), (5.0, 10.0, "(5,10]"), (10.0, 25.0, "(10,25]"),
        (25.0, np.inf, ">25")]


def touch_bar(t):
    ts, o, h, l, c = F.candles(t.symbol)
    end = np.datetime64(t.entry_time.tz_localize(None))
    start = end - np.timedelta64(DUR[t.exec_tf], "m")
    i0 = np.searchsorted(ts, start, side="left")
    i1 = np.searchsorted(ts, end, side="left")
    dur = DUR[t.exec_tf]
    prior = False
    while True:
        seg = l[i0:i1]
        if len(seg) and seg.min() <= t.entry_price:
            low = float(seg.min()); break
        prior = True
        i1 = i0
        start = start - np.timedelta64(dur, "m")
        i0 = np.searchsorted(ts, start, side="left")
    depth = (t.entry_price - low) / t.entry_price * 10000.0
    return float(depth), str(pd.Timestamp(start)), prior


def bin_label(d):
    for lo, hi, lab in BINS:
        if d == 0.0 and lab == "0":
            return lab
        if lo < d <= hi:
            return lab
    return ">25"


def agg(d):
    return pd.Series({
        "n": len(d), "avg_R": d.R.mean(), "sum_R": d.R.sum(),
        "n_Rge5": int((d.R >= 5).sum()), "n_Rge10": int((d.R >= 10).sum()),
        "flat_usd": float((100 / 1.001 * d.unit).sum()) if "unit" in d else np.nan})


def main():
    book = F.load_book("v58_engine", "x2_s3_fast24")
    rows = [touch_bar(t) for t in book.itertuples()]
    book["depth_bps"] = [r[0] for r in rows]
    book["touch_bar_open"] = [r[1] for r in rows]
    book["touch_bar_prior_exec"] = [r[2] for r in rows]
    book["coin"] = book.symbol.str.replace("_5m", "", regex=False)
    book["bin"] = book.depth_bps.map(bin_label)
    book["filled_through_1bp"] = book.depth_bps >= 1.0 - 1e-12
    sw = book.s1_anchor.astype(str).str.extract(r"sweep_low=([0-9.]+)")[0].astype(float)
    book["sweep_low_parsed_2dp"] = sw
    # NOT an engine-defined flag: proxy only (s1_anchor is rounded to 2dp).
    book["limit_at_or_below_swept_low_proxy"] = book.entry_price <= sw * (1 + 1e-12)
    ck = OUT / "phase24a_touch_depth.csv"
    book.to_csv(ck, index=False)

    order = [b[2] for b in BINS]
    hist = (book.groupby("bin").apply(agg, include_groups=False)
            .reindex(order).fillna({"n": 0, "n_Rge5": 0, "n_Rge10": 0}))
    hist.to_csv(OUT / "phase24a_histogram.csv")

    filled = book[book.filled_through_1bp]; missed = book[~book.filled_through_1bp]
    rng = np.random.default_rng(42)
    fr, mr = filled.R.to_numpy(), missed.R.to_numpy()
    diffs = np.empty(10000)
    for i in range(10000):
        diffs[i] = rng.choice(mr, len(mr), replace=True).mean() - rng.choice(fr, len(fr), replace=True).mean()
    ci = [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))]

    by_coin = (book.groupby(["coin", "filled_through_1bp"]).apply(agg, include_groups=False))
    by_coin.to_csv(OUT / "phase24a_by_coin_filled.csv")
    by_coin_bin = (book.groupby(["coin", "bin"]).apply(agg, include_groups=False))
    by_coin_bin.to_csv(OUT / "phase24a_by_coin_bin.csv")
    by_sweep = (book.groupby(["limit_at_or_below_swept_low_proxy", "bin"])
                .apply(agg, include_groups=False))
    by_sweep.to_csv(OUT / "phase24a_by_sweptlow_bin.csv")

    summary = {
        "window": "preserved OLD7+W1+W2+MOD_Y1+MOD_Y2 (973 touch trades)",
        "fill_model": "touch", "slippage_bps": 0, "fee_bps": 10,
        "n": int(len(book)),
        "touch_bar_prior_exec_n": int(book.touch_bar_prior_exec.sum()),
        "filled_n": int(len(filled)), "missed_n": int(len(missed)),
        "filled_avg_R": float(filled.R.mean()), "missed_avg_R": float(missed.R.mean()),
        "diff_missed_minus_filled_R": float(missed.R.mean() - filled.R.mean()),
        "diff_ci95_bootstrap10000": ci,
        "filled_sum_R": float(filled.R.sum()), "missed_sum_R": float(missed.R.sum()),
        "filled_Rge5": int((filled.R >= 5).sum()), "missed_Rge5": int((missed.R >= 5).sum()),
        "filled_Rge10": int((filled.R >= 10).sum()), "missed_Rge10": int((missed.R >= 10).sum()),
    }
    (OUT / "phase24a_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print(hist.to_string())


if __name__ == "__main__":
    main()
