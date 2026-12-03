#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audit_fidelity.py -- Strategy Implementation Fidelity Audit.
INDEPENDENT: imports NOTHING from engine_v60 (no function, no variable).
Everything is recomputed from raw 5m candles (legacy csv.gz or parquet).
The reference engine file is read as TEXT only to quote its literal
conditions. The engine's own aggregator (engine/causal_primitives.py,
NOT engine_v60) is loaded by file path solely as the comparator for 1.x.
Outputs: results/v60/audit/*.csv + prints a JSON summary.
"""
from __future__ import annotations
import ast, importlib.util, json, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RES = ROOT / "results" / "v60"
OUT = RES / "audit"
OUT.mkdir(parents=True, exist_ok=True)
LEGACY = ROOT / "data" / "binance_5m"
PARQUET = ROOT / "data" / "binance_5m_v60"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT"]
TOL = 1e-9

_cache = {}


def raw5(symbol: str, source: str) -> pd.DataFrame:
    key = (symbol, source)
    if key in _cache:
        return _cache[key]
    if source == "legacy":
        df = pd.concat([pd.read_csv(f) for f in sorted((LEGACY / f"{symbol}_5m").glob("*.csv.gz"))],
                       ignore_index=True)
        df["Datetime"] = pd.to_datetime(df.Datetime).dt.tz_localize(None)
    else:
        df = pd.read_parquet(PARQUET / f"{symbol}_5m.parquet")
        df = df.rename(columns={"open": "Open", "high": "High", "low": "Low",
                                "close": "Close", "volume": "Volume"})
        df["Datetime"] = pd.to_datetime(df.Datetime).dt.tz_localize(None)
    df = df.sort_values("Datetime").drop_duplicates("Datetime").reset_index(drop=True)
    _cache[key] = df
    return df


def my_resample(df5: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Independent aggregation: UTC-aligned windows [start, start+rule),
    stamp = window START; open=first, high=max, low=min, close=last,
    volume=sum; only windows with a full bar count are kept."""
    d = df5.set_index("Datetime").sort_index()
    g = d.resample(rule, label="left", closed="left")
    out = pd.DataFrame({"Open": g["Open"].first(), "High": g["High"].max(),
                        "Low": g["Low"].min(), "Close": g["Close"].last(),
                        "Volume": g["Volume"].sum(), "n": g["Close"].count()})
    full = {"15min": 3, "1h": 12, "4h": 48}[rule]
    return out[out.n == full].drop(columns=["n"]).reset_index()


def load_primitives():
    spec = importlib.util.spec_from_file_location(
        "causal_primitives_audit", ROOT / "engine" / "causal_primitives.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- 1.x
def phase1():
    prim = load_primitives()
    rows, mism = [], []
    for sym in BASE8:
        df = raw5(sym, "legacy")
        df = df[(df.Datetime >= "2023-01-01") & (df.Datetime < "2024-01-01")]
        base = df.set_index("Datetime")
        base.index = base.index.tz_localize("UTC")
        for rule, eng_rule in (("15min", "15min"), ("1h", "1h"), ("4h", "4h")):
            mine = my_resample(df, rule).set_index("Datetime")
            eng = prim.resample_causal_tf(base, eng_rule)
            eng2 = pd.DataFrame({"Open": eng.Open.values, "High": eng.High.values,
                                 "Low": eng.Low.values, "Close": eng.Close.values},
                                index=(eng.index - pd.Timedelta(rule)).tz_localize(None))
            common = mine.index.intersection(eng2.index)
            a, b = mine.loc[common], eng2.loc[common]
            bad = 0
            for col in ("Open", "High", "Low", "Close"):
                d = (a[col] - b[col]).abs()
                bad += int((d > TOL).sum())
                for ts in d[d > TOL].index[:3]:
                    mism.append(dict(symbol=sym, tf=rule, bar=str(ts), col=col,
                                     mine=float(a.loc[ts, col]), engine=float(b.loc[ts, col])))
            rows.append(dict(symbol=sym, tf=rule, bars_mine=len(mine), bars_engine=len(eng2),
                             bars_compared=len(common), field_mismatches=bad,
                             volume_in_engine_agg="Volume" in eng.columns))
    pd.DataFrame(rows).to_csv(OUT / "phase1_resample_compare.csv", index=False)
    pd.DataFrame(mism).to_csv(OUT / "phase1_mismatches.csv", index=False)
    return rows


# ------------------------------------------------------------- helpers
def parse_box(s):
    try:
        return ast.literal_eval(s) if isinstance(s, str) and s.startswith("{") else {}
    except Exception:
        return {}


def bars_for(symbol: str, source: str, tf: str):
    df = raw5(symbol, source)
    if tf == "5min":
        out = df.rename(columns={"Datetime": "start"}).copy()
        out["end"] = out.start + pd.Timedelta(minutes=5)
        return out
    out = my_resample(df, {"15min": "15min", "1h": "1h", "4h": "4h"}[tf])
    out = out.rename(columns={"Datetime": "start"})
    out["end"] = out.start + pd.Timedelta({"15min": "15min", "1h": "1h", "4h": "4h"}[tf])
    return out


def audit_book(book_path: Path, source: str, label: str):
    tr = pd.read_csv(book_path)
    tr["entry_time"] = pd.to_datetime(tr.entry_time, utc=True).dt.tz_localize(None)
    tr["exit_time"] = pd.to_datetime(tr.exit_time, utc=True).dt.tz_localize(None)
    viol = {k: [] for k in ("sweep_theory", "seam_formula", "stop_formula", "structure_after_order",
                           "fill_range", "exit_feasible", "mfe_cap", "bos_order")}
    rel_diffs = {"seam": [], "stop": []}
    conc = 0
    ev = []
    for _, r in tr.iterrows():
        ev.append((r.entry_time, 1)); ev.append((r.exit_time, -1))
    cur = mx = 0
    for _t, d in sorted(ev, key=lambda x: (x[0], -x[1])):
        cur += d; mx = max(mx, cur)
    conc = mx
    by_sym = {}
    for _, r in tr.iterrows():
        sym = r.symbol.replace("_5m", "")
        if sym not in by_sym:
            by_sym[sym] = {tf: bars_for(sym, source, tf) for tf in ("5min", "15min", "1h", "4h")}
        B = by_sym[sym]
        ex = B[r.exec_tf] if r.exec_tf in B else B["5min"]
        # --- 2.1 sweep theory: engine accepts low < blue.y_top & close > y_bottom.
        blue = parse_box(r.wave_low_blue)
        m = re.search(r"@(\d+)", str(r.s1_anchor))
        if blue and m:
            ai = int(m.group(1))
            if 0 <= ai < len(ex):
                bar = ex.iloc[ai]
                theory = bar.Low < blue.get("bottom", np.inf)      # break BELOW box bottom
                if not theory:
                    viol["sweep_theory"].append(dict(book=label, symbol=sym, entry_time=str(r.entry_time),
                                                     anchor_idx=ai, bar_low=float(bar.Low),
                                                     blue_bottom=blue.get("bottom"), blue_top=blue.get("top"),
                                                     bar_close=float(bar.Close)))
        # --- 2.4 seam formula: entry_line == min(green.top, yellow.bottom) (pre-premium cap check)
        green, yellow = parse_box(r.green), parse_box(r.yellow)
        if green and yellow and pd.notna(r.entry_line):
            expect = min(green.get("top", np.inf), yellow.get("bottom", np.inf))
            rel_diffs["seam"].append(abs(expect - float(r.entry_line)) / expect)
            if abs(expect - float(r.entry_line)) > max(1e-9, 1e-6 * expect):
                viol["seam_formula"].append(dict(book=label, symbol=sym, entry_time=str(r.entry_time),
                                                 entry_line=float(r.entry_line), formula=float(expect)))
        # --- 2.5 stop formula: stop == min(green.bottom, sweep_low), STOP_CAP: >= entry - green.height
        if green and m:
            sweep_low = float(re.search(r"sweep_low=([\d.]+)", str(r.s1_anchor)).group(1)) \
                if re.search(r"sweep_low=([\d.]+)", str(r.s1_anchor)) else np.nan
            expect = min(green.get("bottom", np.inf), sweep_low)
            h = green.get("top", 0) - green.get("bottom", 0)
            expect = max(expect, float(r.entry_price) - h) if h > 0 else expect
            if pd.notna(r.stop_price):
                rel_diffs["stop"].append(abs(expect - float(r.stop_price)) / max(expect, 1e-12))
            if pd.notna(r.stop_price) and abs(expect - float(r.stop_price)) > max(1e-9, 1e-4 * expect):
                viol["stop_formula"].append(dict(book=label, symbol=sym, entry_time=str(r.entry_time),
                                                 stop_book=float(r.stop_price), formula=float(expect),
                                                 v29_arm=str(r.v29_arm), v29_old_stop_px=r.v29_old_stop_px))
        # --- 3.1 structure completed before order: bos/confirm/setup idx <= entry bar idx
        for f in ("bos_idx", "setup_completion_idx", "confirm_idx"):
            v = r.get(f, -1)
            if pd.notna(v) and int(v) > int(r.entry_idx):
                viol["structure_after_order"].append(dict(book=label, symbol=sym, entry_time=str(r.entry_time),
                                                          field=f, value=int(v), entry_idx=int(r.entry_idx)))
        if pd.notna(r.get("bos_idx", -1)) and int(r.bos_idx) > int(r.entry_idx):
            viol["bos_order"].append(dict(book=label, symbol=sym, entry_time=str(r.entry_time)))
        # --- 3.2 / 3.4 / 3.5 on raw 5m. Engine stamps entry/exit at the
        # CLOSE of the exec bar, so feasibility is checked over the whole
        # exec window ending at the stamp.
        f5 = B["5min"]
        dur = pd.Timedelta({"5min": "5min", "15min": "15min", "30min": "30min",
                            "1h": "1h", "4h": "4h"}.get(r.exec_tf, "5min"))
        win = f5[(f5.start >= r.entry_time - dur) & (f5.start < r.entry_time)]
        i0 = int(np.searchsorted(f5.start.values, np.datetime64(r.entry_time - dur)))
        i1 = int(np.searchsorted(f5.start.values, np.datetime64(r.exit_time)))
        seg = f5.iloc[max(0, i0):max(0, i1) + 1]
        if len(win):
            if not (win.High.max() * (1 + 0.002) >= r.entry_price >= win.Low.min() * (1 - 0.002)):
                viol["fill_range"].append(dict(book=label, symbol=sym, entry_time=str(r.entry_time),
                                                entry_price=float(r.entry_price), win_low=float(win.Low.min()),
                                                win_high=float(win.High.max()), exec_tf=r.exec_tf))
        if len(seg):
            mfe_raw = (seg.High.max() - r.entry_price) / (r.entry_price - r.stop_price) \
                if r.entry_price > r.stop_price else np.nan
            if pd.notna(mfe_raw) and (r.R > mfe_raw + 0.05 or (pd.notna(r.mfe_R) and r.mfe_R > mfe_raw + 0.05)):
                viol["mfe_cap"].append(dict(book=label, symbol=sym, entry_time=str(r.entry_time),
                                             R_book=float(r.R), mfe_book=float(r.mfe_R) if pd.notna(r.mfe_R) else None,
                                             mfe_raw=float(mfe_raw)))
            xwin = f5[(f5.start >= r.exit_time - dur) & (f5.start < r.exit_time)]
            if len(xwin) and not (xwin.Low.min() * (1 - 0.002) <= r.exit_price <= xwin.High.max() * (1 + 0.002)):
                viol["exit_feasible"].append(dict(book=label, symbol=sym, exit_time=str(r.exit_time),
                                                   exit_reason=r.exit_reason, exit_price=float(r.exit_price),
                                                   win_low=float(xwin.Low.min()), win_high=float(xwin.High.max())))
    for k, v in viol.items():
        pd.DataFrame(v).to_csv(OUT / f"{label}_{k}.csv", index=False)
    rd = {k: (dict(n=len(v), frac_gt_0p1pct=float(np.mean(np.array(v) > 0.001)) if v else None,
                   frac_gt_1pct=float(np.mean(np.array(v) > 0.01)) if v else None,
                   median_rel=float(np.median(v)) if v else None) for k, v in rel_diffs.items()}
    return tr, viol, conc, rd


def e1_audit():
    rows = []
    for label, path in (("E1_IS_k030", RES / "cells/E1_IS_k030.csv"),
                        ("E1_Bopen_k030", RES / "cells/E1_Bopen_k030.csv")):
        tr = pd.read_csv(path)
        for _, r in tr.iterrows():
            seam = float(r.v29_seam_px) if pd.notna(r.v29_seam_px) else float(r.entry_line)
            actual = abs(float(r.entry_price) - float(r.stop_price))
            claimed = abs(seam - float(r.stop_price))
            rows.append(dict(book=label, symbol=r.symbol, entry_time=str(r.entry_time),
                             entry_price=float(r.entry_price), seam_px=seam, stop_price=float(r.stop_price),
                             stop_dist_actual=actual, stop_dist_claimed=claimed,
                             ratio_actual_over_claimed=actual / claimed if claimed else np.nan,
                             risk_usd_actual=float(r.qty0) * actual,
                             risk_usd_claimed=float(r.qty0) * claimed,
                             net_pnl=float(r.net_pnl),
                             net_pnl_corrected=float(r.net_pnl) * claimed / actual if actual else np.nan))
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "e1_stop_dist_audit.csv", index=False)
    return df


def main():
    summary = {}
    p1 = phase1()
    summary["phase1"] = dict(rows=p1,
                             total_mismatches=int(sum(r["field_mismatches"] for r in p1)),
                             bars_compared=int(sum(r["bars_compared"] for r in p1)))
    books = {}
    for label, path, source in (
            ("RB_IS", RES / "phase24b/x2__IS__through_1bp__s2__f10.0.csv", "legacy"),
            ("RB_Bopen", RES / "phase24b/x2__B_open__through_1bp__s2__f10.0.csv", "parquet"),
            ("E1_IS_k030", RES / "cells/E1_IS_k030.csv", "legacy"),
            ("E1_Bopen_k030", RES / "cells/E1_Bopen_k030.csv", "parquet")):
        tr, viol, conc, rd = audit_book(path, source, label)
        books[label] = dict(n=len(tr), max_concurrent=conc,
                            sat_entries=int((tr.entry_time.dt.dayofweek == 5).sum()),
                            sat_exits=int((tr.exit_time.dt.dayofweek == 5).sum()),
                            sun_entries=int((tr.entry_time.dt.dayofweek == 6).sum()),
                            violations={k: len(v) for k, v in viol.items()}, formula_rel_diffs=rd)
        print(label, books[label], flush=True)
    summary["books"] = books
    e1 = e1_audit()
    summary["e1"] = {b: dict(n=int(len(g)), ratio_median=float(g.ratio_actual_over_claimed.median()),
                             ratio_p10=float(g.ratio_actual_over_claimed.quantile(.1)),
                             ratio_p90=float(g.ratio_actual_over_claimed.quantile(.9)),
                             final_book=float(100 + g.net_pnl.sum()),
                             final_corrected=float(100 + g.net_pnl_corrected.sum()))
                     for b, g in e1.groupby("book")}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps(summary["e1"], indent=1))
    print("AUDIT DONE")


if __name__ == "__main__":
    main()
