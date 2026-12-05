#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v71_truebacktest.py -- TRUE re-simulation, not book repricing.
For every window with raw engine output (v65_resim base__kA_L/S), the
seat merge is rebuilt from zero: with A1, a trade EXITS EARLIER, frees
the single seat earlier, and previously seat-skipped engine trades
ENTER the sequence -- changing downstream streak, sizing and cash.
BASE rebuilds the same merge with original exits (control). Entries,
stops and engine exits come from the engine's own raw files; A1 walks
raw Binance 5m bars. Canonical streak: from original engine R of the
ACCEPTED sequence. Windows covered: OLD7, OOS23, W1, OOS24, MOD_Y2,
NOV26 (raw checkpoints that exist; 2024-05..2025-10 has no raw
checkpoint in this repo and is disclosed, not faked)."""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lab_v67_shredder as L67
import lab_v70_sniper as L70
import lab_v71_forensic_test as F71

CAPS = L70.CAPS70["v70_sniper_turbo"]
FC = 0.0004
WINDOWS = ["OLD7", "OOS23", "W1", "OOS24", "MOD_Y2", "NOV26"]


def ratchet_exit(tr):
    """(new_R, new_exit_time) if A1 floor hits before engine exit."""
    sym = tr.symbol.replace("_5m", "")
    try: t, o, h, l, c = F71.load_sym(sym)
    except Exception: return None
    e, s = F71.real_entry_stop(tr)
    dsgn = 1 if tr.side == "LONG" else -1
    risk = abs(e - s)
    if risk <= 0: return None
    i0 = int(np.searchsorted(t, np.datetime64(tr.entry_time)))
    i1 = int(np.searchsorted(t, np.datetime64(tr.exit_time)))
    if i0 >= len(t) or i1 <= i0: return None
    mfe = 0.0; floor_R = None
    for i in range(i0, min(i1, len(t))):
        if floor_R is not None:
            fpx = e + dsgn * floor_R * risk
            if (dsgn > 0 and l[i] <= fpx) or (dsgn < 0 and h[i] >= fpx):
                ts = pd.Timestamp(t[i]); return floor_R, (ts.tz_localize("UTC") if ts.tzinfo is None else ts)
        fav = ((h[i] - e) if dsgn > 0 else (e - l[i])) / risk
        mfe = max(mfe, fav)
        nf = 1.5 if mfe >= 8 else (0.25 if mfe >= 3 else None)
        if nf is not None and (floor_R is None or nf > floor_R): floor_R = nf
    return None


def raw_window(w):
    frames = []
    for suf, side in (("kA_L", "LONG"), ("kA_S", "SHORT")):
        p = L67.RES / "v65_resim" / f"base__{suf}__{w}__b0.csv"
        d = pd.read_csv(p); d["side"] = side; frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    for c in ("entry_time", "exit_time"):
        d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    return d.sort_values("entry_time").reset_index(drop=True)


def run(d, use_a1):
    cash = 100.0; peak = 100.0; maxdd = 0.0; streak = 0
    last_exit = None; accepted = 0; wins = 0; net = 0.0; fired = 0; new_entries = 0
    base_keys = set()
    for t in d.itertuples():
        exit_t, new_R = t.exit_time, None
        if use_a1:
            r = ratchet_exit(t)
            if r: new_R, exit_t = r
        if last_exit is not None and t.entry_time < last_exit: continue
        accepted += 1; last_exit = exit_t
        sc = int(t.score) if "score" in d.columns else 0
        g = L70.classify_v70(float(t.risk_pct), sc, streak)
        lev, cap = CAPS[g]
        unit = float(t.net_pnl) / float(t.notional) if float(t.notional) > 0 else 0.0
        notional = min(cash * lev / (1 + lev * FC), cash * cap / max(float(t.risk_pct) / 100 + 2 * FC, 1e-9))
        pnl = notional * unit
        if new_R is not None and abs(float(t.R)) > 0.05:
            pnl = pnl * new_R / float(t.R); fired += 1
        cash += pnl; net += pnl; wins += 1 if pnl > 0 else 0
        peak = max(peak, cash); maxdd = max(maxdd, (peak - cash) / peak if peak else 0)
        streak = streak + 1 if float(t.R) <= -0.5 else 0
        base_keys.add((str(t.entry_time), t.symbol, t.side))
    return {"accepted": accepted, "net": round(net, 2), "cash": round(cash, 2),
            "wr": round(wins / accepted * 100, 1) if accepted else 0,
            "dd": round(maxdd * 100, 1), "fired": fired, "keys": base_keys}


if __name__ == "__main__":
    tot = {"BASE": 0.0, "A1": 0.0}
    for w in WINDOWS:
        d = raw_window(w)
        b = run(d, False); a = run(d, True)
        gained = len(a["keys"] - b["keys"]); lost = len(b["keys"] - a["keys"])
        tot["BASE"] += b["net"]; tot["A1"] += a["net"]
        print(f"{w:7} raw={len(d):4} | BASE acc={b['accepted']:4} net={b['net']:+8.2f} WR={b['wr']:5.1f} DD={b['dd']:4.1f}% | "
              f"A1 acc={a['accepted']:4} net={a['net']:+8.2f} WR={a['wr']:5.1f} DD={a['dd']:4.1f}% fired={a['fired']} seat-changed +{gained}/-{lost}")
    print(f"\nTOTAL net over covered windows: BASE {tot['BASE']:+.2f} -> A1 {tot['A1']:+.2f} (each window starts at $100; not a continuous equity curve)")
