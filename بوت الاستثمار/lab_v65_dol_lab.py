#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v65_dol_lab.py -- in-engine test of the ICT DOL reaction brain.
Arms (engine global V65_MODE; entries/Fresh Touch untouched):
  base : V65 off (champion as shipped)
  m1   : liquidity-ladder reaction (S1 / FRONT-85% / T1 stations)
  m2   : m1 + context-aware DOL (counter-HTF banks at S1; aligned rides)
  m3   : winning DOL arm + conviction seat at merge (build-time flag)
Costs: champion shipped (0.04%/side via apply_fut); optional --bps N.
USAGE: lab_v65_dol_lab.py <arm> <win,win,...> [--bps 0]
Checkpoints per window/pass in results/v65_resim/."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import strategy_v59_futures_engine as SF
import lab_v50_tournament as T
import lab_v61_futures as L61
import lab_v61_report as R

OUT = T.RES / "v65_resim"; OUT.mkdir(parents=True, exist_ok=True)
DATA = HERE / "data" / "binance_5m"
INV = HERE / "data" / "binance_5m_inv"
WINS65 = dict(T.WINDOWS)
WINS65.update({"NOV26": ("2026-11-01", "2026-11-21"),
               "OOS23": ("2023-08-01", "2023-09-30"),
               "OOS24": ("2024-04-01", "2024-04-30")})
FCOST = 0.0004
ARMS = {"base": "off", "m1": "m1_ladder", "m2": "m2_context"}


def run_pass(mode, win, data_dir, arm, bps):
    name = f"{arm}__{mode}__{win}__b{bps}"
    p = OUT / f"{name}.csv"
    if p.exists():
        return pd.read_csv(p)
    T.S = SF
    L61._CFG.update(anchor=True, patience=False)
    L61.apply_fut("kA_L", bps)
    SF.FUT_PEN_POLICY = ""; SF.FUT_PEN_MIN_BPS = 0.0
    SF.FUT_LIVE_START_TS = None
    SF.V65_MODE = ARMS[arm]
    SF.V32_DATA_DIR = str(data_dir)
    a, b = WINS65[win]
    run = SF.run_backtest(SF.v34_data_dir(), a, b, warmup_days=60, tag=name)
    df = pd.DataFrame(run["trades"])
    df.to_csv(p, index=False)
    print(f"[{name}] n={len(df)}", flush=True)
    return df


def _grade(tr) -> int:
    try:
        return int(R.score5(tr))
    except Exception:
        return 0


def build(arm, wins, bps, seat="chrono"):
    rows = []
    for win in wins:
        L = run_pass("kA_L", win, DATA, arm, bps).copy(); L["side"] = "LONG"
        S = run_pass("kA_S", win, str(INV), arm, bps).copy(); S["side"] = "SHORT"
        for d in (L, S):
            d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
            d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
        all_ = pd.concat([L, S], ignore_index=True).sort_values("entry_time")
        acc, last = [], None
        if seat == "conviction":
            cand = all_.copy()
            cand["gr"] = [_grade(tr) for tr in cand.itertuples()]
            taken = []
            for tr in cand.sort_values(["gr", "entry_time"], ascending=[False, True]).itertuples():
                if all(tr.entry_time >= t[1] or tr.exit_time <= t[0] for t in taken):
                    taken.append((tr.entry_time, tr.exit_time)); acc.append(tr)
            acc = sorted(acc, key=lambda t: t.entry_time)
            last = None
            m = pd.DataFrame([t._asdict() if hasattr(t, "_asdict") else t.__dict__ for t in acc]) \
                if acc else pd.DataFrame(columns=all_.columns)
            if len(m) and "gr" in m: m = m.drop(columns=["gr"])
        else:
            for _, tr in all_.iterrows():
                if last is None or tr.entry_time >= last:
                    acc.append(tr); last = tr.exit_time
            m = pd.DataFrame(acc).reset_index(drop=True)
        if len(m) == 0:
            print(f"[{arm}] {win} merged n=0", flush=True); continue
        m = m.sort_values("entry_time").reset_index(drop=True)
        cash = 100.0; pn = []; nt = []
        for tr in m.itertuples():
            unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
            notional = cash / (1.0 + FCOST)
            pn.append(round(notional * unit, 6)); nt.append(round(notional, 4)); cash += pn[-1]
        m["net_pnl"] = pn; m["notional"] = nt; m["win"] = win
        rows.append(m)
        print(f"[{arm}] {win} merged n={len(m)} net={sum(pn):+.2f}", flush=True)
    book = pd.concat(rows, ignore_index=True).sort_values("entry_time")
    tag = f"{arm}{'__m3seat' if seat == 'conviction' else ''}__b{bps}"
    book.to_csv(OUT / f"{tag}__BOOK.csv", index=False)
    w, l = book[book.net_pnl > 0], book[book.net_pnl < 0]
    eq = 100 + book.sort_values("exit_time").net_pnl.cumsum()
    dd = float(((eq.cummax() - eq) / eq.cummax()).max() * 100) if len(eq) else 0.0
    s = {"arm": tag, "n": int(len(book)), "net": round(float(book.net_pnl.sum()), 2),
         "pf": round(float(w.net_pnl.sum() / -l.net_pnl.sum()), 3) if len(l) and l.net_pnl.sum() != 0 else 0.0,
         "wr": round(100.0 * float((book.net_pnl > 0).mean()), 1),
         "maxdd": round(dd, 1),
         "tails_R5": int((book.R >= 5).sum()), "tails_R10": int((book.R >= 10).sum()),
         "banks_v65": int((book.exit_reason == "V65_DOL_BANK").sum()),
         "months_neg": None}
    (OUT / f"{tag}__summary.json").write_text(json.dumps(s, indent=1))
    print("SUMMARY", json.dumps(s), flush=True)
    return s


if __name__ == "__main__":
    arm = sys.argv[1]
    wins = sys.argv[2].split(",")
    bps = int(sys.argv[sys.argv.index("--bps") + 1]) if "--bps" in sys.argv else 0
    seat = "conviction" if "--seat-conviction" in sys.argv else "chrono"
    t0 = time.time()
    build(arm, wins, bps, seat)
    print(f"done in {time.time()-t0:.0f}s", flush=True)
