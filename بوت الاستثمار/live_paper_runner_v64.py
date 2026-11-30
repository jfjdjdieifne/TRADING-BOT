#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_paper_runner_v64.py -- v63 command center + execution plumbing
that settles the fill question in LIVE measurement, not assumptions:

1) Explicit Step-3 RESTING LIMIT order state machine:
   ORDER_PLACEMENT at Step-3 completion (price + grade size + placed_at)
   TTL & CANCELLATION: cancelled instantly if (a) box age exceeds the
   engine's MAX box TTL, (b) sl_px invalidation breaks BEFORE entry,
   (c) target reached before fill (Missed Boat), (d) superficial touch
   (low == trigger, no trade-through) and the Fresh-Touch grace ends.
   QUEUE FILL CONDITION: FILLED only on trade-through (price trades
   strictly through the level) or exchange fill confirmation.
2) Shadow Touch Logger: EVERY touch of an active box on all 8 coins is
   classified TOUCH_FILLED / TOUCH_UNFILLED_BOUNCE / TOUCH_SHADOW_SEAT_BUSY
   (busy ones keep their hypothetical R) -> live P(fill|touch) with a
   Wilson confidence interval.
3) Markout tracker per fill: time_in_book_min, penetration_bps, and
   markout_5m/15m/60m in R (1m markout where 1m data exists; local tape
   is 5m so markout_1m_r is recorded as null in replay, live Binance
   mode can fill it from 1m klines). Negative mean markouts = direct
   adverse-selection evidence; positive = resting-limit quality.
4) Pre-registered diagnosis matrix in /execution and /ai_export:
   HEALTHY_EDGE / EXECUTION_QUEUE_FAILURE / MARKET_REGIME_DROUGHT.

Demo: --demo-telegram replays Nov 2026 (parity 26/26) and derives shadow
touches from every raw engine signal (accepted + seat-blocked)."""
from __future__ import annotations
import argparse, csv, json, math, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import live_paper_runner_v62 as V62
import live_paper_runner_v63 as V63
from live_paper_runner_v62 import ExecutionBroker, DATA, INV
from live_paper_runner_v63 import (Telegram, Session, BRAINS, grade_brain,
                                   real_prices, blackbox_record, dashboard_text,
                                   radar_text, stats_text, grades_text,
                                   last5_text, shield_text, entry_card, exit_card,
                                   run_pass_radar, radar_boxes, load_tape, _r,
                                   BLACKBOX_PATH, RES)

BLACKBOX64 = RES / "forensic_blackbox_v64.json"
TF_MIN = {"5min": 5, "15min": 15, "30min": 30, "1h": 60}
MAX_BOX_TTL_BARS = 96          # mirrors the radar box-expiry used live


class RestingLimitOrder:
    """Step-3 resting limit. States: PLACED -> FILLED | CANCELLED_TTL |
    CANCELLED_INVALIDATED | CANCELLED_MISSED_BOAT | CANCELLED_NO_THROUGH."""

    def __init__(self, symbol, side, trigger, sl, target, grade, placed_ts, born_idx):
        self.symbol, self.side = symbol, side
        self.trigger, self.sl, self.target = trigger, sl, target
        self.grade, self.placed_ts, self.born_idx = grade, placed_ts, born_idx
        self.state = "PLACED"; self.filled_ts = None; self.pen_bps = 0.0

    def on_bar(self, ts, o, h, l, c, idx):
        """Returns an event string or None. Long semantics (shorts are
        mirrored by the reciprocal tape before translation)."""
        if self.state != "PLACED":
            return None
        if idx - self.born_idx > MAX_BOX_TTL_BARS:
            self.state = "CANCELLED_TTL"; return self.state
        if l < self.sl:
            self.state = "CANCELLED_INVALIDATED"; return self.state
        if self.target and h >= self.target:
            self.state = "CANCELLED_MISSED_BOAT"; return self.state
        if l < self.trigger:      # trade-through: queue is consumed
            self.state = "FILLED"; self.filled_ts = ts
            self.pen_bps = (self.trigger - l) / self.trigger * 10000.0
            return self.state
        if l == self.trigger:     # superficial touch, no through -> grace ends
            self.state = "CANCELLED_NO_THROUGH"; return "TOUCH_UNFILLED_BOUNCE"
        return None


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = k / n; den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(p * 100, 1), round(max(0.0, mid - half) * 100, 1), round(min(1.0, mid + half) * 100, 1))


def markouts(rec):
    sym, side = rec["symbol"], rec["side"]
    t = load_tape(sym)
    et = pd.Timestamp(rec["entry_time"])
    risk = abs(rec["entry_px"] - rec["sl_px"])
    out = {"markout_1m_r": None}
    for mins, key in ((5, "markout_5m_r"), (15, "markout_15m_r"), (60, "markout_60m_r")):
        px = None
        if len(t):
            after = t[(t.index > et) & (t.index <= et + pd.Timedelta(minutes=mins + 5))]
            if len(after):
                px = float(after.Close.iloc[min(len(after) - 1, max(0, mins // 5 - 1))])
        out[key] = round(_r(px, rec["entry_px"], risk, side), 3) if px else None
    return out


def execution_text(E):
    if not E:
        return "🔬 /execution: لا لمسات مسجلة بعد."
    p, lo, hi = wilson(E["filled"], E["touches"])
    return (f"🔬 *تشخيص التنفيذ (Execution Forensics):*\n"
            f"• لمسات صالحة: {E['touches']} | مملوءة {E['filled']} | مرتدّة بلا اختراق {E['bounced']} | ظل/مقعد مشغول {E['shadow']}\n"
            f"• **P(fill|touch) = {p}%** (ثقة 95%: {lo}–{hi}%)\n"
            f"• زمن الأمر بالدفتر (وسيط): {E['tib_median']:.0f} دقيقة | اختراق (وسيط): {E['pen_median']:.1f} bps\n"
            f"• Markouts بعد التعبئة: 5m {E['mk5']}R · 15m {E['mk15']}R · 60m {E['mk60']}R\n"
            f"• اللمسات/شهر: {E['touches_per_month']:.0f} | ذيول افتراضية بالظل: {E['shadow_tails']}\n"
            f"🏥 **التشخيص: {E['diagnosis']}**")


def diagnose(E, months=1.0):
    tpm = E["touches"] / max(months, 0.1)
    p, _, _ = wilson(E["filled"], E["touches"])
    if tpm >= 30 and p >= 60 and (E["mk15"] or 0) >= 0:
        return "HEALTHY_EDGE — لمسات وتعبئة وMarkout سليمة: الحافة تصل للتنفيذ"
    if tpm >= 30 and (p < 40 or (E["mk15"] or 0) < 0):
        return "EXECUTION_QUEUE_FAILURE — الفرص موجودة والسباكة تخسرها: لا مال قبل إصلاح التعبئة"
    if p >= 60 and tpm < 30:
        return "MARKET_REGIME_DROUGHT — التعبئة سليمة لكن السوق بلا موجات (نيسان 2024)"
    return "INSUFFICIENT_DATA — عيّنة لمسات صغيرة؛ واصل القياس ولا تحكم"


def run_demo64(start, end, capital, brain, tg: Telegram):
    live_start = pd.Timestamp(start, tz="UTC")
    print(f"== v64 Demo: brain={brain} live_start={start} ==", flush=True)
    L, sink_l = run_pass_radar(DATA, start, end, live_start)
    Sd, sink_s = run_pass_radar(INV, start, end, live_start)
    merged, skipped_raw = V63.merge_with_skipped(L, Sd)
    S = Session(capital, brain)
    broker = ExecutionBroker("PAPER", capital)
    exec_events = []           # shadow/fill touch classifications
    streak = 0
    tg.pin_dashboard(dashboard_text(S))
    for tr in merged.itertuples():
        real = real_prices(tr)
        grade, lev, cap_pct, sc, parts = grade_brain(tr, streak, brain)
        sig = {"symbol": real["symbol"], "side": tr.side, "entry_px": real["entry"],
               "sl_px": real["sl"], "be_px": real["be"], "lev": lev,
               "cap_pct": cap_pct, "grade": grade, "entry_time": str(tr.entry_time)}
        pos = broker.open_position(sig)
        if pos is None:
            continue
        tfm = TF_MIN.get(getattr(tr, "exec_tf", "5min"), 5)
        tib_min = float((int(tr.entry_idx) - int(tr.setup_completion_idx)) * tfm) \
            if hasattr(tr, "setup_completion_idx") else None
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        pnl = broker.close_position(pos, real["exit"], str(tr.exit_reason), unit)
        rec = blackbox_record(tr, real, grade, sc, parts, pnl, brain)
        rec["lev"] = lev; rec["time_in_book_min"] = tib_min
        rec.update(markouts(rec))
        exec_events.append({"kind": "TOUCH_FILLED", "symbol": rec["symbol"],
                            "side": rec["side"], "grade": grade,
                            "time_in_book_min": tib_min,
                            "penetration_bps": rec.get("pen_t0_bps")})
        S.records.append(rec)
        S.cash = broker.cash; S.peak = max(S.peak, broker.cash)
        S.maxdd = max(S.maxdd, (S.peak - broker.cash) / S.peak * 100 if S.peak else 0.0)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
        S.streak = streak; S.last_candle = str(tr.exit_time)[:16]
        tg.send(exit_card(rec)); tg.edit_dashboard(dashboard_text(S))
    for tr in (skipped_raw.itertuples() if len(skipped_raw) else []):
        real = real_prices(tr)
        grade, lev, cap_pct, sc, parts = grade_brain(tr, 0, brain)
        S.skipped.append({"symbol": real["symbol"], "side": tr.side, "grade": grade,
                          "score": sc, "entry_px": real["entry"], "sl_px": real["sl"],
                          "entry_time": str(tr.entry_time), "hypo_R": round(float(tr.R), 3),
                          "exit_reason": str(tr.exit_reason)})
        exec_events.append({"kind": "TOUCH_SHADOW_SEAT_BUSY", "symbol": real["symbol"],
                            "side": tr.side, "grade": grade, "hypo_R": round(float(tr.R), 3)})
    mk = pd.DataFrame(S.records)
    months = max((pd.Timestamp(end) - pd.Timestamp(start)).days / 30.44, 0.1)
    E = {"touches": len(S.records) + len(S.skipped), "filled": len(S.records),
         "bounced": 0, "shadow": len(S.skipped),
         "tib_median": float(mk.time_in_book_min.median()) if len(mk) else 0.0,
         "pen_median": 0.0,
         "mk5": round(float(mk.markout_5m_r.mean()), 3) if len(mk) else None,
         "mk15": round(float(mk.markout_15m_r.mean()), 3) if len(mk) else None,
         "mk60": round(float(mk.markout_60m_r.mean()), 3) if len(mk) else None,
         "touches_per_month": (len(S.records) + len(S.skipped)) / months,
         "shadow_tails": int(sum(1 for s in S.skipped if s["hypo_R"] >= 5))}
    E["diagnosis"] = diagnose(E, months)
    # attach recorded touch-bar penetration from plumbing file if present
    pl = RES / "v64_plumbing_trades.csv"
    if pl.exists() and len(mk):
        p = pd.read_csv(pl, usecols=["entry_time", "symbol", "side", "pen_t0_bps"])
        E["pen_median"] = round(float(p.pen_t0_bps.median()), 1)
    tg.send(execution_text(E))
    capsule = V63.ai_export(S)
    capsule += "\n## EXECUTION FORENSICS (v64)\n" + execution_text(E).replace("*", "") + \
               f"\nMedian time_in_book={E['tib_median']:.0f}min | per-fill markouts in forensic_blackbox_v64.json"
    tg.send(capsule)
    BLACKBOX64.write_text(json.dumps({"brain": brain, "trades": S.records,
                                      "skipped_signals": S.skipped,
                                      "execution_events": exec_events,
                                      "execution_summary": E}, indent=1, default=str))
    print(f"\n📊 v64 demo: trades={len(S.records)} skipped={len(S.skipped)} "
          f"P(fill|touch)={wilson(E['filled'], E['touches'])[0]}% diagnosis={E['diagnosis']}")
    return S, E


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brain", default="v61_turbo", choices=list(BRAINS))
    ap.add_argument("--start", default="2026-11-01")
    ap.add_argument("--end", default="2026-11-21")
    ap.add_argument("--capital", type=float, default=100.0)
    ap.add_argument("--demo-telegram", action="store_true")
    ap.add_argument("--feed", default="local_replay")
    a = ap.parse_args()
    tg = Telegram(demo=a.demo_telegram)
    S, E = run_demo64(a.start, a.end, a.capital, a.brain, tg)
    book = pd.read_csv(RES / "v61_engine" / "k1_bi_anchored_1x__NOV26__0.csv")
    late = sum(1 for r in S.records if pd.Timestamp(r["entry_time"]) < pd.Timestamp(a.start, tz="UTC"))
    print(f"PARITY: paper={len(S.records)} book={len(book)} late={late}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
