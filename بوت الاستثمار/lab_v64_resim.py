#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v64_resim.py -- in-engine re-simulation of k1 under execution
policies (NO strategy rule changed; Fresh Touch untouched):
  base_harsh : fills as shipped, harsh costs only
  pen0       : strict, penetration > 0 ticks in touch bar
  pen1       : strict, penetration > 1 bps
  pen2       : strict, penetration > 2 bps
  ttl3       : order TTL 3 exec bars after first superficial touch (pen>0)
Harsh costs for ALL arms: FEE=0.0005/side + EXIT_SLIPPAGE_BPS=5.
USAGE: lab_v64_resim.py <policy>   (checkpoints per window/pass)"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import strategy_v59_futures_engine as SF
import lab_v50_tournament as T
import lab_v61_futures as L61

OUT = T.RES / "v64_resim"; OUT.mkdir(parents=True, exist_ok=True)
DATA = HERE / "data" / "binance_5m"
INV = HERE / "data" / "binance_5m_inv"
WINS = ("W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2")
POLICIES = {"base_harsh": ("", 0.0), "pen0": ("strict", 0.0),
            "pen1": ("strict", 1.0), "pen2": ("strict", 2.0),
            "ttl3": ("ttl3", 0.0)}
FCOST = 0.0005


def run_pass(mode, win, data_dir, policy):
    name = f"{policy}__{mode}__{win}"
    p = OUT / f"{name}.csv"
    if p.exists():
        return pd.read_csv(p)
    T.S = SF
    L61._CFG.update(anchor=True, patience=False)
    L61.apply_fut("kA_L", 0)
    SF.FEE = 0.0005; SF.SLIPPAGE_BPS = 0.0; SF.EXIT_SLIPPAGE_BPS = 5.0
    SF.FUT_PEN_POLICY, SF.FUT_PEN_MIN_BPS = POLICIES[policy]
    SF.FUT_LIVE_START_TS = None
    SF.V32_DATA_DIR = str(data_dir)
    a, b = T.WINDOWS[win]
    run = SF.run_backtest(SF.v34_data_dir(), a, b, warmup_days=60, tag=name)
    df = pd.DataFrame(run["trades"])
    df.to_csv(p, index=False)
    print(f"[{name}] n={len(df)}", flush=True)
    return df


def build(policy):
    rows = []
    for win in WINS:
        L = run_pass("kA_L", win, DATA, policy); L = L.copy(); L["side"] = "LONG"
        S = run_pass("kA_S", win, str(INV), policy); S = S.copy(); S["side"] = "SHORT"
        for d in (L, S):
            d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
            d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
        all_ = pd.concat([L, S], ignore_index=True).sort_values("entry_time")
        acc, last = [], None
        for _, tr in all_.iterrows():
            if last is None or tr.entry_time >= last:
                acc.append(tr); last = tr.exit_time
        m = pd.DataFrame(acc).reset_index(drop=True)
        cash = 100.0; pn = []; nt = []
        for tr in m.itertuples():
            unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
            notional = cash / (1.0 + FCOST)
            pn.append(round(notional * unit, 6)); nt.append(round(notional, 4)); cash += pn[-1]
        m["net_pnl"] = pn; m["notional"] = nt; m["win"] = win
        rows.append(m)
        print(f"[{policy}] {win} merged n={len(m)} net={sum(pn):+.2f}", flush=True)
    book = pd.concat(rows, ignore_index=True).sort_values("entry_time")
    book.to_csv(OUT / f"{policy}__BOOK43.csv", index=False)
    w, l = book[book.net_pnl > 0], book[book.net_pnl < 0]
    eq = 100 + book.sort_values("exit_time").net_pnl.cumsum()
    dd = float(((eq.cummax() - eq) / eq.cummax()).max() * 100)
    s = {"policy": policy, "n": int(len(book)), "net": round(float(book.net_pnl.sum()), 2),
         "pf": round(float(w.net_pnl.sum() / -l.net_pnl.sum()), 3) if len(l) and l.net_pnl.sum() < 0 else 0.0,
         "wr": round(float((book.net_pnl > 0).mean() * 100), 1), "maxdd": round(dd, 1),
         "tails_R5": int((book.R >= 5).sum()), "tails_R10": int((book.R >= 10).sum())}
    (OUT / f"{policy}__summary.json").write_text(json.dumps(s, indent=1))
    print("SUMMARY", json.dumps(s), flush=True)
    return s


if __name__ == "__main__":
    t0 = time.time()
    build(sys.argv[1])
    print(f"done in {time.time() - t0:.0f}s", flush=True)
