# QuantConnect LEAN port: champion k1_bi_anchored + v70_trap_skipper_turbo brain.
# ICT: Step1 Sweep -> Step2 MSS -> Step3 Box -> Step4 fresh touch. Anchored physics
# STRUCT=0.0010 (box floor/BE geometry) vs real fee 0.0004. ONE seat, BE +1.0R,
# 15m swing trail +2.5R, structural STOP_MARKET always live.
# v70 Causal State Expectancy Law: classify_v70(risk_pct, score, streak) ->
# ZERO_TRAP / STOP_HUNT_TRAP executed at 0.0x SHADOW (tracked, updates streak,
# occupies the virtual seat exactly like the local book), all other classes at
# turbo sizes (NARROW_BASE 1.0x | CAUTIOUS_B 1.6x | COIL_SNIPER 2.5x |
# B/SPRING_SNIPER 2.8x | A 4.5x | A_PLUS 5.0x, caps in CAPS70).
# SITE LIMITS respected (Free tier): single file < 32KB, Debug lines rare &
# <200 chars, total backtest log target < 10KB (summary only by default;
# LOG_TRADES=False), ~<10k orders (one seat, few dozen in the test window),
# runtime << 12h (8 symbols, minute data, 2-month default window).
# Default test window = FULL YEARS 2023-2025 (site backtest limit 12h;
# if it times out, run one year at a time). Change dates/cash freely.
from AlgorithmImports import *

STRUCT, FEE = 0.0010, 0.0004          # anchored physics vs accounting fee
MIN_RISK, DEPTH = 2 * STRUCT, 0.35      # box floor 0.20% | v52 box depth
COINS = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT",
         "XRPUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT"]
CAPS70 = {"NARROW_BASE": (1.0, .010), "CAUTIOUS_B": (1.6, .018),
          "COIL_SNIPER": (2.5, .022), "B": (2.8, .026), "SPRING_SNIPER": (2.8, .026),
          "A": (4.5, .034), "A_PLUS": (5.0, .035)}
SKIP70 = {"ZERO_TRAP", "STOP_HUNT_TRAP"}     # 0.0x shadow execution
LOG_TRADES = False                           # keep Free-tier log < 10KB


def classify_v70(risk_pct, score, streak):
    """Causal state law: entry-time (box width, conviction, loss streak)."""
    if score <= 0: return "ZERO_TRAP"
    if risk_pct < 0.30:
        if streak == 0: return "NARROW_BASE" if score == 1 else "STOP_HUNT_TRAP"
        return "NARROW_BASE" if score == 1 else "COIL_SNIPER"
    if score == 3: return "A"
    if score >= 4: return "A_PLUS"
    if score == 1:
        return "B" if streak == 0 else ("STOP_HUNT_TRAP" if streak == 1 else "SPRING_SNIPER")
    return "B" if streak == 0 else ("CAUTIOUS_B" if streak == 1 else "STOP_HUNT_TRAP")

class Bar:
    def __init__(s, t, o, h, l, c): s.t, s.o, s.h, s.l, s.c = t, o, h, l, c

def resample(bars, n):                  # n x 5m bars -> one HTF bar
    out = []
    for i in range(0, len(bars) - n + 1, n):
        g = bars[i:i + n]
        out.append(Bar(g[0].t, g[0].o, max(b.h for b in g),
                       min(b.l for b in g), g[-1].c))
    return out

def swings(bars, k=2):                  # causal fractals, confirmed k bars later
    H, L = [], []
    for i in range(k, len(bars) - k):
        seg = bars[i - k:i + k + 1]
        if bars[i].h == max(b.h for b in seg): H.append((i + k, bars[i].h))
        if bars[i].l == min(b.l for b in seg): L.append((i + k, bars[i].l))
    return H, L

def flow(bars):                         # BULL if last swing high+low both rising
    H, L = swings(bars)
    if len(H) < 2 or len(L) < 2: return "FLAT"
    return "BULL" if H[-1][1] > H[-2][1] and L[-1][1] > L[-2][1] else \
           "BEAR" if H[-1][1] < H[-2][1] and L[-1][1] < L[-2][1] else "FLAT"

class Sym:
    def __init__(s, sym):
        s.sym, s.b5, s.cur = sym, [], None        # 5m bars + building bar
        s.pend = None                             # pending box (Step3 done)
        s.sweep = None                            # (bar_idx, extreme, dir)
        s.stat = dict(n=0)                        # counters

class K1Champion(QCAlgorithm):
    def Initialize(self):
        self.SetStartDate(2023, 1, 1); self.SetEndDate(2025, 12, 31)  # full years
        self.SetCash(100)                                             # <- your balance
        self.SetBrokerageModel(BrokerageName.Binance, AccountType.Margin)
        self.SetTimeZone("Utc"); self.UniverseSettings.Resolution = Resolution.Minute
        self.S = {}; self.secs = {}
        for c in COINS:
            try: sec = self.AddCryptoFuture(c, Resolution.Minute, Market.Binance, True, 1)
            except Exception: sec = self.AddCrypto(c, Resolution.Minute, Market.Binance)
            sec.SetSlippageModel(ConstantSlippageModel(0))
            self.S[c] = Sym(c); self.secs[c] = sec.Symbol
        self.seat = None            # dict of the single open position
        self.shadow = None          # 0.0x skipped trap (updates streak)
        self.streak = 0             # real-loss streak (R <= -0.5)
        self.peak, self.maxdd = 100.0, 0.0
        self.trade_log = []
        self.SetWarmUp(0)           # history preloaded below instead
        for c in COINS:             # 30d of 5m history = causal structure warmup
            h = self.History(self.secs[c], timedelta(days=30), Resolution.Minute)
            if h is not None and not h.empty:
                self._feed_hist(c, h)

    # ---------- data plumbing: minute -> closed 5m bars ----------
    def _push5(self, c, bar):
        S = self.S[c]; S.b5.append(bar)
        if len(S.b5) > 9000: S.b5 = S.b5[-9000:]
        self._on5(c, bar)

    def _feed_hist(self, c, h):
        agg = {}
        for t, r in h.iterrows():
            tt = t[0] if isinstance(t, tuple) else t
            k = tt.replace(minute=tt.minute - tt.minute % 5, second=0)
            if k not in agg: agg[k] = Bar(k, r.open, r.high, r.low, r.close)
            b = agg[k]; b.h = max(b.h, r.high); b.l = min(b.l, r.low); b.c = r.close
        bars = [agg[k] for k in sorted(agg)][:-1]      # drop partial last bar
        self.S[c].b5 = bars[-9000:]
        for b in bars: self._scan(c, b, live=False)    # warm structure only

    def OnData(self, data):
        for c in COINS:
            sy = self.secs[c]
            if sy not in data or data[sy] is None: continue
            d, S = data[sy], self.S[c]
            if S.cur is None or d.Time >= S.cur.t + timedelta(minutes=5):
                if S.cur is not None: self._push5(c, S.cur)
                t0 = d.Time.replace(second=0) - timedelta(minutes=d.Time.minute % 5)
                S.cur = Bar(t0, d.Open, d.High, d.Low, d.Close)
            else:
                S.cur.h = max(S.cur.h, d.High); S.cur.l = min(S.cur.l, d.Low); S.cur.c = d.Close
        pv = self.Portfolio.TotalPortfolioValue
        self.peak = max(self.peak, pv)
        self.maxdd = max(self.maxdd, (self.peak - pv) / self.peak if self.peak else 0)

    # ---------- ICT state machine (dir=+1 long / -1 short, mirrored) ----------
    def _on5(self, c, bar):
        self._manage_shadow(c, bar)   # skipped traps resolve & update streak
        self._manage(c, bar)          # exits/BE/trail BEFORE any new signal
        self._scan(c, bar, live=True)

    def _manage_shadow(self, c, bar):
        sh = self.shadow
        if sh is None or sh["sym"] != c: return
        d, e, r = sh["dir"], sh["entry"], sh["risk"]
        hit_stop = (bar.l <= sh["sl"]) if d > 0 else (bar.h >= sh["sl"])
        hit_tgt = sh["target"] and ((bar.h >= sh["target"]) if d > 0 else (bar.l <= sh["target"]))
        if not (hit_stop or hit_tgt): return
        xp = sh["sl"] if hit_stop else sh["target"]
        R = d * (xp - e) / r
        self.streak = self.streak + 1 if R <= -0.5 else 0
        self.shadow = None

    def _scan(self, c, bar, live):
        S = self.S[c]
        if len(S.b5) < 300: return
        b15, b60, b4 = resample(S.b5, 3), resample(S.b5, 12), resample(S.b5, 48)
        if len(b15) < 60 or len(b60) < 30 or len(b4) < 15: return
        H15, L15 = swings(b15)
        if len(H15) < 3 or len(L15) < 3: return
        i = len(b15) - 1
        for d in (1, -1):             # evaluate both directions, universal rules
            self._dir_scan(S, b15, H15, L15, i, d, live, b60, b4)

    def _dir_scan(self, S, b15, H, L, i, d, live, b60, b4):
        key = (S.sym, d)
        if getattr(S, "pend", None) and S.pend["dir"] == d:
            p = S.pend                # Step4: box expires after 96x15m or break of stop
            if i - p["born"] > 96 or (d > 0 and b15[-1].l < p["sl"]) or \
               (d < 0 and b15[-1].h > p["sl"]): S.pend = None
            return
        sw = getattr(S, "sweep", None)
        # Step 1: sweep of last confirmed swing extreme, close back inside
        if not sw or sw[2] != d:
            ext = L[-1][1] if d > 0 else H[-1][1]
            b = b15[-1]
            swept = (b.l < ext and b.c > ext) if d > 0 else (b.h > ext and b.c < ext)
            if swept: S.sweep = (i, b.l if d > 0 else b.h, d)
            return
        if i - sw[0] > 24: S.sweep = None; return
        # Step 2: MSS = 15m close through the nearest counter swing
        ctr = [p for _, p in (H if d > 0 else L) if (p < b15[-1].c if d > 0 else p > b15[-1].c)]
        if not ctr: return
        level = min(ctr) if d > 0 else max(ctr)
        if not ((d > 0 and b15[-1].c > level) or (d < 0 and b15[-1].c < level)): return
        # Step 3: box = sweep extreme .. MSS level; trigger at seam, depth mode 0.35
        ext = sw[1]; risk = abs(level - ext)
        if risk <= 0: S.sweep = None; return
        entry = level                  # Step4 = fresh touch of the seam (surface)
        cur = b15[-1].c
        rp = risk / entry * 100
        if rp < MIN_RISK * 100: S.sweep = None; return     # anchored box floor 0.20%
        # causal targets: first opposing 4H swing beyond price
        H4, L4 = swings(b4)
        tg = None
        cand = [p for _, p in (H4 if d > 0 else L4) if (p > entry if d > 0 else p < entry)]
        if cand: tg = min(cand) if d > 0 else max(cand)
        tgtR = abs(tg - entry) / risk if tg else None
        if tgtR is not None and tgtR < 2.0: S.sweep = None; return   # min target gate
        parts = [(.35 <= rp <= .85), (flow(b4) == ("BULL" if d > 0 else "BEAR")),
                 (flow(b60) == ("BULL" if d > 0 else "BEAR")),
                 (tgtR is not None and 3.0 <= tgtR < 6.0), (.40 <= rp <= .70)]
        sc = sum(parts)
        g = classify_v70(rp, sc, self.streak)
        S.pend = {"dir": d, "entry": entry, "sl": ext, "risk": risk, "born": i,
                  "grade": g, "score": sc, "tgtR": tgtR, "target": tg,
                  "f4": flow(b4), "f1": flow(b60), "rp": rp}
        S.sweep = None
        if live: self._maybe_enter(S)

    def _maybe_enter(self, S):
        if self.seat is not None or self.shadow is not None or S.pend is None: return
        p, eq = S.pend, self.Portfolio.TotalPortfolioValue
        if p["grade"] in SKIP70:      # 0.0x: shadow-track, streak still learns
            self.shadow = {"sym": S.sym, "dir": p["dir"], "entry": p["entry"],
                           "sl": p["sl"], "risk": p["risk"], "target": p["target"],
                           "grade": p["grade"], "t0": self.Time}
            S.pend = None
            return
        cur = S.b5[-1].c
        touched = (cur <= p["entry"]) if p["dir"] > 0 else (cur >= p["entry"])
        if not touched and abs(cur - p["entry"]) / p["entry"] > 0.002: return
        lev, cap = CAPS70[p["grade"]]
        rf = p["risk"] / p["entry"]
        notional = min(eq * lev / (1 + lev * FEE), eq * cap / max(rf + 2 * FEE, 1e-9))
        mn = (0.001 * p["entry"] if S.sym == "BTCUSDT" else
              0.01 * p["entry"] if S.sym == "ETHUSDT" else 5.0)   # Binance MIN_NOTIONAL
        if notional < mn: return                                  # legal rejection
        qty = notional / p["entry"] * p["dir"]
        tk = self.MarketOrder(self.secs[S.sym], qty, tag=p["grade"])
        stop = self.StopMarketOrder(self.secs[S.sym], -qty, p["sl"], tag="STOP_MARKET")
        self.seat = {"sym": S.sym, "dir": p["dir"], "entry": p["entry"], "sl": p["sl"],
                     "risk": p["risk"], "qty": qty, "grade": p["grade"], "score": p["score"],
                     "t0": self.Time, "stop_id": stop.OrderId, "be": False, "trail": False,
                     "target": p["target"], "mfe": 0.0, "mae": 0.0, "bars": 0,
                     "leg": f"{p['grade']}/{p['score']} f4={p['f4']} f1={p['f1']} rp={p['rp']:.2f}%"}
        if LOG_TRADES:
            self.Debug(f"ENTRY {S.sym} {p['grade']} sc={p['score']} lev={lev} N={notional:.1f}")

    # ---------- position management on every closed 5m bar ----------
    def _manage(self, c, bar):
        st = self.seat
        if st is None or st["sym"] != c: 
            if st is None:                # seat free: allow any pending to trigger
                for cc in COINS:
                    if self.S[cc].pend: self._maybe_enter(self.S[cc])
            return
        st["bars"] += 1; d, e, r = st["dir"], st["entry"], st["risk"]
        fav = ((bar.h - e) if d > 0 else (e - bar.l)) / r
        adv = ((bar.l - e) if d > 0 else (e - bar.h)) / r
        st["mfe"], st["mae"] = max(st["mfe"], fav), min(st["mae"], adv)
        hit_stop = (bar.l <= st["sl"]) if d > 0 else (bar.h >= st["sl"])
        if hit_stop: return self._close("STOP_BLUE" if not st["be"] else "SHIELD_BE")
        if st["target"] and ((bar.h >= st["target"]) if d > 0 else (bar.l <= st["target"])):
            return self._close("TARGET_REJECTION")
        if not st["be"] and fav >= 1.0:                       # BREAKEVEN +1.0R (anchored)
            be = e * (1 + d * 2 * STRUCT)
            if (d > 0 and be > st["sl"]) or (d < 0 and be < st["sl"]):
                self._move_stop(be); st["be"] = True
                self.Debug(f"BE ARMED {c} -> {be:.6g}")
        if st["be"] and not st["trail"] and fav >= 2.5: st["trail"] = True
        if st["trail"]:                                       # SWING_TRAIL on 15m swings
            b15 = resample(self.S[c].b5, 3); H, L = swings(b15)
            if d > 0 and L: 
                ns = L[-1][1]
                if ns > st["sl"]: self._move_stop(ns)
            if d < 0 and H:
                ns = H[-1][1]
                if ns < st["sl"]: self._move_stop(ns)

    def _move_stop(self, px):
        st = self.seat
        for o in self.Transactions.GetOpenOrders(self.secs[st["sym"]]):
            if o.Id == st["stop_id"]: o.Cancel()
        tk = self.StopMarketOrder(self.secs[st["sym"]], -st["qty"], px, tag="STOP_MARKET")
        st["sl"], st["stop_id"] = px, tk.OrderId

    def _close(self, reason):
        st = self.seat
        self.Liquidate(self.secs[st["sym"]], tag=reason)
        for o in self.Transactions.GetOpenOrders(self.secs[st["sym"]]): o.Cancel()
        # R from last known excursion close is approximated in OnOrderEvent;
        self._pending_reason = reason

    def OnOrderEvent(self, ev):
        if ev.Status != OrderStatus.Filled or self.seat is None: return
        if ev.Symbol != self.secs[self.seat["sym"]]: return
        if ev.Direction == (OrderDirection.Sell if self.seat["dir"] > 0 else OrderDirection.Buy) \
           and abs(ev.FillQuantity) >= abs(self.seat["qty"]) * 0.99 and ev.OrderId != self.seat.get("entry_id"):
            pass  # position close booked below via Liquidate fills
        if getattr(self, "_pending_reason", None) and ev.FillPrice:
            st = self.seat
            R = st["dir"] * (ev.FillPrice - st["entry"]) / st["risk"]
            pnl = st["dir"] * (ev.FillPrice - st["entry"]) * abs(st["qty"]) \
                  - FEE * 2 * abs(st["qty"]) * st["entry"]
            self.streak = self.streak + 1 if R <= -0.5 else 0
            self.trade_log.append((str(self.Time), st["sym"], st["grade"], round(R, 2),
                                   round(pnl, 2), self._pending_reason, round(st["mfe"], 2),
                                   round(st["mae"], 2), st["bars"]))
            if LOG_TRADES:
                self.Debug(f"EXIT {st['sym']} R={R:+.2f} pnl={pnl:+.2f} streak={self.streak}")
            self.seat, self._pending_reason = None, None

    def OnEndOfAlgorithm(self):
        n = len(self.trade_log)
        net = sum(x[4] for x in self.trade_log)
        wins = [x for x in self.trade_log if x[4] > 0]
        gp = sum(x[4] for x in wins); gl = -sum(x[4] for x in self.trade_log if x[4] <= 0)
        self.Debug(f"=== K1 PORT RESULT: trades={n} net={net:+.2f} "
                   f"WR={(len(wins)/n*100 if n else 0):.1f}% PF={(gp/gl if gl else 0):.3f} "
                   f"MaxDD={self.maxdd*100:.1f}% ===")
        if LOG_TRADES:                     # capped: Free log quota is 10KB
            for t in self.trade_log[:30]: self.Debug(str(t)[:190])
