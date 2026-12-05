#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_spot_v58_vs_v59_audit.py -- FAST diagnostic (<1 min), ZERO new
engine generation. Reads only preserved books:
  spot v58 family: results/v52_engine/m5_kz, v55_engine/s3_unfreeze,
                   v57_engine/u1_stop_streak, v58_engine/x4_p1_shield,
                   v58_engine/x2_s3_fast24, v58_engine/x5_full_option_spot
  futures long leg: results/v71_candle43/fresh__kA_L__* (engine output
                   already generated candle-by-candle), re-merged
                   causally as HALAL SPOT 1.0x cash (price-move PnL
                   minus 0.2% round-trip spot fee), +/- A1 shield.
Answers Q1 (arsenal + stack), Q2 (spot v58 vs v59-long-spot),
Q3 (narrow-stop absolute-return bottleneck + seat freeing/swap),
Q4 (strong vs weak months / seat drought)."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
RES = HERE / "results"
WINS = ["W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2"]
SPOT_FEE_RT = 0.002          # 0.1% x 2 spot round trip


def load_spot(sub, arm):
    fs = []
    for w in WINS:
        p = RES / sub / f"{arm}__{w}__0.csv"
        if p.exists():
            d = pd.read_csv(p); d["win"] = w; fs.append(d)
    d = pd.concat(fs, ignore_index=True)
    for c in ("entry_time", "exit_time"):
        d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    return d.sort_values("entry_time").reset_index(drop=True)


def metrics(d, label):
    d = d.sort_values("exit_time")
    unit = d.net_pnl / d.notional.replace(0, np.nan) if "notional" in d else d.net_pnl / 100.0
    cash = 100.0; peak = 100.0; dd = 0.0; curve = []
    for u in unit.fillna(0):
        cash += cash * u; peak = max(peak, cash); dd = max(dd, (peak - cash) / peak); curve.append(cash)
    monthly = d.groupby(d.exit_time.dt.strftime("%Y-%m")).net_pnl.sum()
    w = d[d.net_pnl > 0]; l = d[d.net_pnl <= 0]
    return {"arm": label, "n": len(d), "net_windowsum": round(d.net_pnl.sum(), 2),
            "compound_end": round(cash, 2), "wr": round((d.net_pnl > 0).mean() * 100, 1),
            "pf": round(w.net_pnl.sum() / -l.net_pnl.sum(), 3) if l.net_pnl.sum() < 0 else 0.0,
            "dd_pct": round(dd * 100, 1), "months+": f"{(monthly > 0).sum()}/{len(monthly)}",
            "monthly": monthly}


def show(m):
    print(f"{m['arm']:28} n={m['n']:5} winSum=${m['net_windowsum']:+9.2f} compound=${m['compound_end']:9.2f} "
          f"WR={m['wr']:5.1f}% PF={m['pf']:5.3f} DD={m['dd_pct']:5.1f}% months+={m['months+']}")


# ---------------- Q2/Q3: v59 LONG leg as halal spot -----------------
import lab_v71_candle43 as C
import lab_v71_forensic_test as F71

def load_longs():
    fs = []
    for win in C.ORDER:
        p = C.OUT / f"fresh__kA_L__{win}.csv"
        if p.exists():
            d = pd.read_csv(p); d["win"] = win; fs.append(d)
    d = pd.concat(fs, ignore_index=True)
    for c in ("entry_time", "exit_time"):
        d[c] = pd.to_datetime(d[c], utc=True, format="mixed")
    d["side"] = "LONG"
    return d.sort_values("entry_time").reset_index(drop=True)


_BARS = {}
def close_at(sym, ts):
    s = sym.replace("_5m", "")
    if s not in _BARS: _BARS[s] = F71.load_sym(s)
    t, o, h, l, c = _BARS[s]
    i = int(np.searchsorted(t, np.datetime64(ts.tz_localize(None) if hasattr(ts, "tz_localize") else ts)))
    return float(c[min(max(i, 0), len(t) - 1)])


def merge_spot(cands, use_a1=False, skip_narrow=None, swap=False):
    cash = 100.0; peak = 100.0; dd = 0.0; last_exit = None; open_tr = None
    rows = []; skipped_wide = 0
    for tr in cands.itertuples():
        exit_t, exit_px, new_R = tr.exit_time, float(tr.exit_price), None
        if use_a1:
            r = C.ratchet_exit(tr)
            if r: new_R, exit_t = r
        narrow = float(tr.risk_pct) < 0.30
        if last_exit is not None and tr.entry_time < last_exit:
            if float(tr.risk_pct) >= 0.50: skipped_wide += 1
            if swap and open_tr is not None and float(tr.risk_pct) >= 0.50 and open_tr["narrow"]:
                px = close_at(open_tr["sym"], tr.entry_time)
                unit = px / open_tr["entry"] - 1 - SPOT_FEE_RT
                pnl = open_tr["notional"] * unit
                cash += pnl; rows.append({**open_tr, "exit_time": tr.entry_time, "net_pnl": pnl, "swap_out": True})
                last_exit = None; open_tr = None
            else:
                continue
        if last_exit is not None and tr.entry_time < last_exit: continue
        if skip_narrow is not None and float(tr.risk_pct) < skip_narrow: continue
        notional = cash / (1 + 0.001)
        if new_R is not None:                       # A1 floor exit in R terms
            unit = new_R * float(tr.risk_pct) / 100 - SPOT_FEE_RT
        else:
            unit = exit_px / float(tr.entry_price) - 1 - SPOT_FEE_RT
        pnl = notional * unit
        cash += pnl; last_exit = exit_t
        rec = {"entry_time": tr.entry_time, "exit_time": exit_t, "symbol": tr.symbol,
               "net_pnl": pnl, "notional": notional, "risk_pct": float(tr.risk_pct),
               "entry": float(tr.entry_price), "sym": tr.symbol, "narrow": narrow, "swap_out": False}
        rows.append(rec); open_tr = rec
        peak = max(peak, cash); dd = max(dd, (peak - cash) / peak if peak else 0)
    d = pd.DataFrame(rows)
    return d, {"compound_end": round(cash, 2), "dd_pct": round(dd * 100, 1), "skipped_wide": skipped_wide}


if __name__ == "__main__":
    print("=" * 100); print("Q1 -- v58 ARSENAL (preserved books, windows sum + real compounding)"); print("=" * 100)
    arms = [("v52_engine", "m5_kz", "m5_kz (OFFICIAL CHAMPION)"),
            ("v55_engine", "s3_unfreeze", "s3_unfreeze (v55 candidate)"),
            ("v57_engine", "u1_stop_streak", "u1_stop_streak (v57 accum champ)"),
            ("v58_engine", "x4_p1_shield", "STACK m5+u1+x4 (no s3)"),
            ("v58_engine", "x2_s3_fast24", "STACK m5+u1+s3fast24"),
            ("v58_engine", "x5_full_option_spot", "FULL stack x5 (ratchet+s3+seat+x4)")]
    spot = {}
    for sub, arm, label in arms:
        try:
            d = load_spot(sub, arm); spot[label] = (d, metrics(d, label)); show(spot[label][1])
        except Exception as e:
            print(f"{label:28} MISSING ({e})")

    print("\n" + "=" * 100); print("Q2 -- SPOT v58 vs v59 LONG-LEG AS HALAL SPOT 1.0x"); print("=" * 100)
    longs = load_longs()
    print(f"v59 long candidates (fresh engine, 43m): {len(longs)}")
    d_noa1, m_noa1 = merge_spot(longs, use_a1=False)
    d_a1, m_a1 = merge_spot(longs, use_a1=True)
    for d, m, lab in ((d_noa1, m_noa1, "v59-LONG spot 1.0x (no A1)"), (d_a1, m_a1, "v59-LONG spot 1.0x + A1")):
        mm = metrics(d.assign(notional=d.notional), lab); mm["compound_end"] = m["compound_end"]; mm["dd_pct"] = m["dd_pct"]
        show(mm)
    print("(spot arms above are window-summed books; compound = unit-compounded chronologically)")

    print("\n" + "=" * 100); print("Q3 -- NARROW-STOP ABSOLUTE-RETURN BOTTLENECK (spot 1.0x)"); print("=" * 100)
    for name, d in (("m5_kz book", spot["m5_kz (OFFICIAL CHAMPION)"][0]), ("v59-LONG spot accepted", d_noa1)):
        d = d.copy(); d["hold_h"] = (d.exit_time - d.entry_time).dt.total_seconds() / 3600
        print(f"-- {name} (total seat-hours {d.hold_h.sum():.0f})")
        for lo, hi, lab in ((0, 0.30, "risk<0.30%"), (0.30, 0.50, "0.30-0.50%"), (0.50, 99, "risk>=0.50%")):
            b = d[(d.risk_pct >= lo) & (d.risk_pct < hi)]
            if len(b):
                fee_share = (0.002 / (b.risk_pct / 100)).mean() * 100
                print(f"   {lab:12} n={len(b):4} WR={(b.net_pnl > 0).mean() * 100:5.1f}% avg$={b.net_pnl.mean():+6.2f} "
                      f"tot$={b.net_pnl.sum():+8.2f} seat-h={b.hold_h.sum():6.0f} ({b.hold_h.sum() / d.hold_h.sum() * 100:4.1f}%) fee/R~{fee_share:4.0f}%")
    d_skip, m_skip = merge_spot(longs, skip_narrow=0.30)
    d_swap, m_swap = merge_spot(longs, swap=True)
    print(f"wide candidates seat-blocked in baseline merge: {m_noa1['skipped_wide']}")
    for d, m, lab in ((d_skip, m_skip, "v59-LONG spot SKIP narrow<0.30"), (d_swap, m_swap, "v59-LONG spot PRIORITY SWAP")):
        mm = metrics(d.assign(notional=d.notional), lab); mm["compound_end"] = m["compound_end"]; mm["dd_pct"] = m["dd_pct"]; show(mm)

    print("\n" + "=" * 100); print("Q4 -- STRONG vs WEAK MONTHS (m5_kz) + SEAT DROUGHT"); print("=" * 100)
    d = spot["m5_kz (OFFICIAL CHAMPION)"][0].copy()
    mo = spot["m5_kz (OFFICIAL CHAMPION)"][1]["monthly"]
    print(f"2024-11: ${mo.get('2024-11', 0):+.2f} | 2025-05: ${mo.get('2025-05', 0):+.2f} | MOD_Y2 months avg: "
          f"${np.mean([v for k, v in mo.items() if '2025-11' <= k <= '2026-10']):+.2f}")
    d["hold_h"] = (d.exit_time - d.entry_time).dt.total_seconds() / 3600
    for lab, a, b in (("2024-11 (strong)", "2024-11-01", "2024-12-01"), ("2025-05 (strong)", "2025-05-01", "2025-06-01"),
                      ("MOD_Y2 (weak yr)", "2025-11-01", "2026-11-01")):
        w = d[(d.entry_time >= a) & (d.entry_time < b)]
        span_h = (pd.Timestamp(b, tz="UTC") - pd.Timestamp(a, tz="UTC")).total_seconds() / 3600
        print(f"{lab:18} trades={len(w):3} net=${w.net_pnl.sum():+8.2f} WR={(w.net_pnl > 0).mean() * 100 if len(w) else 0:5.1f}% "
              f"seat-busy={w.hold_h.sum() / span_h * 100:5.1f}% avgRisk={w.risk_pct.mean() if len(w) else 0:.2f}%")
