#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_paper_runner_v71.py -- v70 runner + v71_sniper_shield (sniper_turbo full 1.0x execution + A1 wide anti-roundtrip shield; canonical streak isolation)
+ Weekly Vault Tracker (/vault inherited).

Brains (sizing only, Zero Butterfly):
  --brain v70_trap_skipper_turbo (DEFAULT: trap-skipper turbo --
      ZERO_TRAP/STOP_HUNT_TRAP at 0.0x shadow, full turbo sizes else;
      43m Executed WR 52.8%, weekly40 wealth highest of the family)
  --brain v68_sniper_turbo    (NOISE 1x | B 2.8x | A 4.5x | A+ 5.0x)
  --brain v68_sniper          (B 2.5x, score2&streak>=1 -> 1.5x; A 4.0x)
  --brain v67_beast / v67_shredder / v61_turbo (references via v67)

SNIPER RULE (entry-time structure only, streak never demotes elite):
  NOISE 1.0x/1.0% if score==0 OR risk_pct<0.30 (any streak);
  wide score1-2 -> B; wide score3 -> A; wide score>=4 -> A+.
FORENSIC CAVEATS (lab_v68_sniper crosstab): wide score1/streak1 cell
PF 0.54 (losing, n=43) is still leveraged by spec -- monitor it paper;
wide score2/streak>=2 PF 0.37 motivated the sniper 1.5x demotion.
Demo: --demo-telegram replays Nov 2026 (parity 26/26). PAPER ONLY."""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import live_paper_runner_v63 as V63
import live_paper_runner_v67 as V67
from live_paper_runner_v62 import ExecutionBroker, DATA, INV
from live_paper_runner_v63 import (Telegram, Session, real_prices, blackbox_record,
                                   dashboard_text, exit_card, run_pass_radar, RES)
from live_paper_runner_v67 import WeeklyVaultTracker, vault_text, dashboard67

BLACKBOX68 = RES / "forensic_blackbox_v71.json"
BRAINS68 = {
    "v68_sniper": {"label": "v68_sniper (مرجع)", "caps": {"NOISE": (1.0, 0.010), "B": (2.5, 0.024), "B15": (1.5, 0.018), "A": (4.0, 0.032), "A+": (4.5, 0.035)}},
    "v68_sniper_turbo": {"label": "v68_sniper_turbo (مرجع)", "caps": {"NOISE": (1.0, 0.010), "B": (2.8, 0.026), "A": (4.5, 0.034), "A+": (5.0, 0.035)}},
    "v68_sniper_shielded": {"label": "v68_sniper_shielded (مرجع)", "caps": {"NOISE": (1.0, 0.010), "B": (2.8, 0.026), "A": (4.5, 0.034), "A+": (5.0, 0.035)}},
}
BRAINS69 = {
    "v69_sniper": {"label": "v69_sniper (قانون رتيب 0.75/1/2.2/2.5/4.0/4.5x)",
                   "caps": {"ZERO": (0.75, 0.0075), "NOISE": (1.0, 0.010), "POST_STOP_WEAK": (1.0, 0.010), "COIL_SNIPER": (2.2, 0.020), "B": (2.5, 0.024), "A": (4.0, 0.032), "A_PLUS": (4.5, 0.035)}},
    "v69_sniper_turbo": {"label": "v69_sniper_turbo (هجومي)",
                         "caps": {"ZERO": (0.75, 0.0075), "NOISE": (1.0, 0.010), "POST_STOP_WEAK": (1.0, 0.010), "COIL_SNIPER": (2.5, 0.022), "B": (2.8, 0.026), "A": (4.5, 0.034), "A_PLUS": (5.0, 0.035)}},
    "v69_sniper_shielded": {"label": "v69_sniper_shielded (مدرع متدرج 4%/8%)",
                            "caps": {"ZERO": (0.75, 0.0075), "NOISE": (1.0, 0.010), "POST_STOP_WEAK": (1.0, 0.010), "COIL_SNIPER": (2.5, 0.022), "B": (2.8, 0.026), "A": (4.5, 0.034), "A_PLUS": (5.0, 0.035)}},
    "v69_shadow_sniper": {"label": "v69_shadow_sniper (ظل: ZERO/PSW عند 0.0x)",
                          "caps": {"ZERO": (0.75, 0.0075), "NOISE": (1.0, 0.010), "POST_STOP_WEAK": (1.0, 0.010), "COIL_SNIPER": (2.5, 0.022), "B": (2.8, 0.026), "A": (4.5, 0.034), "A_PLUS": (5.0, 0.035)}},
}
CAPS70L = {"ZERO_TRAP": (1.0, 0.010), "STOP_HUNT_TRAP": (1.0, 0.010), "NARROW_BASE": (1.0, 0.010),
           "CAUTIOUS_B": (1.6, 0.018), "COIL_SNIPER": (2.5, 0.022), "B": (2.8, 0.026),
           "SPRING_SNIPER": (2.8, 0.026), "A": (4.5, 0.034), "A_PLUS": (5.0, 0.035)}
CAPS70S = dict(CAPS70L, CAUTIOUS_B=(1.5, 0.018), COIL_SNIPER=(2.2, 0.020), B=(2.5, 0.024),
               SPRING_SNIPER=(2.5, 0.024), A=(4.0, 0.032), A_PLUS=(4.5, 0.035))
BRAINS70 = {
    "v70_sniper": {"label": "v70_sniper (قانون سببي قياسي)", "caps": CAPS70S},
    "v70_sniper_turbo": {"label": "v70_sniper_turbo (هجومي)", "caps": CAPS70L},
    "v70_smart_shielded": {"label": "v70_smart_shielded (درع انتقائي)", "caps": CAPS70L},
    "v70_trap_skipper_turbo": {"label": "v70_trap_skipper_turbo (تخطي فخاخ هجومي)", "caps": CAPS70L},
    "v70_trap_skipper_shielded": {"label": "v70_trap_skipper_shielded (تخطي + درع انتقائي)", "caps": CAPS70L},
}
ELITE70 = {"COIL_SNIPER", "SPRING_SNIPER", "A", "A_PLUS"}
BRAINS71 = {
    "v71_sniper_shield": {"label": "v71_sniper_shield (بطل v71: sniper_turbo كامل 1.0x + درع A1 واسع)", "caps": CAPS70L},
    "v71_skipper_shield": {"label": "v71_skipper_shield (بديل: تخطي فخاخ + درع A1)", "caps": CAPS70L},
}
V63.BRAINS.update(BRAINS71)
SKIP70 = {"ZERO_TRAP", "STOP_HUNT_TRAP"}
DD70 = {"dd": 0.0}
V63.BRAINS.update(BRAINS70)
V63.BRAINS.update(BRAINS68); V63.BRAINS.update(BRAINS69)
BRAKE = {"on": False}


def classify_v69(risk_pct, score, streak):
    if score <= 0: return "ZERO"
    if streak == 0:
        if risk_pct < 0.30: return "NOISE"
        return "B" if score in (1,2) else ("A" if score == 3 else "A_PLUS")
    if risk_pct >= 0.30:
        return "POST_STOP_WEAK" if score <= 2 else ("A" if score == 3 else "A_PLUS")
    return "NOISE" if score == 1 else "COIL_SNIPER"


BRAKE69 = {"mult": 1.0, "frozen": False}
def classify_v70(risk_pct, score, streak):
    if score <= 0: return "ZERO_TRAP"
    if risk_pct < 0.30:
        if streak == 0: return "NARROW_BASE" if score == 1 else "STOP_HUNT_TRAP"
        return "NARROW_BASE" if score == 1 else "COIL_SNIPER"
    if score == 3: return "A"
    if score >= 4: return "A_PLUS"
    if score == 1: return "B" if streak == 0 else ("STOP_HUNT_TRAP" if streak == 1 else "SPRING_SNIPER")
    return "B" if streak == 0 else ("CAUTIOUS_B" if streak == 1 else "STOP_HUNT_TRAP")


def ratchet_a1(tr, real):
    """Wide anti-roundtrip shield: MFE>=3R -> floor +0.25R; MFE>=8R -> +1.5R.
    MFE known at 5m bar close; floor live from the NEXT bar. Returns
    (new_R, floor_px) or (None, None) if the shield never fires."""
    import gzip as _gz
    sym = real["symbol"]; dsgn = 1 if tr.side == "LONG" else -1
    e, s = float(real["entry"]), float(real["sl"])
    risk = abs(e - s)
    if risk <= 0: return None, None
    months = sorted({str(tr.entry_time)[:7], str(tr.exit_time)[:7]})
    frames = []
    for ym in months:
        f = DATA / f"{sym}_5m" / f"{ym}.csv.gz"
        if f.exists(): frames.append(pd.read_csv(f, usecols=["Datetime", "High", "Low"]))
    if not frames: return None, None
    d = pd.concat(frames); d["t"] = pd.to_datetime(d.Datetime, utc=True)
    d = d[(d.t >= tr.entry_time) & (d.t <= tr.exit_time)].sort_values("t")
    mfe = 0.0; floor_R = None
    for r in d.itertuples():
        if floor_R is not None:
            fpx = e + dsgn * floor_R * risk
            if (dsgn > 0 and r.Low <= fpx) or (dsgn < 0 and r.High >= fpx):
                return floor_R, fpx
        fav = ((r.High - e) if dsgn > 0 else (e - r.Low)) / risk
        mfe = max(mfe, fav)
        nf = 1.5 if mfe >= 8 else (0.25 if mfe >= 3 else None)
        if nf is not None and (floor_R is None or nf > floor_R): floor_R = nf
    return None, None


def grade68(tr, streak, brain):
    parts = V63.score_parts(tr); sc = sum(1 for _, ok in parts if ok)
    if brain in BRAINS71:
        g = classify_v70(float(tr.risk_pct), sc, streak)
        lev, cap = BRAINS71[brain]["caps"][g]
        return g, lev, cap, sc, parts
    if brain in BRAINS70:
        g = classify_v70(float(tr.risk_pct), sc, streak)
        lev, cap = BRAINS70[brain]["caps"][g]
        if brain in ("v70_smart_shielded", "v70_trap_skipper_shielded"):
            dd = DD70["dd"]; elite = g in ELITE70
            if dd >= 0.075:
                lev, cap = (lev * 0.65, cap * 0.65) if elite else (max(lev * 0.50, 1.0), max(cap * 0.50, 0.010))
            elif dd >= 0.04:
                lev, cap = (lev * 0.90, cap * 0.90) if elite else (max(lev * 0.65, 1.0), max(cap * 0.65, 0.010))
            lev, cap = round(lev, 3), round(cap, 5)
        return g, lev, cap, sc, parts
    if brain in BRAINS69:
        g = classify_v69(float(tr.risk_pct), sc, streak)
        lev, cap = BRAINS69[brain]["caps"][g]
        if brain in ("v69_sniper_shielded", "v69_shadow_sniper"):
            if BRAKE69["frozen"] and g in ("ZERO", "POST_STOP_WEAK"):
                lev, cap = 0.5, 0.005
            else:
                lev, cap = round(lev * BRAKE69["mult"], 3), round(cap * BRAKE69["mult"], 5)
        return g, lev, cap, sc, parts
    if brain not in BRAINS68:
        return V67.grade67(tr, streak, brain)
    caps = BRAINS68[brain]["caps"]
    if sc == 0 or float(tr.risk_pct) < 0.30:
        g = "NOISE"
    elif sc in (1, 2):
        g = "B15" if (brain == "v68_sniper" and sc == 2 and streak >= 1) else "B"
    elif sc == 3:
        g = "A"
    else:
        g = "A+"
    lev, cap = caps[g]
    if brain == "v68_sniper_shielded" and BRAKE["on"]:
        lev, cap = round(lev * 0.65, 3), round(cap * 0.65, 5)
    return g, lev, cap, sc, parts


def run_demo70(start, end, capital, brain, tg, sweep_frac=0.40):
    live_start = pd.Timestamp(start, tz="UTC")
    print(f"== v70 Demo: brain={brain} live_start={start} ==", flush=True)
    L, _a = run_pass_radar(DATA, start, end, live_start)
    Sd, _b = run_pass_radar(INV, start, end, live_start)
    merged, skipped_raw = V63.merge_with_skipped(L, Sd)
    S = Session(capital, brain); tracker = WeeklyVaultTracker(capital, sweep_frac)
    broker = ExecutionBroker("PAPER", capital); streak = 0
    tg.pin_dashboard(dashboard67(S, tracker))
    for tr in merged.itertuples():
        peak = max(getattr(broker, "_peak", capital), broker.cash); broker._peak = peak
        BRAKE["on"] = (brain == "v68_sniper_shielded" and (peak - broker.cash) / peak > 0.05)
        dd69 = (peak - broker.cash) / peak if peak > 0 else 0.0
        if dd69 >= 0.08: BRAKE69["frozen"] = True
        elif dd69 < 0.04: BRAKE69["frozen"] = False
        BRAKE69["mult"] = 0.50 if dd69 >= 0.08 else (0.70 if dd69 >= 0.04 else 1.0)
        DD70["dd"] = dd69
        real = real_prices(tr)
        grade, lev, cap_pct, sc, parts = grade68(tr, streak, brain)
        sig = {"symbol": real["symbol"], "side": tr.side, "entry_px": real["entry"],
               "sl_px": real["sl"], "be_px": real["be"], "lev": lev, "cap_pct": cap_pct,
               "grade": grade, "entry_time": str(tr.entry_time)}
        if (brain == "v69_shadow_sniper" and grade in ("ZERO", "POST_STOP_WEAK")) or (brain in ("v70_trap_skipper_turbo", "v70_trap_skipper_shielded", "v71_skipper_shield") and grade in SKIP70):
            rec = blackbox_record(tr, real, grade, sc, parts, 0.0, brain)
            rec["lev"] = 0.0; rec["shadow"] = True
            S.records.append(rec)
            streak = streak + 1 if float(tr.R) <= -0.50 else 0; S.streak = streak
            continue
        pos = broker.open_position(sig)
        if pos is None:
            continue
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        pnl = broker.close_position(pos, real["exit"], str(tr.exit_reason), unit)
        a1_R = a1_px = None
        if brain in BRAINS71:
            a1_R, a1_px = ratchet_a1(tr, real)
            if a1_R is not None and abs(float(tr.R)) > 0.05:
                pnl_new = pnl * a1_R / float(tr.R)
                broker.cash += pnl_new - pnl; pnl = pnl_new
                real = dict(real, exit=a1_px)
        rec = blackbox_record(tr, real, grade, sc, parts, pnl, brain)
        if a1_R is not None:
            rec["a1_fired"] = True; rec["R_a1"] = a1_R; rec["exit_reason"] = "A1_SHIELD"
        rec["lev"] = lev; rec["brake_on"] = bool(BRAKE["on"])
        S.records.append(rec); S.cash = broker.cash
        S.peak = max(S.peak, broker.cash)
        S.maxdd = max(S.maxdd, (S.peak - broker.cash) / S.peak * 100 if S.peak else 0.0)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
        S.streak = streak; S.last_candle = str(tr.exit_time)[:16]
        if tracker.on_balance(tr.exit_time, broker.cash):
            tg.send(f"🏦 *تسوية أسبوع:* {tracker.last_instruction}")
        tg.send(exit_card(rec)); tg.edit_dashboard(dashboard67(S, tracker))
    for tr in (skipped_raw.itertuples() if len(skipped_raw) else []):
        real = real_prices(tr); grade, lev, cap_pct, sc, parts = grade68(tr, 0, brain)
        S.skipped.append({"symbol": real["symbol"], "side": tr.side, "grade": grade, "score": sc,
                          "entry_px": real["entry"], "sl_px": real["sl"],
                          "entry_time": str(tr.entry_time), "hypo_R": round(float(tr.R), 3),
                          "exit_reason": str(tr.exit_reason)})
    tg.send(vault_text(tracker, S))
    tg.send(V63.ai_export(S) + "\n## WEEKLY VAULT (v70)\n" + vault_text(tracker, S).replace("*", ""))
    BLACKBOX68.write_text(json.dumps({"brain": brain, "trades": S.records,
                                      "skipped_signals": S.skipped, "vault_history": tracker.history,
                                      "vault_pocket": tracker.pocket}, indent=1, default=str))
    print(f"\n📊 v70 demo: trades={len(S.records)} skipped={len(S.skipped)} cash={S.cash:.2f} vault={tracker.pocket:.2f}")
    return S, tracker


# ------------------------------------------------- Telegram UX v70 (buttons-first)
KEYBOARD70 = {"inline_keyboard": [
    [{"text": "📊 الحالة الآن", "callback_data": "status"},
     {"text": "🎯 الرادار", "callback_data": "radar"}],
    [{"text": "🏆 الإحصائيات", "callback_data": "stats"},
     {"text": "💎 الدرجات", "callback_data": "grades"}],
    [{"text": "🔍 آخر 5 صفقات", "callback_data": "last5"},
     {"text": "🛡️ حالة الدرع", "callback_data": "shield"}],
    [{"text": "🏦 الخزنة الأسبوعية", "callback_data": "vault"},
     {"text": "🧠 تصدير للذكاء", "callback_data": "ai_export"}],
    [{"text": "❓ مساعدة — شو فيني أعمل؟", "callback_data": "help"}]]}

HELP70 = ("🤖 *مركز التحكم — بوت التداول الورقي v70*\n"
          "لا حاجة لكتابة أي أمر: كل شيء بالكبسات أسفل أي رسالة.\n\n"
          "📊 *الحالة الآن* — الرصيد، الصفقات المفتوحة، الربح الحالي\n"
          "🎯 *الرادار* — إشارات قيد التكوّن (مطاردة حية للفرص)\n"
          "🏆 *الإحصائيات* — نسبة النجاح و PF وأداء الفترة كاملة\n"
          "💎 *الدرجات* — توزيع الصفقات حسب فئات القنّاص\n"
          "🔍 *آخر 5 صفقات* — تفاصيل آخر الصفقات المنفذة والظلية\n"
          "🛡️ *حالة الدرع* — الفرامل وسلسلة الخسائر الآن\n"
          "🏦 *الخزنة الأسبوعية* — الجيب المقسوم وما سُحب منه\n"
          "🧠 *تصدير للذكاء* — كبسولة جنائية كاملة للتحليل\n\n"
          "أو اكتب /start لعرض هذه القائمة من جديد.")

MENU70 = [{"command": "start", "description": "🏠 القائمة الرئيسية والمساعدة"},
          {"command": "status", "description": "📊 الحالة الآن: رصيد وصفقات مفتوحة"},
          {"command": "radar", "description": "🎯 الرادار: إشارات قيد التكوّن"},
          {"command": "stats", "description": "🏆 الإحصائيات: نجاح و PF"},
          {"command": "grades", "description": "💎 الدرجات: توزيع فئات القنّاص"},
          {"command": "last5", "description": "🔍 آخر 5 صفقات منفذة"},
          {"command": "shield", "description": "🛡️ حالة الدرع والفرامل"},
          {"command": "vault", "description": "🏦 الخزنة الأسبوعية والجيب"},
          {"command": "ai_export", "description": "🧠 تصدير جنائي للذكاء الاصطناعي"},
          {"command": "help", "description": "❓ مساعدة: شرح كل كبسة"}]


class Telegram70(V63.Telegram):
    """v63 Telegram + لوحة كبسات منظمة ثابتة على الداشبورد + قائمة أوامر رسمية."""

    def send(self, text, keyboard=True):
        p = {"chat_id": self.chat or "demo", "text": text, "parse_mode": "Markdown"}
        if keyboard: p["reply_markup"] = KEYBOARD70
        return self._call("sendMessage", p)

    def edit_dashboard(self, text):
        if not self.dashboard_message_id: return self.pin_dashboard(text)
        return self._call("editMessageText",
                          {"chat_id": self.chat or "demo",
                           "message_id": self.dashboard_message_id,
                           "text": text, "parse_mode": "Markdown",
                           "reply_markup": KEYBOARD70})

    def register_commands(self):
        if self.enabled: self._call("setMyCommands", {"commands": MENU70})

    def poll_commands(self, handler):
        if not self.enabled: return
        r = self._call("getUpdates", {"offset": self._offset, "timeout": 1})
        for upd in (r or {}).get("result", []) or []:
            self._offset = upd["update_id"] + 1
            msg = upd.get("message") or {}
            cq = upd.get("callback_query") or {}
            if cq.get("id"):
                self._call("answerCallbackQuery", {"callback_query_id": cq["id"]})
            text = msg.get("text") or (cq.get("data") or "")
            if text:
                cmd = text.strip().split()[0].lstrip("/").split("@")[0].lower()
                reply = handler(cmd)
                if reply: self.send(reply)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brain", default="v71_sniper_shield", choices=list(V63.BRAINS))
    ap.add_argument("--start", default="2026-11-01"); ap.add_argument("--end", default="2026-11-21")
    ap.add_argument("--capital", type=float, default=100.0)
    ap.add_argument("--vault-frac", type=float, default=0.40)
    ap.add_argument("--demo-telegram", action="store_true")
    ap.add_argument("--once", action="store_true"); ap.add_argument("--poll-seconds", type=int, default=300)
    ap.add_argument("--feed", default="local_replay")
    a = ap.parse_args()
    tg = Telegram70(demo=a.demo_telegram); tg.register_commands()
    if a.feed == "binance_live" and not a.demo_telegram:
        S = Session(a.capital, a.brain); tracker = WeeklyVaultTracker(a.capital, a.vault_frac)
        cmds = dict(V63.COMMANDS); cmds["vault"] = lambda s: vault_text(tracker, s)
        cmds["help"] = cmds["start"] = lambda s: HELP70
        tg.pin_dashboard(dashboard67(S, tracker))
        print(f"📡 LIVE PAPER v70 ({V63.BRAINS[a.brain]['label']}): داشبورد + /vault نشط.", flush=True)
        while True:
            tracker.on_balance(pd.Timestamp.now(tz="UTC"), S.cash)
            tg.edit_dashboard(dashboard67(S, tracker))
            tg.poll_commands(lambda c: cmds.get(c, lambda s: HELP70)(S))
            if a.once:
                return 0
            time.sleep(a.poll_seconds)
    S, tracker = run_demo70(a.start, a.end, a.capital, a.brain, tg, a.vault_frac)
    book = pd.read_csv(RES / "v61_engine" / "k1_bi_anchored_1x__NOV26__0.csv")
    late = sum(1 for r in S.records if pd.Timestamp(r["entry_time"]) < pd.Timestamp(a.start, tz="UTC"))
    print(f"PARITY: paper={len(S.records)} book={len(book)} late={late}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
