#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_audit_pack.py -- focused auditor pack for 4 trades of 2026-11-07..21:
key candles only (2h before, life of trade condensed to hourly extremes,
6h after exit), geometry, and ICT narrative from the forensic records."""
import gzip
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE / "data" / "binance_5m"
TRADES = [
    dict(tag="WINNER", sym="SOLUSDT", side="SHORT", grade="A", score=3,
         entry="2026-11-09 16:00", entry_px=88.03, sl=88.46, exit="2026-11-11 10:30",
         exit_px=83.68, reason="STOP_BLUE (swing trail)", R=10.53, pnl=22.96,
         story="أكبر رابح في الأسبوعين: بيع A بعد كنس علوي وكسر بنية هابط، 4H/1H هابطان مع الاتجاه"),
    dict(tag="LOSER_instant", sym="XRPUSDT", side="LONG", grade="A", score=3,
         entry="2026-11-12 11:30", entry_px=1.0427, sl=1.0387, exit="2026-11-12 11:35",
         exit_px=1.0387, reason="STOP_BLUE", R=-1.21, pnl=-2.48,
         story="موت فوري بشمعة واحدة رغم درجة A: الدخول انكسر فور لمس خط الصندوق"),
    dict(tag="LOSER_giveback", sym="LINKUSDT", side="LONG", grade="B", score=2,
         entry="2026-11-17 21:00", entry_px=9.116, sl=9.083, exit="2026-11-18 14:45",
         exit_px=9.083, reason="EMERGENCY_STOP", R=-1.22, pnl=-1.43,
         story="عاشت ~18 ساعة وتقدمت ثم ارتدت إلى الستوب الأصلي"),
    dict(tag="LOSER_scratch_plus", sym="AVAXUSDT", side="SHORT", grade="A_PLUS", score=4,
         entry="2026-11-11 11:15", entry_px=8.69, sl=8.75, exit="2026-11-11 17:20",
         exit_px=8.71, reason="V50_FLOOR_EXEC", R=-0.46, pnl=-1.59,
         story="أعلى درجة A+ وخسرت: الدرجة العالية لا تعني متابعة"),
]


def load(sym):
    fs = [pd.read_csv(p, usecols=["Datetime", "Open", "High", "Low", "Close"])
          for p in sorted((DATA / f"{sym}_5m").glob("2026-11.csv.gz"))]
    d = pd.concat(fs)
    d["t"] = pd.to_datetime(d.Datetime, utc=True)
    return d.sort_values("t").reset_index(drop=True)


def fmt(x, px):
    return f"{x:.4g}"


def pack(tr):
    d = load(tr["sym"])
    e = pd.Timestamp(tr["entry"], tz="UTC"); x = pd.Timestamp(tr["exit"], tz="UTC")
    dsgn = 1 if tr["side"] == "LONG" else -1
    risk = abs(tr["entry_px"] - tr["sl"])
    be = tr["entry_px"] * (1 + dsgn * 0.002)
    pre = d[(d.t >= e - pd.Timedelta(hours=2)) & (d.t < e)]
    life = d[(d.t >= e) & (d.t <= x)]
    post = d[(d.t > x) & (d.t <= x + pd.Timedelta(hours=6))]
    L = [f"## {tr['tag']} — {tr['sym']} {tr['side']} (درجة {tr['grade']}، نقاط {tr['score']})",
         f"القصة: {tr['story']}",
         f"- دخول {tr['entry']} UTC @ {tr['entry_px']} | ستوب بنيوي {tr['sl']} (مسافة مخاطرة {risk:.4g}) | خط تعادل معدّل ~{be:.4g}",
         f"- خروج {tr['exit']} UTC @ {tr['exit_px']} — {tr['reason']} | النتيجة {tr['R']:+.2f}R = {tr['pnl']:+.2f}$ على $100"]
    if len(pre):
        L.append(f"- آخر ساعتين قبل الدخول: مدى {pre.Low.min():.4g} – {pre.High.max():.4g}، "
                 f"آخر شمعة قبل الدخول أغلقت {pre.Close.iloc[-1]:.4g}")
    if len(life):
        if dsgn > 0:
            imax, imin = life.High.idxmax(), life.Low.idxmin()
            L.append(f"- أفضل لحظة داخل الصفقة: {life.t[imax]} وصل {life.High.max():.4g} "
                     f"({(life.High.max()-tr['entry_px'])/risk:+.2f}R)")
            L.append(f"- أسوأ لحظة قبل الخروج: {life.t[imin]} نزل {life.Low.min():.4g} "
                     f"({(life.Low.min()-tr['entry_px'])/risk:+.2f}R)")
        else:
            imin, imax = life.Low.idxmin(), life.High.idxmax()
            L.append(f"- أفضل لحظة داخل الصفقة: {life.t[imin]} نزل {life.Low.min():.4g} "
                     f"({(tr['entry_px']-life.Low.min())/risk:+.2f}R)")
            L.append(f"- أسوأ لحظة قبل الخروج: {life.t[imax]} طلع {life.High.max():.4g} "
                     f"({(tr['entry_px']-life.High.max())/risk:+.2f}R)")
        eb = life.iloc[0]
        L.append(f"- شمعة الدخول نفسها (5m): فتح {eb.Open:.4g} أعلى {eb.High:.4g} أدنى {eb.Low:.4g} إغلاق {eb.Close:.4g}")
    if len(post):
        if dsgn > 0:
            fav = (post.High.max() - tr["entry_px"]) / risk; adv = (tr["entry_px"] - post.Low.min()) / risk
        else:
            fav = (tr["entry_px"] - post.Low.min()) / risk; adv = (post.High.max() - tr["entry_px"]) / risk
        L.append(f"- بعد الخروج بـ6 ساعات: أقصى حركة لصالحنا {fav:+.2f}R / ضدنا {adv:+.2f}R (من سعر الدخول)")
    return "\n".join(L)


if __name__ == "__main__":
    txt = ["# حزمة تدقيق مركزة — أسبوعا 2026-11-07..21 (v70_trap_skipper_turbo، $100)",
           "الأوقات UTC، فريم 5m، بيانات Binance الخام. الأسعار قابلة للمطابقة على TradingView (BINANCE سبوت/فيوتشر بفروقات سنتات).\n"]
    for tr in TRADES:
        txt.append(pack(tr)); txt.append("")
    out = HERE / "results" / "AUDIT_PACK_2WEEKS_AR.md"
    out.write_text("\n".join(txt), encoding="utf-8")
    print("\n".join(txt))
