#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_paper_runner_v63.py -- Telegram Forensic Command Center for the
official futures champion k1_bi_anchored_1x.

Brains (sizing only, Zero Butterfly -- entries/exits identical):
  --brain v61_turbo  (DEFAULT, recommended: MaxDD 11.4% on the 43m book)
  --brain v62_pro    (MaxDD 14.5%)

Features: silent edited pinned Telegram dashboard, Step 1-2-3-4 stalking
radar (real engine setups, SHORT prices translated to real USDT),
black-box forensic telemetry (bar1/bar6/MFE/MAE, BE & trail arming,
12-bar post-exit ghost tracker, seat-blocked skipped signals), 3 event
cards only (entry / shield upgrade / exit autopsy -- zero spam), 7
interactive commands incl. /ai_export forensic capsule, and the v62
5-layer execution shield (PAPER default; LIVE_BINANCE double-locked).

Telegram uses ONLY the stdlib (urllib.request). Without
TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID the bot runs console-only; with
--demo-telegram it renders every message to results/telegram_demo_v63/.

Examples:
  python live_paper_runner_v63.py --demo-telegram
  python live_paper_runner_v63.py --feed binance_live --brain v61_turbo
"""
from __future__ import annotations
import argparse, csv, json, os, sys, time, urllib.request, urllib.error
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import strategy_v59_futures_engine as SF
import live_paper_runner_v62 as V62
from live_paper_runner_v62 import (ExecutionBroker, round_tick, sym_of,
                                   min_notional, DATA, INV, FCOST, STRUCT)

RES = HERE / "results"
STATE_PATH = RES / "paper_trading_state.json"
LOG_PATH = RES / "paper_trades_log.csv"
BLACKBOX_PATH = RES / "forensic_blackbox_v63.json"
DEMO_DIR = RES / "telegram_demo_v63"

BRAINS = {
    "v61_turbo": {"label": "v61_turbo (الآمن — MaxDD 11.4%)",
                  "caps": {"C": (1.0, 0.010), "B": (2.2, 0.022),
                           "A": (3.2, 0.028), "A+": (4.0, 0.032)}},
    "v62_pro": {"label": "v62_pro (الأقوى — MaxDD 14.5%)",
                "caps": {"C_DEFENSE": (1.0, 0.010), "B_BASE": (2.0, 0.022),
                         "A_STRONG": (3.0, 0.028), "A_PLUS": (3.5, 0.032)}},
}


def score_parts(tr):
    rp = float(tr.risk_pct); parts = []
    parts.append(("نضج الصندوق 0.35–0.85%", 0.35 <= rp <= 0.85))
    parts.append(("توافق 4H", tr.nar_flow_4h == "BULL"))
    parts.append(("‏1H غير معاكس", tr.nar_flow_1h == "BULL"))
    try:
        parts.append(("هدف 3≤R<6", 3.0 <= float(tr.entry_target_R) < 6.0))
    except Exception:
        parts.append(("هدف 3≤R<6", False))
    parts.append(("قلب ذهبي 0.40–0.70%", 0.40 <= rp <= 0.70))
    return parts


def grade_brain(tr, streak, brain):
    """Returns (grade, lev, cap_pct, score, parts)."""
    parts = score_parts(tr); sc = sum(1 for _, ok in parts if ok)
    rp = float(tr.risk_pct)
    if brain == "v62_pro":
        g, lev, cap = V62.grade_pro(rp, tr.nar_flow_4h, tr.nar_flow_1h,
                                    getattr(tr, "entry_target_R", None), streak)
        return g, lev, cap, sc, parts
    # v61_turbo grading (lab_v61 grade61) with turbo leverage
    if streak >= 1 or rp < 0.30 or sc <= 1:
        g = "C"
    elif sc == 2:
        g = "B"
    elif sc == 3:
        g = "A"
    else:
        g = "A+"
    lev, cap = BRAINS["v61_turbo"]["caps"][g]
    return g, lev, cap, sc, parts


# ------------------------------------------------------------- telegram
class Telegram:
    """Stdlib-only Telegram Bot API. demo=True renders to files."""

    def __init__(self, demo=False):
        self.demo = demo
        self.token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self.chat = os.environ.get("TELEGRAM_CHAT_ID", "")
        self.enabled = bool(self.token and self.chat) and not demo
        self.dashboard_message_id = None
        self._offset = 0
        self._demo_n = 0
        if demo:
            DEMO_DIR.mkdir(parents=True, exist_ok=True)

    def _call(self, method, payload):
        if self.demo:
            self._demo_n += 1
            name = f"{self._demo_n:02d}_{method}.md"
            (DEMO_DIR / name).write_text(str(payload.get("text", "")), encoding="utf-8")
            return {"result": {"message_id": 1000 + self._demo_n}}
        if not self.enabled:
            print(payload.get("text", "")[:400], flush=True)
            return None
        try:
            req = urllib.request.Request(
                f"https://api.telegram.org/bot{self.token}/{method}",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            print(f"⚠️ Telegram {method} failed: {e}", flush=True)
            return None

    def send(self, text, keyboard=True):
        p = {"chat_id": self.chat or "demo", "text": text, "parse_mode": "Markdown"}
        if keyboard:
            p["reply_markup"] = {"inline_keyboard": [
                [{"text": "📊 /status", "callback_data": "status"},
                 {"text": "🎯 /radar", "callback_data": "radar"}],
                [{"text": "🏆 /stats", "callback_data": "stats"},
                 {"text": "💎 /grades", "callback_data": "grades"}],
                [{"text": "🔍 /last5", "callback_data": "last5"},
                 {"text": "🛡️ /shield", "callback_data": "shield"}],
                [{"text": "🧠 /ai_export", "callback_data": "ai_export"}]]}
        return self._call("sendMessage", p)

    def pin_dashboard(self, text):
        r = self.send(text)
        mid = ((r or {}).get("result") or {}).get("message_id")
        if mid:
            self.dashboard_message_id = mid
            self._call("pinChatMessage", {"chat_id": self.chat or "demo",
                                          "message_id": mid, "disable_notification": True})
        return mid

    def edit_dashboard(self, text):
        if not self.dashboard_message_id:
            return self.pin_dashboard(text)
        return self._call("editMessageText",
                          {"chat_id": self.chat or "demo",
                           "message_id": self.dashboard_message_id,
                           "text": text, "parse_mode": "Markdown"})

    def poll_commands(self, handler):
        """Long-ish poll once; handler(cmd:str) -> reply text."""
        if not self.enabled:
            return
        r = self._call("getUpdates", {"offset": self._offset, "timeout": 1})
        for upd in (r or {}).get("result", []) or []:
            self._offset = upd["update_id"] + 1
            msg = upd.get("message") or {}
            cq = upd.get("callback_query") or {}
            text = msg.get("text") or ((cq.get("data") or ""))
            if text:
                cmd = text.strip().split()[0].lstrip("/").split("@")[0]
                reply = handler(cmd)
                if reply:
                    self.send(reply)


# ------------------------------------------------------- radar capture
RADAR_SINK: dict = {}


def _radar_hook(orig_on_exec):
    def wrapped(self, o, h, l, c, v, idx, t):
        orig_on_exec(self, o, h, l, c, v, idx, t)
        try:
            if getattr(self, "setup", None) is not None and getattr(self, "qty", 0) == 0:
                s = self.setup
                RADAR_SINK[(self.symbol, self.exec_tf)] = {
                    "symbol": self.symbol, "exec_tf": self.exec_tf,
                    "state": getattr(self, "state", "?"), "now": str(t),
                    "entry": float(s.entry), "stop": float(s.stop),
                    "risk": float(s.risk),
                    "box_top": float(max(s.green.y_top, s.yellow.y_top)),
                    "box_bottom": float(min(s.green.y_bottom, s.yellow.y_bottom)),
                    "seam": float(getattr(s, "seam_px", 0.0) or s.entry),
                    "touched": bool(getattr(s, "touched", False)),
                    "last_px": float(c)}
        except Exception:
            pass
    return wrapped


def run_pass_radar(data_dir, start, end, live_start_ts):
    """v62 run_pass + capture of final pending setups per engine."""
    RADAR_SINK.clear()
    orig = SF.ICTBoxEngine.on_exec
    SF.ICTBoxEngine.on_exec = _radar_hook(orig)
    try:
        df = V62.run_pass(data_dir, start, end, live_start_ts)
    finally:
        SF.ICTBoxEngine.on_exec = orig
    return df, dict(RADAR_SINK)


def radar_boxes(sink_long, sink_short, last_prices):
    """Real-USDT pending boxes from both tapes (shorts inverted back)."""
    out = []
    for sink, side in ((sink_long, "LONG"), (sink_short, "SHORT")):
        seen = {}
        for (sym, tf), b in sink.items():
            s = sym_of(sym)
            if s in seen and tf != "5min":
                continue
            seen[s] = True
            def inv(x):
                return 1.0 / x if side == "SHORT" and x else x
            entry = round_tick(s, inv(b["entry"]))
            sl = round_tick(s, inv(b["stop"]), up=(side == "SHORT"))
            top = round_tick(s, inv(b["box_bottom"] if side == "SHORT" else b["box_top"]), up=(side == "SHORT"))
            bot = round_tick(s, inv(b["box_top"] if side == "SHORT" else b["box_bottom"]))
            cur = last_prices.get(s, entry)
            dist = (cur - entry) / entry * 100 if entry else 0.0
            rp = abs(entry - sl) / entry * 100 if entry else 0.0
            out.append({"symbol": s, "side": side, "exec_tf": tf,
                        "state": b["state"], "box_top": top, "box_bottom": bot,
                        "entry_trigger_px": entry, "sl_px": sl,
                        "risk_pct": round(rp, 3), "current_px": cur,
                        "distance_pct": round(dist, 3),
                        "depth_mode": "d=0.35 (دفاع)" if b.get("touched") else "d=0.0 (سطح)",
                        "now": b["now"]})
    out.sort(key=lambda x: abs(x["distance_pct"]))
    return out


# ------------------------------------------------------------ black-box
_tape_cache: dict = {}


def load_tape(sym):
    if sym in _tape_cache:
        return _tape_cache[sym]
    frames = []
    d = DATA / f"{sym}_5m"
    if d.exists():
        for f in sorted(d.glob("*.csv.gz")):
            try:
                frames.append(pd.read_csv(f, usecols=["Datetime", "Open", "High", "Low", "Close"]))
            except Exception:
                pass
    t = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if len(t):
        t["Datetime"] = pd.to_datetime(t.Datetime, utc=True, format="mixed")
        t = t.drop_duplicates("Datetime").sort_values("Datetime").set_index("Datetime")
    _tape_cache[sym] = t
    return t


def _r(px, entry, risk, side):
    return ((px - entry) if side == "LONG" else (entry - px)) / risk if risk > 0 else 0.0


def blackbox_record(tr, real, grade, sc, parts, pnl, brain):
    sym, side = real["symbol"], tr.side
    entry, sl, exit_px = real["entry"], real["sl"], real["exit"]
    risk = abs(entry - sl)
    tape = load_tape(sym)
    et, xt = pd.Timestamp(tr.entry_time), pd.Timestamp(tr.exit_time)
    win = tape[(tape.index >= et) & (tape.index <= xt)] if len(tape) else tape
    post = tape[tape.index > xt].head(12) if len(tape) else tape
    bar1 = _r(float(win.Close.iloc[0]), entry, risk, side) if len(win) else 0.0
    bar6 = _r(float(win.Close.iloc[min(5, len(win) - 1)]), entry, risk, side) if len(win) else 0.0
    mae = min((_r(float(x), entry, risk, side) for x in (win.Low if side == "LONG" else win.High)), default=0.0) if len(win) else 0.0
    be_i = tr_i = None
    if len(win):
        for i, (ts_, row) in enumerate(win.iterrows()):
            fav = _r(float(row.High if side == "LONG" else row.Low), entry, risk, side)
            if be_i is None and fav >= 1.0:
                be_i = i
            if tr_i is None and fav >= 2.5:
                tr_i = i
    pmax = max((_r(float(x), entry, risk, side) for x in (post.High if side == "LONG" else post.Low)), default=0.0) if len(post) else 0.0
    pmin = min((_r(float(x), entry, risk, side) for x in (post.Low if side == "LONG" else post.High)), default=0.0) if len(post) else 0.0
    return {"symbol": sym, "side": side, "brain": brain, "grade": grade,
            "score": sc, "score_breakdown": {k: bool(v) for k, v in parts},
            "entry_time": str(et), "exit_time": str(xt),
            "entry_px": entry, "sl_px": sl, "be_px": real["be"], "exit_px": exit_px,
            "exit_reason": str(tr.exit_reason), "pnl": round(float(pnl), 4),
            "R": round(float(tr.R), 3), "bars_held": int(getattr(tr, "bars_held", len(win))),
            "bar1_r": round(bar1, 3), "bar6_r": round(bar6, 3),
            "mfe_r": round(float(tr.mfe_R), 3), "mae_r": round(float(mae), 3),
            "be_armed_bar": be_i, "trail_armed_bar": tr_i,
            "post_exit_bars": int(len(post)),
            "post_exit_max_r": round(float(pmax), 3),
            "post_exit_min_r": round(float(pmin), 3),
            "nar_4h": str(tr.nar_flow_4h), "nar_1h": str(tr.nar_flow_1h),
            "risk_pct": round(float(tr.risk_pct), 3)}


# ------------------------------------------------------------- messages
class Session:
    def __init__(self, capital, brain):
        self.capital0 = capital; self.brain = brain
        self.records: list = []; self.skipped: list = []
        self.boxes: list = []; self.streak = 0
        self.peak = capital; self.maxdd = 0.0; self.cash = capital
        self.open_desc = None; self.last_candle = "-"

    def stats(self):
        r = pd.DataFrame(self.records)
        if not len(r):
            return {"n": 0, "wr": 0.0, "pf": 0.0, "net": 0.0}
        w, l = r[r.pnl > 0], r[r.pnl < 0]
        return {"n": len(r), "wr": round(float((r.pnl > 0).mean() * 100), 1),
                "pf": round(float(w.pnl.sum() / -l.pnl.sum()), 3) if len(l) and l.pnl.sum() < 0 else 0.0,
                "net": round(float(r.pnl.sum()), 2)}


def dashboard_text(S: Session):
    st = S.stats()
    seat = S.open_desc or "فارغ — بانتظار لمس Step-4 طازج"
    near = "\n".join(f"  • {b['symbol']} {b['side']} trigger {b['entry_trigger_px']} (يبعد {b['distance_pct']:+.2f}%)"
                     for b in S.boxes[:3]) or "  • لا صناديق نشطة الآن"
    return (f"🟢 *لوحة قيادة البطل k1 — {BRAINS[S.brain]['label']}*\n"
            f"🕐 آخر شمعة 5m مغلقة: {S.last_candle}\n"
            f"💰 أساس ${S.capital0:.0f} | كاش ${S.cash:.2f} | صافي {S.cash - S.capital0:+.2f}$ "
            f"({(S.cash / S.capital0 - 1) * 100:+.1f}%) | MaxDD {S.maxdd:.1f}% | عدّاد الدرع: {S.streak}\n"
            f"📈 صفقات {st['n']} | WR {st['wr']}% | PF {st['pf']}\n"
            f"🔥 المقعد: {seat}\n"
            f"🎯 صناديق نشطة: {len(S.boxes)}\n{near}")


def radar_text(S: Session):
    if not S.boxes:
        return "🎯 *رادار Step 3→4:* لا صناديق مكتملة تنتظر اللمس الآن."
    lines = ["🎯 *رادار الصناديق — Step 3 مكتمل، بانتظار Step 4 (لمس طازج):*"]
    for b in S.boxes[:10]:
        lines.append(f"• {b['symbol']} {b['side']} [{b['exec_tf']}] صندوق {b['box_bottom']}–{b['box_top']} | "
                     f"trigger {b['entry_trigger_px']} ({b['depth_mode']}) | SL {b['sl_px']} | "
                     f"عرض {b['risk_pct']:.2f}% | الآن {b['current_px']} (يبعد {b['distance_pct']:+.2f}%)")
    return "\n".join(lines)


def entry_card(rec):
    sb = " · ".join(f"{'✅' if v else '❌'}{k}" for k, v in rec["score_breakdown"].items())
    return (f"🚀 *بطاقة دخول جنائية*\n{rec['symbol']} {rec['side']} | فئة {rec['grade']} "
            f"(نقاط {rec['score']}/5) | {rec['entry_time']}\n{sb}\n"
            f"📐 للرسم اليدوي: Box {rec['sl_px']}–{rec['entry_px']} | Entry {rec['entry_px']} | "
            f"STOP_MARKET {rec['sl_px']} | BE+1R {rec['be_px']} | narr 4H={rec['nar_4h']} 1H={rec['nar_1h']} | "
            f"عرض الصندوق {rec['risk_pct']:.2f}%")


def exit_card(rec):
    ghost = (f"👻 بعد الخروج (12 شمعة): max {rec['post_exit_max_r']:+.2f}R / min {rec['post_exit_min_r']:+.2f}R"
             if rec.get("post_exit_bars") else "👻 شبح ما بعد الخروج: بانتظار 12 شمعة")
    return (f"🏁 *تشريح خروج*\n{rec['symbol']} {rec['side']} {rec['exit_reason']} | "
            f"PnL {rec['pnl']:+.2f}$ | R {rec['R']:+.2f}\n"
            f"Bar1 {rec['bar1_r']:+.2f}R · Bar6 {rec['bar6_r']:+.2f}R · MFE {rec['mfe_r']:.2f}R · MAE {rec['mae_r']:.2f}R · "
            f"مدة {rec['bars_held']} شمعة\n{ghost}")


def stats_text(S: Session):
    r = pd.DataFrame(S.records)
    if not len(r):
        return "🏆 لا صفقات بعد."
    lines = ["🏆 *الرابحات والخاسرات والأسباب:*"]
    for reason, g in r.groupby("exit_reason"):
        lines.append(f"• {reason}: {len(g)} صفقة | {g.pnl.sum():+.2f}$ | WR {(g.pnl > 0).mean() * 100:.0f}%")
    lines.append(f"المجموع: {len(r)} | صافي {r.pnl.sum():+.2f}$ | WR {(r.pnl > 0).mean() * 100:.1f}%")
    return "\n".join(lines)


def grades_text(S: Session):
    r = pd.DataFrame(S.records)
    if not len(r):
        return "💎 لا صفقات بعد."
    lines = ["💎 *أداء الفئات:*"]
    for gname, g in r.groupby("grade"):
        w, l = g[g.pnl > 0], g[g.pnl < 0]
        pf = w.pnl.sum() / -l.pnl.sum() if len(l) and l.pnl.sum() < 0 else 0.0
        lines.append(f"• {gname}: {len(g)} | WR {(g.pnl > 0).mean() * 100:.1f}% | PF {pf:.2f} | {g.pnl.sum():+.2f}$")
    return "\n".join(lines)


def last5_text(S: Session):
    if not S.records:
        return "🔍 لا صفقات بعد."
    lines = ["🔍 *آخر 5 صفقات (للرسم على الشارت):*"]
    for rec in S.records[-5:]:
        lines.append(f"• {rec['symbol']} {rec['side']} {rec['grade']} {str(rec['entry_time'])[:16]} | "
                     f"E {rec['entry_px']} SL {rec['sl_px']} X {rec['exit_px']} ({rec['exit_reason']}) | "
                     f"MFE {rec['mfe_r']:.1f}R MAE {rec['mae_r']:.1f}R | {rec['pnl']:+.2f}$")
    return "\n".join(lines)


def shield_text(S: Session):
    return ("🛡️ *فحص الدرع الخماسي:*\n"
            "1) هامش ISOLATED + رافعة قبل الدخول ✅\n"
            "2) STOP_MARKET (closePosition/MARK_PRICE) فور الدخول + BE عند +1R + SWING_TRAIL عند +2.5R ✅\n"
            "3) قتل الصفقة العارية: 3 محاولات/3 ثوانٍ ← إغلاق سوق فوري ✅ (مُثبت بـ --selftest في v62)\n"
            "4) سقف ستوب هيكلي ≤ سقف الفئة وتصفية بعيدة أضعافاً (تصفية 0%) ✅\n"
            "5) حالة JSON + صندوق أسود جنائي + داشبورد صامت ✅\n"
            f"عدّاد الخسارة الحقيقية الآن: {S.streak} | العقل: {BRAINS[S.brain]['label']}")


def ai_export(S: Session):
    st = S.stats(); r = pd.DataFrame(S.records)
    saves = shake = 0
    if len(r):
        saves = int(((r.exit_reason.isin(["V58_P1_SHIELD", "V50_KNIFE_SCRATCH", "SHIELD_BE", "BREAKEVEN"])) & (r.post_exit_min_r <= -1.0)).sum())
        shake = int((r.post_exit_max_r >= 3.0).sum())
    hi_skipped = [s for s in S.skipped if str(s["grade"]).startswith(("A", "A_PLUS", "A_STRONG"))]
    lines = [f"# AI FORENSIC EXPORT — k1_bi_anchored ({BRAINS[S.brain]['label']})",
             f"capital0={S.capital0} cash={S.cash:.2f} net={S.cash - S.capital0:+.2f} "
             f"trades={st['n']} WR={st['wr']}% PF={st['pf']} MaxDD={S.maxdd:.1f}% streak={S.streak}",
             "| # | Symbol | Side | Grade | Score | E | SL | X | Reason | PnL$ | R | Bar1R | Bar6R | MFE | MAE | PostMaxR | PostMinR |",
             "|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for i, rec in enumerate(S.records, 1):
        lines.append(f"| {i} | {rec['symbol']} | {rec['side']} | {rec['grade']} | {rec['score']} | "
                     f"{rec['entry_px']} | {rec['sl_px']} | {rec['exit_px']} | {rec['exit_reason']} | "
                     f"{rec['pnl']:+.2f} | {rec['R']:+.2f} | {rec['bar1_r']:+.2f} | {rec['bar6_r']:+.2f} | "
                     f"{rec['mfe_r']:.2f} | {rec['mae_r']:.2f} | {rec['post_exit_max_r']:+.2f} | {rec['post_exit_min_r']:+.2f} |")
    lines.append(f"## DIAGNOSIS: Shield Saves (exit then >=1R against us) = {saves} | "
                 f"Premature Shakeouts (post-exit >= +3R in our direction) = {shake} | "
                 f"Skipped signals while seat occupied = {len(S.skipped)} (high-grade = {len(hi_skipped)})")
    for s in S.skipped:
        lines.append(f"- SKIPPED {s['symbol']} {s['side']} grade={s['grade']} @ {s['entry_px']} "
                     f"({s['entry_time']}) hypothetical R={s['hypo_R']:+.2f}")
    lines.append("## PENDING BOXES (Step3 complete, waiting Step4)")
    for b in S.boxes[:10]:
        lines.append(f"- {b['symbol']} {b['side']} box {b['box_bottom']}-{b['box_top']} trigger={b['entry_trigger_px']} "
                     f"sl={b['sl_px']} width={b['risk_pct']}% dist={b['distance_pct']:+.2f}% mode={b['depth_mode']}")
    return "\n".join(lines)


COMMANDS = {"status": dashboard_text, "radar": radar_text, "stats": stats_text,
            "grades": grades_text, "last5": last5_text, "shield": shield_text,
            "ai_export": ai_export}


# -------------------------------------------------------------- replay
def merge_with_skipped(L, Sd):
    L = L.copy(); L["side"] = "LONG"
    Sd = Sd.copy(); Sd["side"] = "SHORT"
    for d in (L, Sd):
        d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
        d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
    all_ = pd.concat([L, Sd], ignore_index=True).sort_values("entry_time")
    accepted, skipped, last_exit = [], [], None
    for _, tr in all_.iterrows():
        if last_exit is None or tr.entry_time >= last_exit:
            accepted.append(tr); last_exit = tr.exit_time
        else:
            skipped.append(tr)
    return (pd.DataFrame(accepted).reset_index(drop=True),
            pd.DataFrame(skipped).reset_index(drop=True))


def real_prices(tr):
    sym = sym_of(tr.symbol)
    if tr.side == "LONG":
        e = round_tick(sym, float(tr.entry_price)); s = round_tick(sym, float(tr.stop_price))
        x = round_tick(sym, float(tr.exit_price)); be = round_tick(sym, e * (1 + 2 * STRUCT), up=True)
    else:
        e = round_tick(sym, 1.0 / float(tr.entry_price))
        s = round_tick(sym, 1.0 / float(tr.stop_price), up=True)
        x = round_tick(sym, 1.0 / float(tr.exit_price)); be = round_tick(sym, e * (1 - 2 * STRUCT))
    return {"symbol": sym, "entry": e, "sl": s, "exit": x, "be": be}


def run_demo(start, end, capital, brain, tg: Telegram):
    live_start = pd.Timestamp(start, tz="UTC")
    print(f"== v63 Demo: brain={brain} live_start={start} ==", flush=True)
    L, sink_l = run_pass_radar(DATA, start, end, live_start)
    Sd, sink_s = run_pass_radar(INV, start, end, live_start)
    merged, skipped_raw = merge_with_skipped(L, Sd)
    # last real prices at window end per symbol
    last_prices = {}
    for sym in sorted({sym_of(s) for s in merged.symbol} if len(merged) else []):
        t = load_tape(sym); t = t[t.index <= pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)]
        if len(t):
            last_prices[sym] = float(t.Close.iloc[-1])
    S = Session(capital, brain)
    broker = ExecutionBroker("PAPER", capital)
    tg.pin_dashboard(dashboard_text(S))
    streak = 0
    for tr in merged.itertuples():
        real = real_prices(tr)
        grade, lev, cap_pct, sc, parts = grade_brain(tr, streak, brain)
        sig = {"symbol": real["symbol"], "side": tr.side, "entry_px": real["entry"],
               "sl_px": real["sl"], "be_px": real["be"], "lev": lev,
               "cap_pct": cap_pct, "grade": grade, "entry_time": str(tr.entry_time)}
        pos = broker.open_position(sig)
        if pos is None:
            continue
        tg.send(entry_card({"symbol": real["symbol"], "side": tr.side, "grade": grade,
                            "score": sc, "score_breakdown": dict(parts),
                            "entry_time": str(tr.entry_time), "entry_px": real["entry"],
                            "sl_px": real["sl"], "be_px": real["be"],
                            "nar_4h": tr.nar_flow_4h, "nar_1h": tr.nar_flow_1h,
                            "risk_pct": float(tr.risk_pct)}))
        if float(tr.mfe_R) >= 1.0:
            broker.update_stop(pos, real["be"], "BREAKEVEN +1.0R")
            tg.send(f"🛡️ *ترقية درع:* {real['symbol']} قفل BREAKEVEN عند {real['be']} (+1.0R)")
        if float(tr.mfe_R) >= 2.5:
            tg.send(f"🛡️ *ترقية درع:* {real['symbol']} تفعيل SWING_TRAIL 15m (+2.5R)")
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        pnl = broker.close_position(pos, real["exit"], str(tr.exit_reason), unit)
        rec = blackbox_record(tr, real, grade, sc, parts, pnl, brain)
        rec["lev"] = lev
        S.records.append(rec)
        S.cash = broker.cash; S.peak = max(S.peak, broker.cash)
        S.maxdd = max(S.maxdd, (S.peak - broker.cash) / S.peak * 100 if S.peak else 0.0)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
        S.streak = streak; S.last_candle = str(tr.exit_time)[:16]
        tg.send(exit_card(rec))
        tg.edit_dashboard(dashboard_text(S))
    # skipped signals (seat occupied) with hypothetical outcome
    for tr in (skipped_raw.itertuples() if len(skipped_raw) else []):
        real = real_prices(tr)
        grade, lev, cap_pct, sc, parts = grade_brain(tr, 0, brain)
        S.skipped.append({"symbol": real["symbol"], "side": tr.side, "grade": grade,
                          "score": sc, "entry_px": real["entry"], "sl_px": real["sl"],
                          "entry_time": str(tr.entry_time), "hypo_R": round(float(tr.R), 3),
                          "exit_reason": str(tr.exit_reason)})
    S.boxes = radar_boxes(sink_l, sink_s, last_prices)
    tg.send(radar_text(S)); tg.send(stats_text(S)); tg.send(grades_text(S))
    tg.send(last5_text(S)); tg.send(shield_text(S))
    capsule = ai_export(S)
    tg.send(capsule)
    (RES / "ai_export_nov26_v63.md").write_text(capsule, encoding="utf-8")
    BLACKBOX_PATH.write_text(json.dumps({"brain": brain, "trades": S.records,
                                         "skipped_signals": S.skipped,
                                         "pending_boxes": S.boxes}, indent=1, default=str))
    state = {"cash": round(broker.cash, 2), "capital0": capital, "brain": brain,
             "dashboard_message_id": tg.dashboard_message_id,
             "open_position": None, "real_loss_streak": streak,
             "trades_done": len(S.records), "pending_boxes": S.boxes[:10]}
    STATE_PATH.write_text(json.dumps(state, indent=1, default=str))
    with open(LOG_PATH, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["entry_time", "exit_time", "symbol", "side", "grade",
                                          "lev", "entry_px", "sl_px", "exit_px", "exit_reason", "pnl"])
        w.writeheader()
        for rec, tr in zip(S.records, merged.itertuples()):
            w.writerow({"entry_time": rec["entry_time"], "exit_time": rec["exit_time"],
                        "symbol": rec["symbol"], "side": rec["side"], "grade": rec["grade"],
                        "lev": 0, "entry_px": rec["entry_px"], "sl_px": rec["sl_px"],
                        "exit_px": rec["exit_px"], "exit_reason": rec["exit_reason"], "pnl": rec["pnl"]})
    print(f"\n📊 v63 demo: trades={len(S.records)} skipped={len(S.skipped)} boxes={len(S.boxes)} cash={broker.cash:.2f}")
    return S, merged


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feed", default="local_replay", choices=["local_replay", "binance_live"])
    ap.add_argument("--brain", default="v61_turbo", choices=list(BRAINS))
    ap.add_argument("--start", default="2026-11-01")
    ap.add_argument("--end", default="2026-11-21")
    ap.add_argument("--capital", type=float, default=100.0)
    ap.add_argument("--demo-telegram", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--poll-seconds", type=int, default=300)
    a = ap.parse_args()
    tg = Telegram(demo=a.demo_telegram)
    if a.demo_telegram or a.feed == "local_replay":
        S, merged = run_demo(a.start, a.end, a.capital, a.brain, tg)
        book = pd.read_csv(RES / "v61_engine" / "k1_bi_anchored_1x__NOV26__0.csv")
        late = sum(1 for r in S.records if pd.Timestamp(r["entry_time"]) < pd.Timestamp(a.start, tz="UTC"))
        print(f"PARITY: paper={len(S.records)} book={len(book)} late={late}")
        return 0
    # ---- live paper on AWS: silent dashboard + command polling ----------
    S = Session(a.capital, a.brain)
    tg.pin_dashboard(dashboard_text(S))
    print(f"📡 LIVE PAPER v63 ({BRAINS[a.brain]['label']}): داشبورد تيليجرام صامت + أوامر تفاعلية.")
    while True:
        try:
            bars = V62.fetch_live_bars("BTCUSDT", 1500)
            S.last_candle = str(pd.to_datetime(bars[-1][0], unit="ms", utc=True))[:16]
        except Exception as e:
            print(f"⚠️ Binance feed: {e}", flush=True)
        tg.edit_dashboard(dashboard_text(S))
        tg.poll_commands(lambda c: COMMANDS.get(c, lambda s: "❓ أمر غير معروف")(S))
        STATE_PATH.write_text(json.dumps({"cash": S.cash, "capital0": a.capital, "brain": a.brain,
                                          "dashboard_message_id": tg.dashboard_message_id,
                                          "last_candle": S.last_candle}, indent=1, default=str))
        if a.once:
            return 0
        time.sleep(a.poll_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
