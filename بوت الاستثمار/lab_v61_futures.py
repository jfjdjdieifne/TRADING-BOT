#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v61_futures.py -- Universal Cognitive ICT futures lab (1x).
k1: long+short free, STRUCT_COST=0.0010 anchored physics, 0.04% fee.
k2: hybrid physics -- long anchored (0.0010), short fast (0.0004).
k3: anchored + cognitive patience (counter-HTF narrow/medium boxes
    require d=0.35 depth; aligned trades enter at surface d=0.0).
All rules universal: no coin names, no dates. x4_p1_shield management.
Cells cached in results/v61_cells/. Single process.
USAGE: gate1 | gate2 <arms csv>
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import strategy_v59_futures_engine as SF
import lab_v50_tournament as T

ENG = T.RES / "v61_engine"; ENG.mkdir(parents=True, exist_ok=True)
RAW = T.RES / "v61_engine_raw"; RAW.mkdir(parents=True, exist_ok=True)
CELLS = T.RES / "v61_cells"; CELLS.mkdir(parents=True, exist_ok=True)
T.REP.render = lambda: None
DATA = HERE / "data" / "binance_5m"
INV = HERE / "data" / "binance_5m_inv"
WINS61 = dict(T.WINDOWS); WINS61["NOV26"] = ("2026-11-01", "2026-11-21")
GATE1_WINS = ("W1", "MOD_Y2", "OLD7")
GATE2_WINS = ("W2", "MOD_Y1")
FCOST = 0.0004
for n in ["kA_L", "kA_S", "kB_S", "kC_L", "kC_S"]:
    T.V50_SPEC[n] = ("p1_knife", -0.25)
_orig_apply = T.apply
_CFG = {"anchor": False, "patience": False}


def apply_fut(mode, bps):
    _orig_apply(mode, bps)
    SF.V52_MODE = "m5_kz"; SF.V52_DEPTH = 0.35
    SF.V53_MODE = "off"; SF.V54_MODE = "off"; SF.V55_MODE = "off"; SF.V56_MODE = "off"
    SF.V57_MODE = "u1_stop_streak"; SF.V58_MODE = "x4_p1_shield"
    SF.FUT_LEVERAGE = 1.0
    SF.FUT_STRUCT_ANCHOR = _CFG["anchor"]
    SF.STRUCT_COST = 0.0010
    SF.FUT_COGNITIVE_PATIENCE = _CFG["patience"]


def run_pass(mode, wins, data_dir, anchor, patience):
    _CFG.update(anchor=anchor, patience=patience)
    T.S = SF; T.ENG = RAW
    T.apply = lambda m, bps: apply_fut(m, bps)
    for win in wins:
        a, b = WINS61[win]
        T.run_cell(mode, win, 0, data_dir, a, b)
        src = RAW / f"{mode}__{win}__0.json"
        cell = CELLS / f"{mode}__{win}__0.json"
        if src.exists() and not cell.exists():
            cell.write_text(src.read_text())
    T.apply = _orig_apply


def ensure_inv():
    if INV.exists() and len(list(INV.glob("*/*.csv.gz"))) > 300:
        return
    INV.mkdir(parents=True, exist_ok=True)
    for symdir in sorted(DATA.glob("*_5m")):
        out = INV / symdir.name; out.mkdir(exist_ok=True)
        for f in sorted(symdir.glob("*.csv.gz")):
            p = out / f.name
            if p.exists():
                continue
            d = pd.read_csv(f)
            pd.DataFrame({"Datetime": d["Datetime"], "Open": 1.0 / d["Open"],
                          "High": 1.0 / d["Low"], "Low": 1.0 / d["High"],
                          "Close": 1.0 / d["Close"], "Volume": d["Volume"]}
                         ).to_csv(p, index=False, compression="gzip")
    print("inverted tape ready:", len(list(INV.glob('*/*.csv.gz'))), flush=True)


def _load_raw(mode, win):
    p = RAW / f"{mode}__{win}__0.csv"
    if not p.exists():
        return None
    d = pd.read_csv(p)
    d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
    d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
    return d


ARM_PASSES = {"k1_bi_anchored_1x": ("kA_L", "kA_S"),
              "k2_bi_hybrid_physics_1x": ("kA_L", "kB_S"),
              "k3_bi_cognitive_patience_1x": ("kC_L", "kC_S")}
ARMS = list(ARM_PASSES)


def build_arm(arm, win):
    p = ENG / f"{arm}__{win}__0.csv"
    if p.exists():
        return
    lm, sm = ARM_PASSES[arm]
    L = _load_raw(lm, win); Sd = _load_raw(sm, win)
    if L is None or Sd is None:
        print(f"[wait] {arm} {win}: pass missing", flush=True); return
    L = L.copy(); L["side"] = "LONG"
    Sd = Sd.copy(); Sd["side"] = "SHORT"
    all_ = pd.concat([L, Sd], ignore_index=True).sort_values("entry_time")
    accepted, last_exit = [], None
    for _, tr in all_.iterrows():
        if last_exit is None or tr.entry_time >= last_exit:
            accepted.append(tr); last_exit = tr.exit_time
    merged = pd.DataFrame(accepted).reset_index(drop=True)
    cash = 100.0; pnls = []; notionals = []
    for tr in merged.itertuples():
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash / (1.0 + FCOST)
        pnls.append(round(notional * unit, 6)); notionals.append(round(notional, 4))
        cash += pnls[-1]
    merged["net_pnl_book"] = merged["net_pnl"]
    merged["net_pnl"] = pnls
    merged["notional_book"] = merged["notional"]
    merged["notional"] = notionals
    merged.to_csv(p, index=False)
    s = T.summarise(merged.copy(), arm, win, 0)
    (ENG / f"{arm}__{win}__0.json").write_text(json.dumps(s, indent=1, default=str))
    (CELLS / f"{arm}__{win}__0.json").write_text(json.dumps(s, indent=1, default=str))
    print(f"[{arm}] {win} n={s['n']} net={s['net']:+.2f} "
          f"(L={int((merged.side=='LONG').sum())} S={int((merged.side=='SHORT').sum())})", flush=True)


def gate1():
    wins = ["NOV26"] + list(GATE1_WINS)
    run_pass("kA_L", wins, T.DEFAULT_DATA, anchor=True, patience=False)
    ensure_inv()
    run_pass("kA_S", wins, str(INV), anchor=True, patience=False)
    run_pass("kB_S", wins, str(INV), anchor=False, patience=False)
    run_pass("kC_L", wins, T.DEFAULT_DATA, anchor=True, patience=True)
    run_pass("kC_S", wins, str(INV), anchor=True, patience=True)
    for win in wins:
        for arm in ARMS:
            build_arm(arm, win)
    scores = {}
    for arm in ARMS:
        tot = 0.0; ok = True
        for w in GATE1_WINS:
            p = ENG / f"{arm}__{w}__0.json"
            if not p.exists():
                ok = False; break
            tot += json.loads(p.read_text())["net"]
        if ok:
            scores[arm] = round(tot, 2)
    surv = [a for a, _ in sorted(scores.items(), key=lambda x: -x[1])[:2]]
    print("GATE1:", scores, "-> survivors:", surv, flush=True)
    return surv


def gate2(arms):
    run_pass("kA_L", list(GATE2_WINS), T.DEFAULT_DATA, anchor=True, patience=False)
    run_pass("kA_S", list(GATE2_WINS), str(INV), anchor=True, patience=False)
    run_pass("kB_S", list(GATE2_WINS), str(INV), anchor=False, patience=False)
    run_pass("kC_L", list(GATE2_WINS), T.DEFAULT_DATA, anchor=True, patience=True)
    run_pass("kC_S", list(GATE2_WINS), str(INV), anchor=True, patience=True)
    for win in GATE2_WINS:
        for arm in arms:
            build_arm(arm, win)
    print("GATE2 done for", arms, flush=True)


def main():
    t0 = time.time()
    what = sys.argv[1] if len(sys.argv) > 1 else "gate1"
    if what == "gate1":
        gate1()
    elif what == "gate2":
        gate2(sys.argv[2].split(","))
    print(f"\nv61 {what} total {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
