# Code Extracts — Halal Spot Champion (`x2_s3fast24` / `RB` / `v60-final`)

All extracts below are copied verbatim with exact line numbers from the active repository checkout on branch `arena/18f75fe9-trading-bot` (`HEAD = 02cbea5f51cd04983f677878b10bdcef7d91816d`).

---

## 1. `v60_lab` Wrapper, Fill-Model Monkey-Patch, and Frozen `x2_s3fast24` Preset

**File:** `بوت الاستثمار/v60_lab/engine_v60.py` (Lines 107–288)

```python
   107  def _install_fill_model(S, fill_model: str, ticks: dict | None):
   108      """Monkey-patch `S.ICT3RBrain._seek_fill` ONLY to swap the touch
   109      condition `l > _v52_lvl` for the requested fill rule. Under
   110      fill_model == 'touch' we leave the engine untouched so bit-for-bit
   111      parity with preserved v58 books is guaranteed by construction."""
   112      orig = getattr(S.ICT3RBrain, "_v60_orig_seek_fill", None)
   113      if orig is None:
   114          orig = S.ICT3RBrain._seek_fill
   115          S.ICT3RBrain._v60_orig_seek_fill = orig
   116      if fill_model == "touch":
   117          S.ICT3RBrain._seek_fill = orig
   118          return
   119  
   120      def _patched(self, o, h, l, c, idx, time, fresh=()):
   121          s = self.setup
   122          if s is not None and idx > s.gate_idx:
   123              # compute the exact limit price the engine will test
   124              lvl = s.order_px
   125              if ((S.V52_MODE in S._V52_DEPTH_MODES or self._v57_depth_on())
   126                      and s.green is not None):
   127                  dep = (S.V55_DEPTH if S.V52_MODE not in S._V52_DEPTH_MODES
   128                         else S.V52_DEPTH)
   129                  if (S.V58_MODE in S._V58_SEAT and S.V58_SEAT_DEPTH
   130                          and self.symbol.startswith(S.V58_SEAT_COINS)):
   131                      dep = max(dep, S.V58_SEAT_DEPTH)
   132                  lim = s.green.y_top - dep * s.green.height
   133                  if lim < lvl and lim > s.order_stop:
   134                      lvl = lim
   135              ok = True
   136              if fill_model == "through_1bp":
   137                  ok = (l <= lvl * (1.0 - 0.0001))
   138              elif fill_model == "through_tick":
   139                  tk = (ticks or {}).get(self.symbol.replace("_5m", ""), 0.0)
   140                  ok = (l <= lvl - tk) if tk > 0 else (l < lvl)
   141              elif fill_model == "close_confirm":
   142                  ok = (l <= lvl) and (c >= lvl)
   143              else:
   144                  raise ValueError(f"unknown fill_model {fill_model}")
   145              if not ok and l <= lvl:
   146                  # bar touched lvl under optimistic rule, but failed our
   147                  # stricter fill rule -> pretend the wick stopped 1e-9 above
   148                  # lvl for the fill test ONLY, while still letting structure-
   149                  # death (`c < s.order_stop`) run normally.
   150                  if c < s.order_stop:
   151                      return orig(self, o, h, l, c, idx, time, fresh)
   152                  self.cnt("v60_fill_rejected_" + fill_model)
   153                  return
   154          return orig(self, o, h, l, c, idx, time, fresh)
   155  
   156      S.ICT3RBrain._seek_fill = _patched
...
   255  # ---- frozen preset: x2_s3fast24 EXACTLY as the preserved v58 books
   256  # were generated: lab_v50_tournament.apply (SHIPPED + arm knobs) with
   257  # lab_v58_tournament.apply58 on top. Replicated knob for knob. --------
   258  def _x2_globals():
   259      import lab_v37_anti_fragile as L37
   260      g = dict(L37.SHIPPED)
   261      g.update({
   262          "CAPITAL": 100.0, "FULL_100_DEPLOY": True, "MAX_OPEN_POSITIONS": 1,
   263          "V43_POST3R_MODE": "off", "V44_PARTIAL_3R_FRAC": 0.0,
   264          "V44_RUNNER_POST3R_MODE": "off", "V44_EXIT_BRAIN_MODE": "off",
   265          "V45_BRAIN_MODE": "off", "V46_BRAIN_MODE": "off",
   266          "V47_MODE": "off", "V48_MODE": "off", "V49_MODE": "off",
   267          "V50_MODE": "p1_knife", "V50_X": -0.25,
   268          "V50_SHIELD_X": -0.30, "V50_KNIFE_X": -0.65,
   269          "V49_CAP": 4.0, "V49_BOX_HOURS": 24.0, "V49_BOX_TOL": 0.0025,
   270          "V48_X": -0.20, "V47_X1": 1.0, "V47_X2": 1.5,
   271          "V47_RAISE_AT": 4.0, "V47_COOLDOWN_H": 8.0,
   272          "SLIPPAGE_BPS": 0.0, "EXIT_SLIPPAGE_BPS": 0.0,
   273          "V52_MODE": "m5_kz", "V52_DEPTH": 0.35,
   274          "V53_MODE": "off", "V54_MODE": "off", "V55_MODE": "off", "V56_MODE": "off",
   275          "V57_MODE": "u1_stop_streak", "V58_MODE": "x2_s3_fast24",
   276      })
   277      return g
   278  
   279  
   280  CONFIG_X2_S3FAST24 = {
   281      "capital": 100.0, "warmup_days": 60, "fee_bps": 10,
   282      "slippage_bps": 0, "fill_model": "touch",
   283      "engine_globals": _x2_globals(),
   284  }
```

---

## 2. Sealed-Window Guard (`B_sealed` = 2022)

**File:** `بوت الاستثمار/v60_lab/guard.py` (Lines 1–24)

```python
     1  """Spec 0.1 & 0.2 — hard guard keeping B_sealed (2022-01-01..2022-12-31)
     2  untouched until Phase 4 single-shot evaluation."""
     3  from __future__ import annotations
     4  import pandas as pd
     5  
     6  B_SEALED = (pd.Timestamp("2022-01-01", tz="UTC"),
     7              pd.Timestamp("2022-12-31 23:59:59", tz="UTC"))
     8  
     9  
    10  class SealedWindowViolation(RuntimeError):
    11      pass
    12  
    13  
    14  def assert_window_allowed(t0, t1, *, unseal_B: bool = False, caller: str = ""):
    15      s0 = pd.Timestamp(t0); s1 = pd.Timestamp(t1)
    16      s0 = s0.tz_localize("UTC") if s0.tzinfo is None else s0.tz_convert("UTC")
    17      s1 = s1.tz_localize("UTC") if s1.tzinfo is None else s1.tz_convert("UTC")
    18      if s0 <= B_SEALED[1] and s1 >= B_SEALED[0] and not unseal_B:
    19          raise SealedWindowViolation(
    20              f"REFUSED ({caller}): window [{s0} .. {s1}] overlaps B_sealed "
    21              f"[2022-01-01 .. 2022-12-31]. B_sealed may be opened ONCE in "
    22              f"Phase 4 on the single frozen configuration (spec 0.2)."
    23          )
    24      return s0, s1
```

---

## 3. Entry State Machine (`WAIT_ANCHOR` -> `WAIT_BOS` -> `WAIT_SETUP` -> `WAIT_RETRACE`)

**File:** `بوت الاستثمار/strategy_v36_ict_champion.py` (Lines 2355–2429, 2522–2628, 2680–2692)

```python
  2355      def _seek_anchor(self, o, h, l, c, idx, time):
  2356          if not self._purple_ok():
  2357              return
  2358          if self.board != "GREEN":
  2359              self.cnt("anchor_board_red")
  2360              return
  2361          if not self._in_discount(c):
  2362              self.cnt("anchor_premium_skip")
  2363              return
  2364  
  2365          # (a) blue-box sweep: wick into liquidity, body closes back —
  2366          # True Structural Swing only (wave must have left a gap+broke red)
  2367          for b in reversed(self.exec_canvas.structural_blues()):
  2368              if b.wick_swept_down_by(l, c):
  2369                  self.anchor = {"idx": idx, "time": time,
  2370                                 "sweep_low": l,
  2371                                 "floor": b.y_bottom, "box": b}
  2372                  self.state = "WAIT_BOS"
  2373                  self.cnt("anchor_blue_sweep")
  2374                  return
  2375          # (b) tap of a drawn green/yellow box in the discount half —
  2376          # SPEC: only in a strong bull run (4H BOS continuation state);
  2377          # in rebounds/chop the only valid anchor is a blue sweep
  2378          if self.board_mode != "BOS_CONTINUATION":
  2379              self.cnt("anchor_tap_needs_bos_state")
  2380              return
  2381          for box in list(self.exec_canvas.greens) + \
  2382                  list(self.exec_canvas.yellows_b):
  2383              if box.state != "ACTIVE":
  2384                  continue
  2385              if l <= box.y_top and c >= box.y_bottom:
  2386                  self.anchor = {"idx": idx, "time": time,
  2387                                 "sweep_low": l,
  2388                                 "floor": box.y_bottom, "box": box}
  2389                  self.state = "WAIT_BOS"
  2390                  self.cnt("anchor_box_tap")
  2391                  return
...
  2522          best = None
  2523          for g, y in self.exec_canvas.pairs:
  2524              if g.state != "ACTIVE" or y.state != "ACTIVE":
  2525                  continue
  2526              if y.start_idx < lo or y.start_idx > hi:
  2527                  continue
  2528              if not fresh_ok and y.time is not None \
  2529                      and self.last_loss_time is not None \
  2530                      and y.time <= self.last_loss_time:
  2531                  continue
  2532              best = (g, y)
  2533              break
...
  2545          entry = min(g.y_top, y.y_bottom)
...
  2553          if purple is not None and entry > purple.mid:
  2554              entry = min(g.y_top, purple.mid)
  2555          if purple is not None:
  2556              assert entry <= purple.mid, \
  2557                  "FATAL: Cannot buy in Premium above PurpleBox.mid!"
  2558          if entry <= g.y_bottom:
  2559              # whole OB sits in Premium -> reject, no loophole
  2560              self.cnt("reject_premium_ob")
  2561              return
  2562          stop = min(g.y_bottom, a["sweep_low"])
  2563          # L2: RiskHeight capped by the green box itself
  2564          if STOP_CAP and stop < entry - g.height:
  2565              stop = entry - g.height
...
  2574          _ltf_risk = entry - stop
  2575          _need_htf = (STOP_SOURCE == "htf"
  2576                       or (STOP_SOURCE == "hybrid"
  2577                           and _ltf_risk <= 2 * COST * entry))
...
  2614          _floor = (RISK_FLOOR_PCT / 100.0 * entry
  2615                    if RISK_FLOOR_STAGE == "both" else COST * entry)
  2616          if risk <= _floor:
  2617              self.cnt("reject_risk_below_one_fee")
  2618              return
  2619          # ---- 3R visual gate: 4H wall vs open sky ----------------
  2620          wall_s = self.struct_canvas.nearest_ceiling(entry)  # 4H ceiling
  2621          if wall_s is not None and (wall_s.y_bottom - entry) < MIN_R * risk:
  2622              self.cnt("reject_wall_within_3r")
  2623              return
...
  2680          self.setup = Setup(
  2681              anchor_idx=a["idx"], sweep_low=a["sweep_low"],
  2682              bos_idx=bos["idx"], bos_red=bos["red"],
  2683              wave_low=bos["wave_low"], green=g, yellow=y,
  2684              entry=entry, stop=stop, risk=risk,
  2685              gate_idx=max(bos["idx"], y.start_idx, g.start_idx),
  2686              wall=wall_s,
  2687              purple_mid=purple.mid if purple is not None else float("nan"),
  2688              seam_px=seam_px, old_stop_px=stop, H=H,
  2689              order_px=order_px, order_stop=order_stop, arm=arm)
  2690          self.state = "WAIT_RETRACE"
  2691          self.cnt("setup_drawn")
```

---

## 4. Limit Fill, `V52_DEPTH=0.35` OB-Depth Pricing, `V57` 24h Timeout, and Entry Execution

**File:** `بوت الاستثمار/strategy_v36_ict_champion.py` (Lines 3074–3136, 3369–3446)

```python
  3074          # v57 u2/u5: resting limit setup expires if unfilled after N hours
  3075          if V57_MODE in _V57_TOUT and time is not None and s.green is not None \
  3076                  and getattr(s.green, "time", None) is not None:
  3077              if (time - s.green.time).total_seconds() / 3600.0 > _V57_TOUT[V57_MODE]:
  3078                  self.cnt("v57_setup_timeout"); self._reset_setup(); return
  3079          # Step 3 — Price Retracement & Limit Order Execution
  3080          # SPEC: strictly idx > gate_idx so a bar never fills its own setup.
  3081          # Blind resting limit: if low touches order_px, the exchange fills
  3082          # at order_px (v29: equals seam under "seam", sweep_low under A/B/C,
  3083          # 50% under D).
  3084          _v52_lvl = s.order_px
  3085          if ((V52_MODE in _V52_DEPTH_MODES or self._v57_depth_on())
  3086                  and s.green is not None):
  3087              _dep = V55_DEPTH if V52_MODE not in _V52_DEPTH_MODES else V52_DEPTH
  3088              if (V58_MODE in _V58_SEAT and V58_SEAT_DEPTH
  3089                      and self.symbol.startswith(V58_SEAT_COINS)):
  3090                  _dep = max(_dep, V58_SEAT_DEPTH)
  3091              _lim = s.green.y_top - _dep * s.green.height
  3092              if _lim < _v52_lvl and _lim > s.order_stop:
  3093                  _v52_lvl = _lim
  3094          if l > _v52_lvl:
  3095              return
  3096          if _v52_lvl < s.order_px:
  3097              self.cnt("v52_depth_improved")
...
  3126          # v52 m4/m5: Asian Dead-Zone Skip (00:00..04:00 UTC) at fill moment
  3127          if V52_MODE in _V52_KZ_MODES and time is not None:
  3128              if 0 <= int(time.hour) < 4:
  3129                  self.cnt("v52_deadzone_skip")
  3130                  return
  3131          fill_px = _v52_lvl
...
  3376          if self.pool.open_count() >= MAX_OPEN_POSITIONS:
  3377              self.cnt("blocked_max_positions")
  3378              self._reset_setup()
  3379              return
  3380          # Step 5 — Capital Deployment
  3381          if SIZING == "risk":
  3382              # v30 M3b: fixed dollar risk R_DOLLAR = CAPITAL * RISK_PCT.
  3383              # The gross loss per unit at the stop is
  3384              #   fill_px*(1+COST) - stop_px*(1-COST) = risk + COST*(fill+stop)
  3385              # so qty * unit_loss = R_DOLLAR -> every stop-out costs the
  3386              # SAME dollar amount regardless of whether risk_pct is 0.25%
  3387              # or 4%. Capped at FULL_DEPLOY_CAP * cash so spot never borrows.
  3388              r_dollar = CAPITAL * RISK_PCT
  3389              unit_loss = fill_px * (1 + COST) - stop_px * (1 - COST)
  3390              notional = (r_dollar * fill_px / unit_loss
  3391                          if unit_loss > 0 else 0.0)
  3392              cap = self.pool.cash * FULL_DEPLOY_CAP / (1 + COST)
  3393              if notional > cap:
  3394                  notional = cap
  3395                  self.cnt("v30_risk_size_capped")
  3396          elif FULL_100_DEPLOY:
  3397              notional = self.pool.cash / (1 + COST)
  3398          else:
  3399              notional = self.pool.alloc()
  3400          if notional < 5.0:
  3401              self.cnt("skip_no_cash")
  3402              return
  3403          fee_in = notional * COST
  3404          if not self.pool.take(notional + fee_in):
  3405              self.cnt("skip_no_cash")
  3406              return
```

---

## 5. `V50` `p1_knife` Exit Rules (`V50_KNIFE_SCRATCH` & `V50_FLOOR_EXEC`), Shield, Lock, Trail, and Double-Slippage Exit Accounting

**File:** `بوت الاستثمار/strategy_v36_ict_champion.py` (Lines 555–573, 3558–3590, 3695–3852, 3912–3940, 5176–5185)

```python
   555  # Every stop-like exit reason in the engine (wick, close-honoured, BE,
   556  # shield BE, structural trail, floor). Target/EOD exits are NOT market
   557  # stops: TARGET_REJECTION is a limit-side rejection close, END_OF_DATA is
   558  # valuation. Kept explicit so an audit can read the exact set.
   559  EXIT_SLIP_REASONS = frozenset({
   560      "EMERGENCY_STOP", "STOP_BLUE", "BREAKEVEN", "SHIELD_BE",
   561      "STRUCT_PROFIT", "PROFIT_FLOOR_3R",
   562      "V43_GIVEBACK", "V43_CHOCH_15M", "V43_CHOCH_1H", "V43_STALL",
   563      "V44_15M_CHOCH", "V44_1H_CHOCH", "V44_4H_RED_REJECT", "V44_RUNNER_BE3R",
   564      "V45_FAIL_START", "V45_CHOCH_LOCK", "V45_MOMENTUM_GIVE",
   565      "V45_UPPER_REJ", "V45_BE_LOCK",
   566      "V46_SWING_BREAK", "V46_FAILED_BOUNCE", "V46_STALL_DROP", "V46_BE_LOCK",
   567      "V47_EARLY_INVALID", "V47_NO_FOLLOW", "V47_TRAIL_25",
   568      "V48_15M_INVALID", "V48_EXEC_INVALID", "V48_1H_CHOCH",
   569      "V49_2CLOSE", "V49_15M_CHOCH",
   570      "V50_FLOOR_EXEC", "V50_FLOOR_SHIELD", "V50_KNIFE_SCRATCH",
   571      "V53_TIME_DECAY",
   572  })
...
  3558          # v50 S3: intrabar knife scratch on FIRST 5m bar ONLY, before
  3559          # original stop can take -1M. Limit fill had already happened on a
  3560          # prior bar; this bar opened clean and plunged past -0.65M. Strictly
  3561          # causal: stop-market resting at px(-0.65) fills as price crosses it
  3562          # on the way to orig_stop (unless the bar gapped open below it, in
  3563          # which case fill at open `o` — honest gap slippage).
  3564          if (V50_MODE in ("s3_knife", "p1_knife")
  3565                  and not self._v50_5m1_done and not self.shielded
  3566                  and not self.ratchet and self.entry_px > 0):
  3567              self._v50_5m1_done = True
  3568              kpx = self._v45_px(V50_KNIFE_X)
  3569              if kpx > self.stop_px and l <= kpx:
  3570                  fill = min(float(o), kpx)   # gap-open below kpx -> worse fill
  3571                  self.v47_fires["v50_knife"] = self.v47_fires.get("v50_knife", 0) + 1
  3572                  self._exit(fill, idx, time, "V50_KNIFE_SCRATCH")
  3573                  return
  3574          # Step 6 — Active Trade Management: stop loss first (pessimistic)
  3575          # v32 PILLAR 2 (CLOSE_BASED_SHIELD): an *elevated* stop (anything
  3576          # above orig_stop_px - BE, SHIELD_BE, structural trail, +3R floor)
  3577          # is honoured on an EXEC-TF CLOSE, not a 5m wick; the original
  3578          # structural stop keeps its instant wick defence via
  3579          # EMERGENCY_WICK_STOP so real crashes still exit immediately.
  3580          if CLOSE_BASED_SHIELD and self.stop_px > self.orig_stop_px + 1e-12:
  3581              if EMERGENCY_WICK_STOP and l <= self.orig_stop_px:
  3582                  self._exit(self.orig_stop_px, idx, time, "EMERGENCY_STOP")
  3583                  return
  3584              if not exec_close or c > self.stop_px:
  3585                  pass                    # wick dipped below BE/trail -> hold
  3586              else:
  3587                  self._exit(c, idx, time, self._stop_reason())
  3588                  return
  3589          elif l <= self.stop_px:
  3590              self._exit(self.stop_px, idx, time, self._stop_reason())
  3591              return
...
  3695          # ---- v50 P1: exec-TF close-honoured loss floor (RAISES stop_px) -
  3696          # Why v48/v49 bled: market-selling AT `c` when c < px(-0.20) pays
  3697          # the whole candle tail (-0.55M average) AND scratches rebounds.
  3698          # Here an exec-TF close below GreenBox.bottom ONLY raises stop_px
  3699          # to max(stop_px, px(V50_X)) — price is ABOVE px(V50_X) when armed
  3700          # gently (else exit honestly at `c`), and any rebound rides free!
  3701          if (V50_MODE in ("p1_floor", "p1_combo", "p1_knife") and exec_close
  3702                  and not self.shielded and not self.ratchet
  3703                  and self.green_bottom > 0 and c < self.green_bottom):
  3704              fpx = self._v45_px(V50_X)
  3705              if c <= fpx:
  3706                  self.v47_fires["v50_floor"] = self.v47_fires.get("v50_floor", 0) + 1
  3707                  self._exit(c, idx, time, "V50_FLOOR_EXEC")
  3708                  return
  3709              if fpx > self.stop_px:
  3710                  self.stop_px = fpx
  3711                  self._v50_armed = "V50_FLOOR_EXEC"
  3712                  self.v47_fires["v50_floor_arm"] = self.v47_fires.get("v50_floor_arm", 0) + 1
...
  3764          lock_line = self.lock_line
  3765          if not self.ratchet and c >= lock_line:
  3766              self.ratchet = True
  3767              if V58_MODE in _V58_LOCK25 and self.risk > 0:
  3768                  _l25 = (self.entry_px * (1 + COST) + 2.5 * self.risk) / (1 - COST)
  3769                  self.stop_px = max(self.stop_px, _l25)
  3770              else:
  3771                  self.stop_px = max(self.stop_px, lock_line)
...
  3912      def _exit(self, px, idx, time, reason):
  3913          # v30 REALISM: a stop / BE / floor / trail exit is a market order
  3914          # triggered when price trades through the stop, so it fills WORSE
  3915          # than `px` by EXIT_SLIP. Limit-entry slippage is charged via COST.
  3916          if EXIT_SLIP > 0 and reason in EXIT_SLIP_REASONS:
  3917              px = px * (1.0 - EXIT_SLIP)
  3918          gross_leg = self.qty * px
  3919          fee_out = gross_leg * COST
  3920          proceeds = gross_leg - fee_out
  3921          self.pool.give(proceeds)
...
  5176          FEE = 0.001  # keep 0.1% spot fee invariant
  5177          # Realism: add slippage per side on top of FEE; also honour explicit exit-slip knob
  5178          COST = FEE + (float(SLIPPAGE_BPS) / 10000.0)
  5179          V45_COST = COST
  5180          EXIT_SLIP = max(float(SLIPPAGE_BPS), float(EXIT_SLIPPAGE_BPS)) / 10000.0
```

> **Note on Double-Counted Exit Slippage in `RB` (`slippage_bps=2`, `fee_bps=10`):**
> `engine_v60.py` sets `SLIPPAGE_BPS = 2.0` and `EXIT_SLIPPAGE_BPS = 2.0`. Inside `run()`, `COST = 0.001 + 0.0002 = 0.0012` (12 bps) is deducted on **both** entry (`fee_in = notional * COST`) and exit (`fee_out = gross_leg * COST`), charging 4 bps round-trip slippage even on limit fills (`through_1bp`). In addition, `EXIT_SLIP = 0.0002` (2 bps) haircuts `px = px * (1 - 0.0002)` on every stop-like exit in `EXIT_SLIP_REASONS`, bringing total round-trip friction on market/stop exits to **26 bps** (20 bps fee + 6 bps slippage) instead of 24 bps.

---

## 6. `V57_MODE = "u1_stop_streak"` and `V58_MODE = "x2_s3_fast24"` Cooldown / Streak Logic

**File:** `بوت الاستثمار/strategy_v36_ict_champion.py` (Lines 3102–3125, 3960–4010)

```python
  3102          # v55 s3: box cooldown lasts only 48h (v58 x2/x5: 24h), not forever
  3103          if ((V55_MODE in ("s3_unfreeze", "s5_synergy")
  3104                  or V58_MODE in _V58_S3FAST)
  3105                  and self._v49_cooled and time is not None):
  3106              _cd_h = 24.0 if V58_MODE in _V58_S3FAST else V55_COOL_HOURS
  3107              self._v49_cooled = [x for x in self._v49_cooled
  3108                                  if (time - x[0]).total_seconds() / 3600.0 <= _cd_h]
  3109          if (V49_MODE in ("c4_boxcool", "c6_combo")
  3110                  or V55_MODE in ("s3_unfreeze", "s5_synergy")
  3111                  or V58_MODE in _V58_S3FAST) and time is not None:
  3112              for ct, cb, ctop in self._v49_cooled:
  3113                  if (time - ct).total_seconds() / 3600.0 <= V49_BOX_HOURS:
  3114                      tol = _v52_lvl * V49_BOX_TOL
  3115                      if (s.green.y_bottom <= ctop + tol
  3116                              and s.green.y_top >= cb - tol):
  3117                          self.cnt("v49_box_cooled")
  3118                          self._reset_setup()
  3119                          return
...
  3961          # v55/v57/v58: update per-coin true-stop streak & s3 cooled boxes
  3962          # v57 u1/u5: ONLY a real full stop (STOP_BLUE / EMERGENCY_STOP, or R<-0.80)
  3963          # increments the streak — P1/knife scratches (-0.25R..-0.65R) are normal
  3964          # cost-of-business and must NOT freeze the coin on a recovery wave!
  3965          _s3_on = (V55_MODE in ("s3_unfreeze", "s5_synergy")
  3966                    or V58_MODE in _V58_S3FAST)
  3967          if V57_MODE in _V57_STOP_ONLY:
  3968              if reason in ("STOP_BLUE", "EMERGENCY_STOP") or r_mult < -0.80:
  3969                  self._v55_loss_streak += 1
  3970                  if _s3_on and time is not None and self.green_bottom > 0:
  3971                      # v58 x2/x5 keeps s3's broader box-freeze (< -0.05R below)
  3972                      pass
  3973              elif r_mult > 0.05:
  3974                  self._v55_loss_streak = 0
  3975              if _s3_on and r_mult < -0.05 and time is not None and self.green_bottom > 0:
  3976                  self._v49_cooled.append((time, self.green_bottom,
  3977                                           max(self.green_bottom, self.entry_px)))
```
