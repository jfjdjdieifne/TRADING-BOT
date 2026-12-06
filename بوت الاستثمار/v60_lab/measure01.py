#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""measure01.py -- MEASUREMENT VALIDITY rebuild (owner addendum A-G).
For every trade in the frozen control books, rebuild the full 5m path
from RAW candles and compute, per trade:
  stop distance, stop width %, MFE %, MAE %, final net $, initial R
  (=1 by construction), final R, % at the book's R thresholds, and the
  causal first-touch race (+1R vs -0.5R) with same-bar ambiguity flagged
  (intrabar order unknowable from OHLC -> 'AMBIGUOUS', never guessed).
Long/short formulas both implemented (books are long-only in fact; the
sign is derived per trade from entry vs stop, never assumed globally).
No ratchet is simulated here; no hypothetical replacement trades are
added; seat-release effects are reported as information only (sec. E).
Writes results/measure01/<book>_paths.csv and prints integrity first.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BOOKS = ROOT / "results" / "v60" / "phase24b"
LEGACY = ROOT / "data" / "binance_5m"
PARQUET = ROOT / "data" / "binance_5m_v60"
OUT = ROOT / "results" / "measure01"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]

_cache: dict = {}


def load5(sym: str, book: str) -> pd.DataFrame:
    if (sym, book) in _cache:
        return _cache[(sym, book)]
    if book == "B_open":
        df = pd.read_parquet(PARQUET / f"{sym}_5m.parquet")
        df = df.rename(columns={"open": "Open", "high": "High", "low": "Low",
                                "close": "Close", "volume": "Volume"})
        df["Datetime"] = pd.to_datetime(df.Datetime).dt.tz_localize(None)
    else:
        parts = []
        d = LEGACY / f"{sym}_5m"
        for y in range(2023, 2027):
            for m in range(1, 13):
                f = d / f"{y}-{m:02d}.csv.gz"
                if f.exists():
                    parts.append(pd.read_csv(f))
        df = pd.concat(parts, ignore_index=True)
        df["Datetime"] = pd.to_datetime(df["Datetime"], utc=True).dt.tz_localize(None)
    df = df.sort_values("Datetime").drop_duplicates("Datetime").reset_index(drop=True)
    _cache[(sym, book)] = df
    return df


def rebuild(book: str) -> pd.DataFrame:
    b = pd.read_csv(BOOKS / f"x2__{book}__through_1bp__s2__f10.0.csv")
    b["entry_time"] = pd.to_datetime(b.entry_time, utc=True, format="mixed").dt.tz_localize(None)
    b["exit_time"] = pd.to_datetime(b.exit_time, utc=True, format="mixed").dt.tz_localize(None)
    rows = []
    for _, t in b.iterrows():
        sym = str(t.symbol).replace("_5m", "")
        r = {"symbol": sym, "entry_time": t.entry_time, "exit_time": t.exit_time,
             "entry_price": t.entry_price, "stop_price": t.stop_price,
             "exit_reason_book": t.exit_reason, "net_pnl": t.net_pnl,
             "final_R_book": t.R, "mfe_R_book": t.mfe_R,
             "bars_held_book": t.bars_held, "exec_tf": t.exec_tf}
        long_side = t.entry_price > t.stop_price
        r["side"] = "LONG" if long_side else "SHORT"
        dist = abs(t.entry_price - t.stop_price)
        r["stop_dist"] = dist
        r["stop_width_pct"] = dist / t.entry_price * 100.0
        try:
            df = load5(sym, book)
        except Exception as e:
            r.update(path_status=f"FAIL_LOAD:{type(e).__name__}")
            rows.append(r); continue
        w = df[(df.Datetime > t.entry_time) & (df.Datetime <= t.exit_time)]
        if not len(w):
            r.update(path_status="FAIL_NO_BARS")
            rows.append(r); continue
        gaps = w.Datetime.diff().dt.total_seconds().max()
        r["n_bars"] = len(w)
        r["max_gap_min"] = (gaps / 60.0) if pd.notna(gaps) else 0.0
        r["path_status"] = "OK" if r["max_gap_min"] <= 30 else "GAPPED"
        e, s = t.entry_price, t.stop_price
        if long_side:
            mfe_pct = (w.High.max() - e) / e * 100.0
            mae_pct = (e - w.Low.min()) / e * 100.0
            up_lvl, dn_lvl = e + 1.0 * dist, e - 0.5 * dist
            hit_up = w.High >= up_lvl
            hit_dn = w.Low <= dn_lvl
            both_bar = hit_up & hit_dn
        else:
            mfe_pct = (e - w.Low.min()) / e * 100.0
            mae_pct = (w.High.max() - e) / e * 100.0
            up_lvl, dn_lvl = e - 1.0 * dist, e + 0.5 * dist
            hit_up = w.Low <= up_lvl
            hit_dn = w.High >= dn_lvl
            both_bar = hit_up & hit_dn
        r["mfe_pct"] = mfe_pct
        r["mae_pct"] = mae_pct
        r["mfe_R_rebuilt"] = mfe_pct / r["stop_width_pct"] if r["stop_width_pct"] > 0 else np.nan
        r["mae_R_rebuilt"] = mae_pct / r["stop_width_pct"] if r["stop_width_pct"] > 0 else np.nan
        iu = w.index[hit_up][0] if hit_up.any() else None
        idn = w.index[hit_dn][0] if hit_dn.any() else None
        if iu is not None and idn is not None and w.index.get_loc(iu) == w.index.get_loc(idn):
            r["first_touch"] = "AMBIGUOUS_SAME_BAR"
        elif iu is not None and (idn is None or w.index.get_loc(iu) < w.index.get_loc(idn)):
            r["first_touch"] = "UP_FIRST"
        elif idn is not None:
            r["first_touch"] = "DOWN_FIRST"
        else:
            r["first_touch"] = "NEITHER"
        r["same_bar_both_levels"] = int(both_bar.any())
        rows.append(r)
    return pd.DataFrame(rows)


def report(book: str, r: pd.DataFrame):
    ok = r[r.path_status.isin(["OK", "GAPPED"])]
    print(f"\n######## {book} ########")
    print(f"INTEGRITY: book trades={len(r)} | rebuilt OK={int((r.path_status=='OK').sum())} "
          f"GAPPED={int((r.path_status=='GAPPED').sum())} "
          f"failed={int(r.path_status.str.startswith('FAIL').sum())} "
          f"coverage={len(ok)/len(r)*100:.1f}% | "
          f"fail reasons: {r[r.path_status.str.startswith('FAIL')].path_status.value_counts().to_dict()}")
    if "first_touch" not in r.columns:
        print("NO REBUILT TRADES — see integrity above")
        return
    print(f"AMBIGUOUS first-touch (same 5m bar touched +1R and -0.5R): "
          f"{int((r.first_touch=='AMBIGUOUS_SAME_BAR').sum())}; "
          f"any same-bar-both-levels anywhere in path: {int(ok.same_bar_both_levels.sum())}")
    d = (ok.mfe_R_rebuilt - ok.mfe_R_book).abs()
    print(f"mfe_R rebuilt vs book: median |diff|={d.median():.3f}R, p95={d.quantile(.95):.3f}R, "
          f"max={d.max():.3f}R (book mfe is exec-frame based; rebuilt is raw-5m)")
    print(f"stop width %: min {ok.stop_width_pct.min():.3f} med {ok.stop_width_pct.median():.3f} "
          f"p90 {ok.stop_width_pct.quantile(.9):.3f} max {ok.stop_width_pct.max():.3f}")
    print(f"initial $ risk (stop_dist x qty0 not in this file; see dossier) -- "
          f"final_R: sum {ok.final_R_book.sum():.1f}, mean {ok.final_R_book.mean():.3f}")
    print("\n-- C) MFE vs REALIZED separation (rebuilt MFE_R, book final R) --")
    g1 = ok[ok.mfe_R_rebuilt >= 5]
    g2 = ok[ok.final_R_book > 5]
    g3 = ok[(ok.mfe_R_rebuilt >= 5) & (ok.final_R_book < 1)]
    g4 = ok[(ok.mfe_R_rebuilt >= 5) & (ok.net_pnl < 0)]
    print(f"G1 MFE>=5R: {len(g1)} trades, net ${g1.net_pnl.sum():.2f}")
    print(f"G2 final realized >5R: {len(g2)} trades, net ${g2.net_pnl.sum():.2f}")
    print(f"G3 MFE>=5R but final <1R: {len(g3)} trades, net ${g3.net_pnl.sum():.2f}")
    print(f"G4 MFE>=5R but closed at a LOSS: {len(g4)} trades, net ${g4.net_pnl.sum():.2f}")
    print("\n-- first-touch race (+1R before -0.5R), ambiguity separated --")
    print(ok.groupby("first_touch").agg(n=("net_pnl", "size"), net=("net_pnl", "sum"),
          exp=("net_pnl", "mean"), WR=("net_pnl", lambda s: (s > 0).mean() * 100)).round(3).to_string())
    print("\n-- slices by MFE % (price move, not R) --")
    ok2 = ok.copy()
    ok2["mfe_bucket"] = pd.cut(ok2.mfe_pct, [-0.01, 1, 2, 5, 10, 1000],
                               labels=["<1%", "1-2%", "2-5%", "5-10%", ">10%"])
    print(ok2.groupby("mfe_bucket", observed=True).agg(n=("net_pnl", "size"), net=("net_pnl", "sum"),
          exp=("net_pnl", "mean"), med_stopw=("stop_width_pct", "median")).round(3).to_string())
    print("\n-- slices by stop width % --")
    ok2["sw_bucket"] = pd.cut(ok2.stop_width_pct, [0, 0.25, 0.5, 1, 2, 100],
                              labels=["<0.25%", "0.25-0.5%", "0.5-1%", "1-2%", ">2%"])
    print(ok2.groupby("sw_bucket", observed=True).agg(n=("net_pnl", "size"), net=("net_pnl", "sum"),
          exp=("net_pnl", "mean"), avg_finalR=("final_R_book", "mean"),
          med_mfe_pct=("mfe_pct", "median")).round(3).to_string())
    print("\n-- slices by MAE % (worst adverse excursion reached) --")
    ok2["mae_bucket"] = pd.cut(ok2.mae_pct, [-0.01, 0.5, 1, 2, 5, 1000],
                               labels=["<0.5%", "0.5-1%", "1-2%", "2-5%", ">5%"])
    print(ok2.groupby("mae_bucket", observed=True).agg(n=("net_pnl", "size"), net=("net_pnl", "sum"),
          exp=("net_pnl", "mean")).round(3).to_string())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for book in ["IS", "B_open", "OOS_C"]:
        r = rebuild(book)
        r.to_csv(OUT / f"{book}_paths.csv", index=False)
        report(book, r)


if __name__ == "__main__":
    main()
