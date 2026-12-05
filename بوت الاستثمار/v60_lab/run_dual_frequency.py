#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_dual_frequency.py -- Dual-Allocation simulation (owner-ordered,
2026-11-17): Seat 1 (50%) = M_Harvest 1H swing harvester, Seat 2 (50%)
= monster engine E1 k=0.30 (its frozen v60 cell books, scaled x1.5 from
the $100 base to the $150 seat). Base capital $300. Windows IS, B_open,
OOS_C. B_sealed is NEVER touched.

Seat rules (spec 3): harvest normally holds at most 1 open trade; when
NO E1 (4H monster) position is open at the harvest entry time, harvest
may hold up to 2 concurrent trades on different coins. Harvest risk =
2% of the harvest seat equity per trade, spot long only, leverage 1.0
(notional capped by free seat cash). All harvest fills: next-bar open,
slippage 2bps, fee 10bps/side (RB execution basis).

Outputs: results/v60/dual/<window>_harvest_trades.csv,
<window>_monthly.csv and results/v60/DUAL_FREQ_REPORT.md.
This module is EXPERIMENTAL: v60-final stays RB; nothing here changes it.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import metrics_v60 as M
import m_harvest as H

RES = ROOT / "results" / "v60"
OUTD = RES / "dual"
LEGACY = ROOT / "data" / "binance_5m"
PARQUET = ROOT / "data" / "binance_5m_v60"
CAPITAL, SEAT = 300.0, 150.0
RISK_PCT = 0.02
WINDOWS = ("IS", "B_open", "OOS_C")
E1_BOOK = {"IS": "E1_IS_k030", "B_open": "E1_Bopen_k030", "OOS_C": "E1_OOSC_k030"}
RB_BOOK = {"IS": "x2__IS__through_1bp__s2__f10.0", "B_open": "x2__B_open__through_1bp__s2__f10.0",
           "OOS_C": "x2__OOS_C__through_1bp__s2__f10.0"}


def load5(symbol: str, window: str, a: str, b: str) -> pd.DataFrame:
    legacy_dir = LEGACY / f"{symbol}_5m"
    if window != "B_open" and legacy_dir.exists():
        df = pd.concat([pd.read_csv(f) for f in sorted(legacy_dir.glob("*.csv.gz"))],
                       ignore_index=True)
        df["Datetime"] = pd.to_datetime(df.Datetime).dt.tz_localize(None)
    else:
        df = pd.read_parquet(PARQUET / f"{symbol}_5m.parquet")
        df = df.rename(columns={"open": "Open", "high": "High", "low": "Low",
                                "close": "Close", "volume": "Volume"})
        df["Datetime"] = pd.to_datetime(df.Datetime).dt.tz_localize(None)
    df = df[(df.Datetime >= a) & (df.Datetime <= b)]
    return df.sort_values("Datetime").reset_index(drop=True)


def dual_sim(cands: list[dict], e1: pd.DataFrame, window: str) -> pd.DataFrame:
    a, b = M.WINDOWS[window]
    def _n(x):
        t = pd.Timestamp(x)
        return t.tz_localize(None) if t.tzinfo is not None else t
    e1_open = [(_n(r.entry_time), _n(r.exit_time))
               for r in e1.itertuples()] if len(e1) else []
    eq, open_trades, done = SEAT, [], []
    for c in sorted(cands, key=lambda x: x["entry_time"]):
        t_in = pd.Timestamp(c["entry_time"])
        if not (pd.Timestamp(a) <= t_in <= pd.Timestamp(b)):
            continue
        still = []
        for o in open_trades:                       # settle matured trades
            if pd.Timestamp(o["exit_time"]) <= t_in:
                eq += o["net_pnl"]; done.append(o)
            else:
                still.append(o)
        open_trades = still
        e1_busy = any(s <= t_in < e for s, e in e1_open)
        max_conc = 1 if e1_busy else 2
        if len(open_trades) >= max_conc:
            continue
        if any(o["symbol"] == c["symbol"] for o in open_trades):
            continue
        free_cash = eq - sum(o["notional"] for o in open_trades)
        notional = min(RISK_PCT * eq / c["risk_frac"], free_cash)
        if notional < 0.10 * eq:
            continue
        tr = dict(c)
        tr["notional"] = float(notional)
        tr["net_pnl"] = float(notional * c["pnl_frac"])
        open_trades.append(tr)
    done.extend(open_trades)
    return pd.DataFrame(done).sort_values("exit_time").reset_index(drop=True) \
        if done else pd.DataFrame()


def monthly_table(htr: pd.DataFrame, e1: pd.DataFrame, window: str) -> pd.DataFrame:
    a, b = M.WINDOWS[window]
    months = pd.period_range(a, b, freq="M")
    e1s = e1.copy()
    if len(e1s):
        e1s["net_pnl"] = e1s.net_pnl * (SEAT / 100.0)
    alltr = pd.concat([htr[["exit_time", "net_pnl"]] if len(htr) else htr,
                       e1s[["exit_time", "net_pnl"]] if len(e1s) else e1s],
                      ignore_index=True)
    rows, eq = [], CAPITAL
    for mo in months:
        key = str(mo)
        h_m = htr[htr.exit_time.astype(str).str[:7] == key] if len(htr) else htr
        pnl = float(alltr[alltr.exit_time.astype(str).str[:7] == key].net_pnl.sum()) \
            if len(alltr) else 0.0
        ret = pnl / eq * 100 if eq > 0 else 0.0
        eq += pnl
        rows.append(dict(month=key, harvest_trades_closed=int(len(h_m)),
                         harvest_wins=int((h_m.net_pnl > 0).sum()) if len(h_m) else 0,
                         harvest_pnl_usd=round(float(h_m.net_pnl.sum()), 2) if len(h_m) else 0.0,
                         combined_pnl_usd=round(pnl, 2), combined_ret_pct=round(ret, 2),
                         equity_end=round(eq, 2)))
    return pd.DataFrame(rows)


def window_metrics(mt: pd.DataFrame) -> dict:
    r = mt.combined_ret_pct
    eq = CAPITAL * np.cumprod(1 + np.concatenate([[0], r.values / 100]))[1:]
    curve = np.concatenate([[CAPITAL], eq])
    dd = float(((np.maximum.accumulate(curve) - curve) / np.maximum.accumulate(curve)).max() * 100)
    yrs = len(r) / 12
    cagr = ((curve[-1] / CAPITAL) ** (1 / yrs) - 1) * 100 if curve[-1] > 0 else -100.0
    return dict(final_equity=float(curve[-1]), CAGR_pct=cagr, maxDD_pct=dd,
                Calmar=(cagr / dd if dd > 0 else float("inf")),
                green_months=int((r > 0).sum()), n_months=int(len(r)),
                median_month=float(r.median()), best_month=float(r.max()),
                worst_month=float(r.min()))


def main():
    OUTD.mkdir(parents=True, exist_ok=True)
    L = ["# DUAL FREQUENCY REPORT — M_Harvest (1H) + E1 k=0.30 monsters, $300 base",
         "", "> **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026**",
         "", "وحدة تجريبية بأمر المالك (2026-11-17, DECISIONS D15). لا تغيّر v60-final (RB).",
         "التنفيذ: through/next-bar, slip 2bps, fee 10bps/side. المقعد 1 = 150$ حصاد 1H",
         "(مخاطرة 2% من حقوق المقعد/صفقة), المقعد 2 = 150$ وحوش E1 k=0.30 (كتب v60 ×1.5).",
         "قاعدة المقعدين: حصاد ≤1 صفقة مفتوحة, و≤2 على عملتين مختلفتين فقط عند غياب أي صفقة E1 مفتوحة.", ""]
    for w in WINDOWS:
        a, b = M.WINDOWS[w]
        warm = str(pd.Timestamp(a) - pd.Timedelta(days=10))[:10]
        end = str(pd.Timestamp(b) + pd.Timedelta(days=2))[:10]
        cands = []
        for s in H.BASKET:
            df = load5(s, w, warm, end)
            cands += H.candidates(df, s)
            print(w, s, "candidates so far", len(cands), flush=True)
        e1 = pd.read_csv(RES / "cells" / f"{E1_BOOK[w]}.csv")
        htr = dual_sim(cands, e1, w)
        htr.to_csv(OUTD / f"{w}_harvest_trades.csv", index=False)
        mt = monthly_table(htr, e1, w)
        mt.to_csv(OUTD / f"{w}_monthly.csv", index=False)
        wm = window_metrics(mt)
        rb = pd.read_csv(RES / "phase24b" / f"{RB_BOOK[w]}.csv")
        rb_mr = M.monthly_returns(rb, w) * 100
        h_green = int((mt.harvest_pnl_usd > 0).sum())
        L += [f"## {w} (from $300: Harvest $150 + E1 $150)", "",
              f"- صفقات الحصاد المقبولة بالمقاعد: **{len(htr)}** (مرشحات قبل المقاعد: {len(cands)}), "
              f"منها رابحة: {int((htr.net_pnl > 0).sum()) if len(htr) else 0} "
              f"({(htr.net_pnl > 0).mean() * 100:.1f}% win) — أسباب الخروج: "
              f"{htr.exit_reason.value_counts().to_dict() if len(htr) else {}}",
              f"- صافي الحصاد وحده: ${htr.net_pnl.sum():,.2f} على مقعد 150$; "
              f"أشهر كان فيها الحصاد أخضر: {h_green}/{len(mt)}",
              f"- **المزدوج: نهائي ${wm['final_equity']:,.2f}** من 300$ | CAGR {wm['CAGR_pct']:.2f}% | "
              f"maxDD {wm['maxDD_pct']:.2f}% | Calmar {wm['Calmar']:.2f} | أشهر خضراء {wm['green_months']}/{wm['n_months']} "
              f"({wm['green_months'] / wm['n_months'] * 100:.0f}%) | وسيط الشهر {wm['median_month']:.2f}% | "
              f"أفضل {wm['best_month']:.2f}% | أسوأ {wm['worst_month']:.2f}%",
              f"- النظام السابق وحده (RB, كتاب $100): أشهر خضراء {(rb_mr > 0).sum()}/{len(rb_mr)} "
              f"({(rb_mr > 0).mean() * 100:.0f}%), وسيط الشهر {rb_mr.median():.2f}%",
              f"- متوسط صفقات حصاد مغلقة/شهر: {len(htr) / len(mt):.2f}, منها رابحة/شهر: "
              f"{(int((htr.net_pnl > 0).sum()) if len(htr) else 0) / len(mt):.2f}",
              "", "### شهرياً (تفاصيل كاملة في dual/" + w + "_monthly.csv)", "",
              "| month | harvest closed | harvest wins | harvest $ | combined $ | combined % | equity |",
              "|---|---|---|---|---|---|---|"]
        for r in mt.itertuples():
            L.append(f"| {r.month} | {r.harvest_trades_closed} | {r.harvest_wins} | "
                     f"{r.harvest_pnl_usd:,.2f} | {r.combined_pnl_usd:,.2f} | "
                     f"{r.combined_ret_pct:.2f} | {r.equity_end:,.2f} |")
        L.append("")
        print(w, wm, flush=True)
    (RES / "DUAL_FREQ_REPORT.md").write_text("\n".join(L), encoding="utf-8")
    print("WROTE", RES / "DUAL_FREQ_REPORT.md", flush=True)


if __name__ == "__main__":
    main()
