#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Section 3.4: coin-months that rose >= 40% close-to-close (1h closes):
did the bot enter, how much did it capture, seat/cooldown state.
ICT-signal presence is observable from the book only as an actual entry
(DECISIONS D8); no synthetic oracle is used."""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import metrics_v60 as M
from diagnose_sec3 import load

CACHE = ROOT / "results" / "v60" / "oracle" / "h1_cache"
OUT = ROOT / "results" / "v60" / "diag"
BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]


def coin_month_returns(window):
    src = "parquet" if window == "B_open" else "legacy"
    a, b = M.WINDOWS[window]
    rows = []
    for sym in BASE8:
        d = pd.read_csv(CACHE / f"{sym}_{src}.csv.gz", parse_dates=["ts"])
        if getattr(d.ts.dt, "tz", None) is not None:
            d["ts"] = d.ts.dt.tz_convert("UTC").dt.tz_localize(None)
        d = d[(d.ts >= a) & (d.ts <= pd.Timestamp(b) + pd.Timedelta(days=1))]
        g = d.groupby(d.ts.dt.strftime("%Y-%m")).close
        for mo, s in g:
            rows.append(dict(coin=sym, month=mo, coin_return_pct=(s.iloc[-1] / s.iloc[0] - 1) * 100))
    return pd.DataFrame(rows)


def main():
    rows = []
    for w in ("IS", "B_open", "OOS_C"):
        tr = load(w)
        cm = coin_month_returns(w)
        eq = 100 + tr.net_pnl.cumsum(); eq.index = tr.exit_time
        for r in cm[cm.coin_return_pct >= 40].itertuples():
            mo = pd.Period(r.month)
            ms, me = mo.start_time.tz_localize("UTC"), (mo + 1).start_time.tz_localize("UTC")
            ent = tr[(tr.coin == r.coin) & (tr.entry_time >= ms) & (tr.entry_time < me)]
            prev_eq = eq[eq.index < ms]
            start_eq = float(prev_eq.iloc[-1]) if len(prev_eq) else 100.0
            captured = float(ent.net_pnl.sum() / start_eq * 100) if len(ent) else 0.0
            overlap = tr[(tr.entry_time < me) & (tr.exit_time >= ms)]
            seat = ("free" if len(overlap) == 0 else
                    ("busy_winner" if (overlap.net_pnl > 0).any() else "busy_loser"))
            same_exit = tr[(tr.coin == r.coin) & (tr.exit_time >= ms - pd.Timedelta(days=14))
                           & (tr.exit_time < ms)]
            exits_sorted = tr.sort_values("exit_time")
            prev2 = exits_sorted[exits_sorted.exit_time < ms].tail(2)
            port_cd = len(prev2) == 2 and bool((prev2.net_pnl < 0).all())
            rows.append(dict(window=w, month=r.month, coin=r.coin,
                             coin_return_pct=round(r.coin_return_pct, 1),
                             bot_entered=bool(len(ent)), bot_trades=int(len(ent)),
                             bot_captured_pct=round(captured, 2),
                             bot_sum_R=round(float(ent.R.sum()), 1) if len(ent) else 0.0,
                             seat_state=seat, coin_cooldown_proxy=bool(len(same_exit)),
                             portfolio_cooldown_proxy=port_cd,
                             ict_signal_completed_from_book=bool(len(ent))))
    D = pd.DataFrame(rows)
    D.to_csv(OUT / "sec34_explosions.csv", index=False)
    print(D.to_string(index=False))
    print("rows", len(D), "entered", int(D.bot_entered.sum()))
    print("SEC34 DONE", flush=True)


if __name__ == "__main__":
    main()
