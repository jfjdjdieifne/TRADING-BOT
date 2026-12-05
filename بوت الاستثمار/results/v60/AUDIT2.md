# AUDIT2 — v61 Phase 1: independent verification from raw candles

## 1.1 Swings/fractals (body logic vs true High/Low) — PROVEN
- 8 symbols, 1H, 2023–2024, recomputed from raw 5m candles.
- Champion body-logic pivots: 109,127; true H/L pivots: 58,621; agreeing: 58,621.
- **Differing pivot instances: 50,506 (46.3% of champion pivots).**
- Champion rule (strategy_v36_ict_champion.py `_confirm_fractals`): swing high iff middle HIGH exceeds neighbours' open/close bodies; true rule compares HIGH vs HIGH / LOW vs LOW.
- BOS/signal impact of correcting this is NOT estimated here; it is exactly what the registered fidelity_true arm (Phase 4) measures.

Sample violation table (bar, body_hi, true_hi, body_lo, true_lo, mid_high, max(neighbour bodies) for high, mid_low, min(bodies)):

  - ('BTCUSDT', '2023-01-01T01:00', 1, False, False, True, False, 16556.8, 16541.77, 16525.78, 16529.67)
  - ('BTCUSDT', '2023-01-01T03:00', 3, False, False, True, False, 16548.19, 16551.47, 16518.21, 16548.19)
  - ('BTCUSDT', '2023-01-01T05:00', 5, False, False, True, False, 16534.98, 16533.04, 16512.3, 16521.85)
  - ('BTCUSDT', '2023-01-01T07:00', 7, True, False, True, True, 16544.57, 16539.79, 16499.01, 16530.71)
  - ('BTCUSDT', '2023-01-01T08:00', 8, False, False, True, False, 16534.03, 16539.79, 16508.45, 16526.19)
  - ('BTCUSDT', '2023-01-01T13:00', 13, True, False, True, True, 16567.26, 16560.93, 16539.05, 16556.66)
  - ('BTCUSDT', '2023-01-01T14:00', 14, False, False, True, False, 16558.56, 16561.29, 16540.85, 16548.04)
  - ('BTCUSDT', '2023-01-01T21:00', 21, False, False, True, False, 16608.83, 16604.51, 16592.63, 16603.53)

## 1.2 structural=true before BOS — PROVEN
- Canvas replay BTC+ETH 2024 1H: 1722 greens drawn; 286 blues became structural with NO BOS event at/after the blue's start yet (flag is set in `_draw_green` at FVG birth, strategy_v36_ict_champion.py:1452).

## 1.3 FVG accepted starting before the BOS candle — PROVEN
- 6765 BOS events; 5904 with a qualifying Yellow in the registered window; **4201 of those included a Yellow starting BEFORE the break candle** (`bos_qualifies` accepts `launch.start_idx <= y.start_idx`, line 1690).

## 1.4 Displacement / CISD confirmation — PROVEN ABSENT in sniper
- Literal shipped condition: NONE on the sniper path. In `ENTRY_BRAIN='sniper'` (champion line 405) entries are resting limit fills (`_seek_fill_v29`); CISD/displacement logic exists only behind `ENTRY_BRAIN='dual'`.
- IS: n=510, confirm_idx<0 in 100.0% of trades.
- B_open: n=708, confirm_idx<0 in 100.0% of trades.
- OOS_C: n=949, confirm_idx<0 in 100.0% of trades.
- Pre-registered alternative (body >= 1.5x mean body of prior 20 + close above level — values fixed by mission, not retuned): since 100% of shipped trades confirmed with no displacement check at all, 100% were 'confirmed without qualifying displacement' under any such definition; the dual-entry variant is tested as part of arm fidelity_true, not re-derived here.

## 1.5 Perception layer in shipped execution path — DEAD/ABSENT
- Files in the execution path mentioning 'perception': NONE.
- In the shipped v60-final tree there is no perception package in the execution path at all (halal_spot/perception existed only as a shadow experiment in an unmerged local state). Zero imports from champion/v60_lab => zero decision impact. Archived by this documentation line.
