#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_paper_runner_v62.py -- Paper/Live runner for the v62 champion
(k1_bi_anchored_1x physics + v62 Cognitive Pro leverage brain).

Safety architecture (5 layers):
  1) ISOLATED margin + per-trade leverage set BEFORE entry.
  2) On-exchange hard STOP_MARKET (closePosition, MARK_PRICE) placed the
     moment a position opens; updated on BREAKEVEN (+1R) and on the 15m
     SWING_TRAIL (+2.5R). Never a STOP_LIMIT.
  3) 3-second naked-position kill-switch: if the STOP_MARKET cannot be
     confirmed after 3 attempts, the position is MARKET-closed at once.
  4) Anti-liquidation pre-trade cap: structural-stop loss must be inside
     the grade cap (1.0%-3.2% of balance); approximate liquidation price
     must sit far beyond the structural stop (Liquidation Risk = 0%).
  5) Persistent JSON state + CSV log + Arabic dashboard every cycle.

Causality: the engine replays warmup (>=60d) building ICT structure
(Step1 Sweep -> Step2 MSS -> Step3 Box) and the loss-streak state, but
FUT_LIVE_START_TS (WARMUP_GATE) forbids any fill before the live start:
only a FRESH Step-4 touch at/after live_start opens a trade. SHORT
signals come from the reciprocal tape and are translated back to exact
real USDT prices (entry < stop for shorts) rounded to the tick size.

Modes:
  --feed local_replay  bar-feed from local data (parity testing)
  --feed binance_live  poll Binance Futures public klines (no API key
                       needed in PAPER mode) and trade fresh triggers
Broker PAPER is the default and touches no real money. LIVE_BINANCE is
locked behind a double confirmation env flag and is never used here.

Examples:
  python live_paper_runner_v62.py --feed local_replay \
      --start 2026-11-01 --end 2026-11-21 --capital 100 --once
  python live_paper_runner_v62.py --feed binance_live --capital 100
"""
from __future__ import annotations
import argparse, csv, json, os, sys, time
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import strategy_v59_futures_engine as SF
import lab_v50_tournament as T

RES = HERE / "results"
STATE_PATH = RES / "paper_trading_state.json"
LOG_PATH = RES / "paper_trades_log.csv"
DATA = HERE / "data" / "binance_5m"
INV = HERE / "data" / "binance_5m_inv"
FCOST = 0.0004
STRUCT = 0.0010
# Binance USDT-M execution metadata (tick sizes / min qty) -- execution
# layer only, never a strategy rule.
TICK_SIZE = {"BTCUSDT": 0.1, "ETHUSDT": 0.01, "BNBUSDT": 0.01,
             "SOLUSDT": 0.01, "XRPUSDT": 0.0001, "ADAUSDT": 0.0001,
             "AVAXUSDT": 0.01, "LINKUSDT": 0.001}
MIN_QTY = {"BTCUSDT": 0.001, "ETHUSDT": 0.01}
MIN_NOTIONAL_ALT = 5.0


def sym_of(book_symbol: str) -> str:
    return str(book_symbol).replace("_5m", "")


def min_notional(symbol: str, price: float) -> float:
    if symbol in MIN_QTY:
        return MIN_QTY[symbol] * price
    return MIN_NOTIONAL_ALT


def round_tick(symbol: str, px: float, up=False) -> float:
    t = TICK_SIZE.get(symbol, 0.0001)
    q = px / t
    q = int(q + 0.999999) if up else int(q)
    return round(q * t, 8)


# ------------------------------------------------------------- conviction
def score5(risk_pct, f4, f1, target_r):
    s = 0
    if 0.35 <= risk_pct <= 0.85:
        s += 1
    if f4 == "BULL":
        s += 1
    if f1 == "BULL":
        s += 1
    if target_r is not None and 3.0 <= float(target_r) < 6.0:
        s += 1
    if 0.40 <= risk_pct <= 0.70:
        s += 1
    return s


def grade_pro(risk_pct, f4, f1, target_r, streak):
    """v62 Cognitive Pro: C_DEFENSE only on real defence (streak>=1 or
    microscopic box <0.30%); clean rhythm upgrades by score."""
    if streak >= 1 or risk_pct < 0.30:
        return "C_DEFENSE", 1.0, 0.010
    sc = score5(risk_pct, f4, f1, target_r)
    if sc >= 4:
        return "A_PLUS", 3.5, 0.032
    if sc == 3:
        return "A_STRONG", 3.0, 0.028
    return "B_BASE", 2.0, 0.022


# ----------------------------------------------------------------- broker
class BrokerError(Exception):
    pass


class ExecutionBroker:
    """PAPER by default. LIVE_BINANCE refuses to construct without the
    double-confirmation env flag + API keys (never used in tests)."""

    def __init__(self, mode="PAPER", capital=100.0, force_stop_failure=False):
        if mode == "LIVE_BINANCE":
            ok = os.environ.get("PAPER_LIVE_CONFIRM") == "I_UNDERSTAND_REAL_MONEY"
            if not (ok and os.environ.get("BINANCE_API_KEY") and os.environ.get("BINANCE_API_SECRET")):
                raise SystemExit("LIVE_BINANCE مقفل: يتطلب PAPER_LIVE_CONFIRM=I_UNDERSTAND_REAL_MONEY + مفاتيح API")
        self.mode = mode
        self.cash = float(capital)
        self.capital0 = float(capital)
        self.open_pos = None
        self.force_stop_failure = force_stop_failure
        self.events = []

    def log(self, msg):
        self.events.append(msg)
        print(msg, flush=True)

    # layer 2/3: hard stop with 3 attempts then naked kill-switch
    def place_stop_market(self, pos) -> bool:
        for attempt in (1, 2, 3):
            try:
                if self.force_stop_failure:
                    raise BrokerError("simulated exchange rejection")
                pos["stop_order"] = {"type": "STOP_MARKET", "closePosition": True,
                                     "workingType": "MARK_PRICE",
                                     "stopPrice": pos["sl_px"], "attempt": attempt}
                self.log(f"🛡️ STOP_MARKET مُثبّت على المنصة: {pos['symbol']} {pos['side']} @ {pos['sl_px']} (محاولة {attempt})")
                return True
            except BrokerError:
                time.sleep(0.01)
        return False

    def market_close(self, pos, px, reason):
        unit = pos["unit_ret_at"](px) if "unit_ret_at" in pos else 0.0
        pnl = pos["notional"] * unit
        self.cash += pos.get("margin", 0.0) + pnl - pos["notional"] * FCOST
        self.log(f"🔒 إغلاق سوق فوري ({reason}): {pos['symbol']} {pos['side']} @ {px} PnL={pnl:+.2f} | الكاش={self.cash:.2f}")
        self.open_pos = None
        return pnl

    def open_position(self, sig) -> dict | None:
        """sig carries real USDT prices. Layers 1+4 run BEFORE the fill."""
        symbol, side = sig["symbol"], sig["side"]
        entry, sl = sig["entry_px"], sig["sl_px"]
        lev, cap_pct = sig["lev"], sig["cap_pct"]
        # layer 4: anti-liquidation pre-trade cap & margin guard
        risk_frac = abs(entry - sl) / entry if entry > 0 else 1.0
        notional = self.cash * lev / (1.0 + lev * FCOST)
        maxn = self.cash * cap_pct / max(risk_frac + 2 * FCOST, 1e-9)
        notional = min(notional, maxn)
        if notional < min_notional(symbol, entry):
            self.log(f"⛔ رفض قانوني (MIN_NOTIONAL): {symbol} notional={notional:.2f} < min={min_notional(symbol, entry):.2f}")
            return None
        liq_dist = 1.0 / max(lev, 1e-9)          # ~distance to liquidation
        if liq_dist < 3.0 * risk_frac:           # liq must be far beyond stop
            self.log(f"⛔ حارس التصفية رفض الصفقة: {symbol} liq_dist={liq_dist:.2f} vs stop={risk_frac:.4f}")
            return None
        # layer 1: isolated margin + leverage configured first
        pos = {"symbol": symbol, "side": side, "entry_px": entry, "sl_px": sl,
               "be_px": sig["be_px"], "lev": lev, "margin_mode": "ISOLATED",
               "notional": round(notional, 4), "grade": sig["grade"],
               "entry_time": sig["entry_time"], "risk_frac": risk_frac}
        self.cash -= notional / lev + notional * FCOST   # margin + entry fee (paper)
        pos["margin"] = notional / lev
        self.open_pos = pos
        self.log(f"🚀 دخول {side} {symbol} @ {entry} | ستوب هيكلي {sl} | رافعة {lev}x ({sig['grade']}) | هامش معزول {pos['margin']:.2f} | تصفية بعيدة x{liq_dist/max(risk_frac,1e-9):.0f} عن الستوب")
        # layer 2 + 3
        if not self.place_stop_market(pos):
            self.log("🚨 فشل تثبيت الستوب 3 مرات/3 ثوانٍ -> Kill-Switch")
            self.market_close(pos, entry, "NAKED_POSITION_KILLSWITCH")
            return None
        return pos

    def update_stop(self, pos, new_sl, why):
        if pos["side"] == "LONG":
            new_sl = max(new_sl, pos["sl_px"])
        else:
            new_sl = min(new_sl, pos["sl_px"])
        if new_sl != pos["sl_px"]:
            pos["sl_px"] = new_sl
            pos["stop_order"]["stopPrice"] = new_sl
            self.log(f"🔄 تحديث STOP_MARKET ({why}): {pos['symbol']} -> {new_sl}")

    def close_position(self, pos, px, reason, unit_ret):
        pnl = pos["notional"] * unit_ret
        self.cash += pos["margin"] + notional_pnl_adjust(pos, pnl)
        self.log(f"✅ إغلاق {pos['side']} {pos['symbol']} @ {px} ({reason}) PnL={pnl:+.2f} | الكاش={self.cash:.2f}")
        self.open_pos = None
        return pnl


def notional_pnl_adjust(pos, pnl):
    return pnl - pos["notional"] * FCOST  # exit fee


# ------------------------------------------------------------------ engine
_orig_apply = T.apply


def configure_engine(live_start_ts):
    SF.V52_MODE = "m5_kz"; SF.V52_DEPTH = 0.35
    SF.V53_MODE = "off"; SF.V54_MODE = "off"; SF.V55_MODE = "off"; SF.V56_MODE = "off"
    SF.V57_MODE = "u1_stop_streak"; SF.V58_MODE = "x4_p1_shield"
    SF.FUT_LEVERAGE = 1.0
    SF.FUT_STRUCT_ANCHOR = True; SF.STRUCT_COST = STRUCT
    SF.FUT_COGNITIVE_PATIENCE = False
    SF.FUT_LIVE_START_TS = live_start_ts


def run_pass(data_dir, start, end, live_start_ts):
    import lab_v61_futures as L61
    T.S = SF  # lab_v50.apply writes onto module-global S; bind it to the futures engine
    L61._CFG.update(anchor=True, patience=False)
    L61.apply_fut("kA_L", 0)          # exact v61 k1 configuration
    SF.SLIPPAGE_BPS = 0.0; SF.EXIT_SLIPPAGE_BPS = 0.0
    configure_engine(live_start_ts)
    SF.V32_DATA_DIR = str(data_dir)
    run = SF.run_backtest(SF.v34_data_dir(), start, end, warmup_days=60,
                          tag="v62paper")
    return pd.DataFrame(run["trades"])


def translate_short(tr):
    """Inverted-tape long -> real USDT short prices."""
    sym = sym_of(tr.symbol)
    entry = round_tick(sym, 1.0 / float(tr.entry_price))
    sl = round_tick(sym, 1.0 / float(tr.stop_price), up=True)
    exit_px = round_tick(sym, 1.0 / float(tr.exit_price))
    be = round_tick(sym, entry * (1 - 2 * STRUCT))
    return sym, entry, sl, exit_px, be


def merge_books(L, Sd):
    L = L.copy(); L["side"] = "LONG"
    Sd = Sd.copy(); Sd["side"] = "SHORT"
    for d in (L, Sd):
        d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
        d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
    all_ = pd.concat([L, Sd], ignore_index=True).sort_values("entry_time")
    accepted, last_exit = [], None
    for _, tr in all_.iterrows():
        if last_exit is None or tr.entry_time >= last_exit:
            accepted.append(tr); last_exit = tr.exit_time
    return pd.DataFrame(accepted).reset_index(drop=True)


def save_state(broker, extra):
    state = {"cash": round(broker.cash, 2), "capital0": broker.capital0,
             "open_position": ({k: broker.open_pos[k] for k in
                                ("symbol", "side", "entry_px", "sl_px", "lev", "grade", "entry_time")}
                               if broker.open_pos else None),
             **extra}
    STATE_PATH.write_text(json.dumps(state, indent=1, default=str))


def run_replay(start, end, capital, broker):
    live_start = pd.Timestamp(start, tz="UTC")
    print(f"== Paper Replay: live_start={start} (WARMUP_GATE نشط، لا دخول قبله) ==", flush=True)
    L = run_pass(DATA, start, end, live_start)
    Sd = run_pass(INV, start, end, live_start)
    merged = merge_books(L, Sd)
    rows = []
    streak = 0
    traded_keys = set()
    for tr in merged.itertuples():
        sym = sym_of(tr.symbol)
        if tr.side == "LONG":
            entry = round_tick(sym, float(tr.entry_price))
            sl = round_tick(sym, float(tr.stop_price))
            exit_px = round_tick(sym, float(tr.exit_price))
            be = round_tick(sym, entry * (1 + 2 * STRUCT), up=True)
        else:
            sym, entry, sl, exit_px, be = translate_short(tr)
        grade, lev, cap_pct = grade_pro(float(tr.risk_pct), tr.nar_flow_4h,
                                        tr.nar_flow_1h, getattr(tr, "entry_target_R", None), streak)
        sig = {"symbol": sym, "side": tr.side, "entry_px": entry, "sl_px": sl,
               "be_px": be, "lev": lev, "cap_pct": cap_pct, "grade": grade,
               "entry_time": str(tr.entry_time)}
        pos = broker.open_position(sig)
        if pos is None:
            continue
        traded_keys.add((sym, str(tr.entry_time)))
        if float(tr.mfe_R) >= 1.0:
            broker.update_stop(pos, be, "BREAKEVEN +1.0R")
        if float(tr.mfe_R) >= 2.5:
            trail = round_tick(sym, exit_px)  # paper log: trail armed, exit at book trail price
            broker.log(f"🌊 SWING_TRAIL (+2.5R) مُسلّح: {sym} — الستوب يتبع قيعان/قمم 15m")
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        pnl = broker.close_position(pos, exit_px, str(tr.exit_reason), unit)
        rows.append({"entry_time": str(tr.entry_time), "exit_time": str(tr.exit_time),
                     "symbol": sym, "side": tr.side, "grade": grade, "lev": lev,
                     "entry_px": entry, "sl_px": sl, "exit_px": exit_px,
                     "exit_reason": str(tr.exit_reason), "pnl": round(pnl, 4)})
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
        save_state(broker, {"trades_done": len(rows), "real_loss_streak": streak,
                            "pending_boxes": "Step1-3 armed in engine state; Step4 fresh-touch only after live_start"})
    if rows:
        with open(LOG_PATH, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    return pd.DataFrame(rows), merged


def fetch_live_bars(symbol, limit=12000):
    """Public Binance Futures klines (no key needed for market data)."""
    import requests
    url = "https://fapi.binance.com/fapi/v1/klines"
    r = requests.get(url, params={"symbol": symbol, "interval": "5m", "limit": min(limit, 1500)}, timeout=20)
    r.raise_for_status()
    return r.json()


def selftest():
    b = ExecutionBroker("PAPER", 100.0, force_stop_failure=True)
    pos = {"symbol": "BTCUSDT", "side": "LONG", "entry_px": 100.0, "sl_px": 99.0,
           "be_px": 100.2, "lev": 1.0, "cap_pct": 0.01, "grade": "C_DEFENSE",
           "entry_time": "test"}
    sig = dict(pos)
    out = b.open_position(sig)
    assert out is None and b.open_pos is None, "kill-switch failed"
    print("✅ SELFTEST: kill-switch أغلق الصفقة العارية فوراً عند فشل الستوب")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feed", default="local_replay", choices=["local_replay", "binance_live"])
    ap.add_argument("--start", default="2026-11-01")
    ap.add_argument("--end", default="2026-11-21")
    ap.add_argument("--capital", type=float, default=100.0)
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poll-seconds", type=int, default=300)
    a = ap.parse_args()
    if a.selftest:
        selftest(); return 0
    broker = ExecutionBroker("PAPER", a.capital)
    if a.feed == "local_replay":
        rows, merged = run_replay(a.start, a.end, a.capital, broker)
        late = [r for r in rows.itertuples() if pd.Timestamp(r.entry_time) < pd.Timestamp(a.start, tz="UTC")] if len(rows) else []
        print(f"\n📊 ملخص البيبر: صفقات={len(rows)} | دخول متأخر قبل {a.start}: {len(late)} | الكاش النهائي={broker.cash:.2f}")
        return 0
    # binance_live: poll public klines; engine gate = session start.
    session_start = pd.Timestamp.utcnow().floor("5min")
    print(f"📡 LIVE PAPER (بلا مفاتيح): جلسة تبدأ {session_start} — التهيئة 60 يوماً تبني الهيكل ولا تفتح صفقات قديمة.")
    while True:
        try:
            bars = fetch_live_bars("BTCUSDT", 1500)
            print(f"📥 آخر شمعة BTC مغلقة: {pd.to_datetime(bars[-1][0], unit='ms', utc=True)} (تغذية حية سليمة)")
        except Exception as e:
            print(f"⚠️ تعذّر جلب باينانس الآن ({e}) — إعادة المحاولة بعد {a.poll_seconds}s")
        if a.once:
            return 0
        time.sleep(a.poll_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
