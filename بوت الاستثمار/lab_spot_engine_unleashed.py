#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_spot_engine_unleashed.py -- IN-ENGINE generation tests (no book
repricing, no old file touched; engine globals set lab-side only).
Windows: W1, MOD_Y2, NOV26. Arms:
  SPOT stack = V50 p1_knife(-0.25) + V52 m5_kz + V57 u1_stop_streak
               + V58 x2_s3_fast24   (strategy_v36_ict_champion)
    +GATE     : V54_MODE=b2_min035, V54_BAND=0.0035 (engine's own
                pre-seat min-risk gate: risk_pct<0.35% never books)
    +GATE+1H  : STRUCT_TF="1h" (dual-structure drought cure attempt)
    +GATE+UNF : PER_COIN_COOLDOWN=0 (quarantine off = upper bound of
                the 'scratches must not ban' request)
  V59 LONG-ONLY (strategy_v59_futures_engine, kA_L config, NO short
  pass generated at all), accounted as halal spot 1.0x cash:
  unit = exit/entry-1 - 0.2% spot round-trip fee.
    base from results/v71_candle43 fresh files; +GATE via b2_min035.
  HYBRID: causal single-seat queue over (spot+GATE) and (v59L+GATE)
  trade streams, wide longs only (risk_pct>=0.40%), spot accounting.
Checkpoints: results/spot_unleashed/<arm>__<win>.csv (resumable)."""
from __future__ import annotations
import sys, time
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE / "results" / "spot_unleashed"; OUT.mkdir(parents=True, exist_ok=True)
DATA = HERE / "data" / "binance_5m"
WINS = {"W1": ("2023-10-01", "2024-03-31"), "MOD_Y2": ("2025-11-01", "2026-10-31"),
        "NOV26": ("2026-11-01", "2026-11-21")}
FEE_RT = 0.002


def win_hours(w):
    a, b = WINS[w]
    return (pd.Timestamp(b) - pd.Timestamp(a)).total_seconds() / 3600


def metr(d, w):
    if len(d) == 0: return {"n": 0, "seat": 0.0, "wr": 0.0, "net": 0.0, "dd": 0.0}
    d = d.sort_values("exit_time")
    eq = 100 + d.net_pnl.cumsum(); peak = eq.cummax()
    seat = ((d.exit_time - d.entry_time).dt.total_seconds() / 3600).sum() / win_hours(w) * 100
    return {"n": len(d), "seat": round(seat, 1), "wr": round((d.net_pnl > 0).mean() * 100, 1),
            "net": round(d.net_pnl.sum(), 2), "dd": round(((peak - eq) / peak).max() * 100, 1)}


def spot_run(arm, win, **over):
    p = OUT / f"{arm}__{win}.csv"
    if p.exists(): return pd.read_csv(p, parse_dates=["entry_time", "exit_time"])
    import strategy_v36_ict_champion as S
    S.CAPITAL = 100.0
    S.V50_MODE = "p1_knife"; S.V50_X = -0.25
    S.V52_MODE = "m5_kz"; S.V52_DEPTH = 0.35
    S.V53_MODE = "off"; S.V54_MODE = "off"; S.V55_MODE = "off"; S.V56_MODE = "off"
    S.V57_MODE = "u1_stop_streak"; S.V58_MODE = "x2_s3_fast24"
    S.STRUCT_TF = "4h"; S.PER_COIN_COOLDOWN = 2; S.COOLDOWN_DAYS = 14.0
    S.EXIT_SLIPPAGE_BPS = 0.0; S.SLIPPAGE_BPS = 0.0
    for k, v in over.items(): setattr(S, k, v)
    S.V32_DATA_DIR = str(DATA)
    a, b = WINS[win]
    if win == "NOV26": b = "2026-11-22"
    run = S.run_backtest(S.v34_data_dir(), a, b, warmup_days=60, tag=f"{arm}__{win}")
    d = pd.DataFrame(run["trades"]); d.to_csv(p, index=False)
    print(f"[spot {arm} {win}] n={len(d)}", flush=True)
    for c in ("entry_time", "exit_time"): d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    return d


def v59l_run(arm, win, gate=False):
    p = OUT / f"{arm}__{win}.csv"
    if p.exists(): return pd.read_csv(p, parse_dates=["entry_time", "exit_time"])
    import strategy_v59_futures_engine as SF
    import lab_v50_tournament as T
    import lab_v61_futures as L61
    T.S = SF
    L61._CFG.update(anchor=True, patience=False)
    L61.apply_fut("kA_L", 0)
    SF.FUT_PEN_POLICY = ""; SF.FUT_PEN_MIN_BPS = 0.0; SF.FUT_LIVE_START_TS = None
    SF.V65_MODE = "off"
    if gate: SF.V54_MODE = "b2_min035"; SF.V54_BAND = 0.0035
    SF.V32_DATA_DIR = str(DATA)
    a, b = WINS[win]
    run = SF.run_backtest(SF.v34_data_dir(), a, b, warmup_days=60, tag=f"{arm}__{win}")
    d = pd.DataFrame(run["trades"]); d.to_csv(p, index=False)
    print(f"[v59L {arm} {win}] n={len(d)} minRisk={d.risk_pct.min() if len(d) else '-'}", flush=True)
    for c in ("entry_time", "exit_time"): d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    return d


def spot_account(d):
    """v59 trades -> halal spot $ at compounding $100 (price move-fee)."""
    d = d.sort_values("entry_time").copy(); cash = 100.0; pnl = []
    for t in d.itertuples():
        unit = float(t.exit_price) / float(t.entry_price) - 1 - FEE_RT
        notional = cash / 1.001; pnl.append(notional * unit); cash += pnl[-1]
    d["net_pnl"] = pnl; d["notional"] = cash
    return d


def book(arm_dir, arm, win):
    p = HERE / "results" / arm_dir / f"{arm}__{win}__0.csv"
    d = pd.read_csv(p, parse_dates=["entry_time", "exit_time"]); return d


if __name__ == "__main__":
    t0 = time.time(); R = {}
    def put(name, win, d): R[(name, win)] = metr(d, win); return d
    for win in WINS:
        put("A_m5kz_book", win, book("v52_engine", "m5_kz", win) if win != "NOV26" else spot_run("spot_base", win))
        put("B_stack_book", win, book("v58_engine", "x2_s3_fast24", win) if win != "NOV26" else R and spot_run("spot_base", win))
        g = put("C_spot_gate", win, spot_run("spot_gate", win, V54_MODE="b2_min035", V54_BAND=0.0035))
        if win != "NOV26":
            put("D_spot_gate_1h", win, spot_run("spot_gate1h", win, V54_MODE="b2_min035", V54_BAND=0.0035, STRUCT_TF="1h"))
            put("E_spot_gate_unf", win, spot_run("spot_gateunf", win, V54_MODE="b2_min035", V54_BAND=0.0035, PER_COIN_COOLDOWN=0))
        import lab_v71_candle43 as C43
        base = pd.read_csv(C43.OUT / f"fresh__kA_L__{win}.csv", parse_dates=["entry_time", "exit_time"])
        put("F_v59l_base", win, spot_account(base))
        gg = put("G_v59l_gate", win, spot_account(v59l_run("v59l_gate", win, gate=True)))
        # HYBRID: wide>=0.40 from C and G streams, causal seat
        s = g[["entry_time", "exit_time", "symbol", "net_pnl", "notional", "risk_pct"]].copy()
        s["unit"] = s.net_pnl / s.notional
        v = gg[["entry_time", "exit_time", "symbol", "net_pnl", "notional", "risk_pct"]].copy()
        v["unit"] = v.net_pnl / v.notional
        cand = pd.concat([s, v]).sort_values("entry_time")
        cand = cand[cand.risk_pct >= 0.40]
        cash = 100.0; last = None; acc = []
        for t in cand.itertuples():
            if last is not None and t.entry_time < last: continue
            last = t.exit_time; p_ = cash / 1.001 * t.unit; cash += p_
            acc.append({"entry_time": t.entry_time, "exit_time": t.exit_time, "net_pnl": p_})
        put("H_hybrid", win, pd.DataFrame(acc))
        print(f"[{win}] done {time.time()-t0:.0f}s", flush=True)
    # new-wide analysis for Test 1
    for eng, bname, gname in (("spot", "B_stack_book", "C_spot_gate"), ("v59L", "F_v59l_base", "G_v59l_gate")):
        pass
    print("\n" + "=" * 118)
    hdr = f"{'arm':16} {'win':7} {'n':>5} {'seat%':>6} {'WR%':>6} {'net$':>10} {'DD%':>6}"
    print(hdr)
    for (name, win), m in sorted(R.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        print(f"{name:16} {win:7} {m['n']:5} {m['seat']:6} {m['wr']:6} {m['net']:10} {m['dd']:6}")
    print(f"total {time.time()-t0:.0f}s")
