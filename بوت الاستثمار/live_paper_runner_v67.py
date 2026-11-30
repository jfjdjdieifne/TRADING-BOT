#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_paper_runner_v67.py -- v64 execution plumbing + v67 Shredder
sizing brains + Weekly Vault Tracker (Telegram /vault).

Brains (sizing only, Zero Butterfly -- entries/exits identical):
  --brain v67_beast_shielded (DEFAULT: beast leverage, but while
      dd_from_peak > 5% all leverages/risk caps are cut 35% until the
      active peak is recovered; 43m: DD 15.0%, weekly40 wealth > turbo)
  --brain v67_shredder       (clean streak0: 2.2/3.0/3.8/4.5x; DD ~18%)
  --brain v67_beast          (clean streak0: 2.5/3.3/4.2/5.0x; DD ~20%)
  --brain v61_turbo          (champion reference, DD 13.2%)

DEFENSE RULE (all v67 brains): the moment real_loss_streak >= 1 the
trade is sized C_DEFENSE 1.0x / 1.0% cap until a non-loss resets it.
FORENSIC CAVEAT (lab_v67_shredder anatomy): clean score==0 slice is
PF 0.973 (losing) and clean 0.20<=risk<0.30 is PF 1.158 -- the shredder
leverages them anyway BY OWNER SPEC; paper-monitor those slices.

Weekly Vault Tracker: tracks ISO weeks (Mon-Sun UTC) of the ACTIVE
balance; at each week rollover, if cash > week-start balance it tells
the owner exactly how much to sweep to the Pocket Vault (default
40/60) and how much stays compounding. /vault shows the live state.

Demo: --demo-telegram replays Nov 2026 (parity 26/26 expected).
PAPER ONLY (live double-lock inherited from v62 broker)."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import live_paper_runner_v63 as V63
import live_paper_runner_v64 as V64
from live_paper_runner_v62 import ExecutionBroker, DATA, INV
from live_paper_runner_v63 import (Telegram, Session, real_prices, blackbox_record,
                                   dashboard_text, entry_card, exit_card,
                                   run_pass_radar, load_tape, _r, RES)

BLACKBOX67 = RES / "forensic_blackbox_v67.json"

BRAINS67 = {
    "v67_shredder": {"label": "v67_shredder (فرّامة متوازنة 2.2/3.0/3.8/4.5x)",
                     "caps": {"DEF": (1.0, 0.010), "BASE": (2.2, 0.022), "B": (3.0, 0.026),
                              "A": (3.8, 0.030), "A+": (4.5, 0.033)}},
    "v67_beast": {"label": "v67_beast (فرّامة قصوى 2.5/3.3/4.2/5.0x)",
                  "caps": {"DEF": (1.0, 0.010), "BASE": (2.5, 0.025), "B": (3.3, 0.028),
                           "A": (4.2, 0.032), "A+": (5.0, 0.035)}},
    "v67_beast_shielded": {"label": "v67_beast_shielded (وحش + فرامل قمة 5%/−35%)",
                           "caps": {"DEF": (1.0, 0.010), "BASE": (2.5, 0.025), "B": (3.3, 0.028),
                                    "A": (4.2, 0.032), "A+": (5.0, 0.035)}},
}
V63.BRAINS.update(BRAINS67)          # dashboard/labels/choices see v67
BRAKE = {"on": False}                # shielded-brake live state


def grade67(tr, streak, brain):
    """(grade, lev, cap_pct, score, parts) -- v67 brains + fallback v63."""
    parts = V63.score_parts(tr); sc = sum(1 for _, ok in parts if ok)
    if brain not in BRAINS67:
        return V63.grade_brain(tr, streak, brain)
    caps = BRAINS67[brain]["caps"]
    if streak >= 1:
        g = "DEF"
    elif sc <= 1:
        g = "BASE"
    elif sc == 2:
        g = "B"
    elif sc == 3:
        g = "A"
    else:
        g = "A+"
    lev, cap = caps[g]
    if brain == "v67_beast_shielded" and BRAKE["on"]:
        lev, cap = round(lev * 0.65, 3), round(cap * 0.65, 5)
    return g, lev, cap, sc, parts


V64.grade_brain = grade67            # make v64 helpers grade with v67 too


class WeeklyVaultTracker:
    """ISO-week (Mon-Sun UTC) high-water vault accountant."""

    def __init__(self, capital0, sweep_frac=0.40):
        self.cap0 = float(capital0); self.frac = float(sweep_frac)
        self.week = None; self.week_start = float(capital0)
        self.pocket = 0.0; self.last_instruction = "—"
        self.history = []

    def on_balance(self, ts, cash):
        wk = pd.Timestamp(ts).strftime("%G-W%V")
        if self.week is None:
            self.week, self.week_start = wk, cash
            return None
        if wk == self.week:
            return None
        # rollover: settle the finished week
        profit = cash - self.week_start
        sweep = self.frac * profit if profit > 0 else 0.0
        self.pocket += sweep
        rec = {"week": self.week, "start": round(self.week_start, 2),
               "end_pre_sweep": round(cash, 2), "profit": round(profit, 2),
               "sweep_to_pocket": round(sweep, 2), "keep_active": round(cash - sweep, 2)}
        self.history.append(rec)
        self.last_instruction = (
            f"اسحب {sweep:.2f}$ لجيب الخزنة وأبقِ {cash - sweep:.2f}$ نشطاً"
            if sweep > 0 else "أسبوع غير رابح: لا سحب — كل الكاش يبقى نشطاً")
        self.week, self.week_start = wk, cash - sweep
        return rec


def vault_text(tracker: WeeklyVaultTracker, S: Session):
    h = tracker.history[-4:]
    lines = [f"🏦 *Weekly Vault Tracker — {BRAINS67.get(S.brain, V63.BRAINS[S.brain])['label']}*",
             f"• الأسبوع الحالي {tracker.week}: بدأ بـ {tracker.week_start:.2f}$ | الكاش الآن {S.cash:.2f}$",
             f"• إجمالي جيب الخزنة المحسوب حتى الآن: {tracker.pocket:.2f}$ (قاعدة سحب {tracker.frac:.0%} من ربح الأسبوع الرابح)",
             f"• آخر تعليمات: {tracker.last_instruction}"]
    for r in h:
        lines.append(f"• {r['week']}: {r['start']:.2f} → {r['end_pre_sweep']:.2f} "
                     f"(ربح {r['profit']:+.2f}) | للجيب {r['sweep_to_pocket']:.2f} | يبقى {r['keep_active']:.2f}")
    lines.append("⚠️ تعليمات حسابية للسحب اليدوي/المجدول — الورقي لا يسحب مالاً حقيقياً.")
    return "\n".join(lines)


def dashboard67(S: Session, tracker: WeeklyVaultTracker):
    return (dashboard_text(S)
            + f"\n🏦 الخزنة: جيب {tracker.pocket:.2f}$ | أسبوع {tracker.week} بدأ {tracker.week_start:.2f}$ | {tracker.last_instruction}")


def run_demo67(start, end, capital, brain, tg: Telegram, sweep_frac=0.40):
    live_start = pd.Timestamp(start, tz="UTC")
    print(f"== v67 Demo: brain={brain} live_start={start} ==", flush=True)
    L, _sl = run_pass_radar(DATA, start, end, live_start)
    Sd, _ss = run_pass_radar(INV, start, end, live_start)
    merged, skipped_raw = V63.merge_with_skipped(L, Sd)
    S = Session(capital, brain)
    tracker = WeeklyVaultTracker(capital, sweep_frac)
    broker = ExecutionBroker("PAPER", capital)
    streak = 0
    tg.pin_dashboard(dashboard67(S, tracker))
    for tr in merged.itertuples():
        # shielded brake state from broker balance vs its peak
        peak = max(getattr(broker, "_peak", capital), broker.cash)
        broker._peak = peak
        BRAKE["on"] = (brain == "v67_beast_shielded"
                       and (peak - broker.cash) / peak > 0.05)
        real = real_prices(tr)
        grade, lev, cap_pct, sc, parts = grade67(tr, streak, brain)
        sig = {"symbol": real["symbol"], "side": tr.side, "entry_px": real["entry"],
               "sl_px": real["sl"], "be_px": real["be"], "lev": lev,
               "cap_pct": cap_pct, "grade": grade, "entry_time": str(tr.entry_time)}
        pos = broker.open_position(sig)
        if pos is None:
            continue
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        pnl = broker.close_position(pos, real["exit"], str(tr.exit_reason), unit)
        rec = blackbox_record(tr, real, grade, sc, parts, pnl, brain)
        rec["lev"] = lev; rec["brake_on"] = bool(BRAKE["on"])
        S.records.append(rec)
        S.cash = broker.cash; S.peak = max(S.peak, broker.cash)
        S.maxdd = max(S.maxdd, (S.peak - broker.cash) / S.peak * 100 if S.peak else 0.0)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
        S.streak = streak; S.last_candle = str(tr.exit_time)[:16]
        settled = tracker.on_balance(tr.exit_time, broker.cash)
        if settled:
            tg.send(f"🏦 *تسوية أسبوع {settled['week']}:* {tracker.last_instruction}")
        tg.send(exit_card(rec)); tg.edit_dashboard(dashboard67(S, tracker))
    for tr in (skipped_raw.itertuples() if len(skipped_raw) else []):
        real = real_prices(tr)
        grade, lev, cap_pct, sc, parts = grade67(tr, 0, brain)
        S.skipped.append({"symbol": real["symbol"], "side": tr.side, "grade": grade,
                          "score": sc, "entry_px": real["entry"], "sl_px": real["sl"],
                          "entry_time": str(tr.entry_time), "hypo_R": round(float(tr.R), 3),
                          "exit_reason": str(tr.exit_reason)})
    tg.send(vault_text(tracker, S))
    capsule = V63.ai_export(S) + "\n## WEEKLY VAULT (v67)\n" + vault_text(tracker, S).replace("*", "")
    tg.send(capsule)
    BLACKBOX67.write_text(json.dumps({"brain": brain, "trades": S.records,
                                      "skipped_signals": S.skipped,
                                      "vault_history": tracker.history,
                                      "vault_pocket": tracker.pocket}, indent=1, default=str))
    print(f"\n📊 v67 demo: trades={len(S.records)} skipped={len(S.skipped)} "
          f"cash={S.cash:.2f} vault_pocket={tracker.pocket:.2f}")
    return S, tracker


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brain", default="v67_beast_shielded", choices=list(V63.BRAINS))
    ap.add_argument("--start", default="2026-11-01")
    ap.add_argument("--end", default="2026-11-21")
    ap.add_argument("--capital", type=float, default=100.0)
    ap.add_argument("--vault-frac", type=float, default=0.40)
    ap.add_argument("--demo-telegram", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--poll-seconds", type=int, default=300)
    ap.add_argument("--feed", default="local_replay")
    a = ap.parse_args()
    tg = Telegram(demo=a.demo_telegram)
    if a.feed == "binance_live" and not a.demo_telegram:
        # 24/7 paper heartbeat (same scope as v63 live loop): silent
        # dashboard + interactive commands incl. the new /vault.
        import time as _time
        S = Session(a.capital, a.brain); tracker = WeeklyVaultTracker(a.capital, a.vault_frac)
        cmds = dict(V63.COMMANDS); cmds["vault"] = lambda s: vault_text(tracker, s)
        tg.pin_dashboard(dashboard67(S, tracker))
        print(f"📡 LIVE PAPER v67 ({V63.BRAINS[a.brain]['label']}): داشبورد + /vault نشط.", flush=True)
        while True:
            tracker.on_balance(pd.Timestamp.now(tz="UTC"), S.cash)
            tg.edit_dashboard(dashboard67(S, tracker))
            tg.poll_commands(lambda c: cmds.get(c, lambda s: "❓ أمر غير معروف")(S))
            if a.once:
                return 0
            _time.sleep(a.poll_seconds)
    S, tracker = run_demo67(a.start, a.end, a.capital, a.brain, tg, a.vault_frac)
    book = pd.read_csv(RES / "v61_engine" / "k1_bi_anchored_1x__NOV26__0.csv")
    late = sum(1 for r in S.records if pd.Timestamp(r["entry_time"]) < pd.Timestamp(a.start, tz="UTC"))
    print(f"PARITY: paper={len(S.records)} book={len(book)} late={late}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
