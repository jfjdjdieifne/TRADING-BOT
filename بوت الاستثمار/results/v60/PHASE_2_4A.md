# PHASE 2.4a — adverse-selection diagnosis (no engine run)

> **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026**

## ما انهار أولاً

| item | window / n / fill / slip / fee | detail |
|---|---|---|
| interim adverse-selection number (PHASE_2_INTERIM) | preserved 973 / touch / 0 / 10bps | SUPERSEDED: it used the 5m bar before entry_time for every trade, but the engine fills on exec_tf bars (577×5min, 198×15min, 122×30min, 76×1h). Corrected below: 201 missed, not 444 |
| statistical certainty of the gap | preserved 973 / touch / 0 / 10bps | point gap is large (+1.30R) but the 95% bootstrap CI is [-0.88, +4.88]R — it crosses zero; the mean gap is carried by tail trades and is NOT statistically secure |
| "limit at a prior swept low" as an engine flag | preserved 973 / touch / 0 / 10bps | NOT defined in the engine: Setup.entry is the seam (min(green.y_top, yellow.y_bottom)); stop = min(green.y_bottom, sweep_low). The book's s1_anchor stores sweep_low rounded to 2dp only. Proxy table below is recorded without interpretation |

Definition used here: depth_bps = (limit − low_of_fill_bar)/limit × 10000, limit = entry_price; fill bar = the engine execution bar ending at entry_time (low = min of its 5m lows). For 30 trades the touched flag was set in an earlier execution bar; the most recent prior touching execution bar is used and flagged in the checkpoint CSV.

## histogram — window: preserved OLD7+W1+W2+MOD_Y1+MOD_Y2, n=973, fill_model=touch, slippage=0, fee=10bps

| depth_bps bin | n | avg R | sum R | n(R>=5) | n(R>=10) | flat $ |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 160 | +2.381 | +380.93 | 13 | 8 | +66.98 |
| (0,1] | 41 | −0.210 | −8.60 | 2 | 1 | −1.50 |
| (1,2] | 69 | +2.862 | +197.51 | 6 | 4 | +67.77 |
| (2,5] | 191 | −0.182 | −34.69 | 9 | 4 | −8.02 |
| (5,10] | 227 | +0.782 | +177.57 | 17 | 8 | +130.40 |
| (10,25] | 190 | −0.034 | −6.45 | 14 | 3 | +39.12 |
| >25 | 95 | +0.989 | +93.92 | 11 | 7 | +43.97 |

## filled vs missed under through_1bp (depth >= 1bp) — same window/n/fill/slip/fee

| group | n | avg R | sum R | n(R>=5) | n(R>=10) |
|---|---:|---:|---:|---:|---:|
| would fill | 772 | +0.554 | +427.87 | 57 | 26 |
| would miss | 201 | +1.852 | +372.33 | 15 | 9 |
| diff (missed − filled) avg R | | +1.298 | CI95 bootstrap 10,000 (seed 42): [−0.88, +4.88] | | |

## by coin (filled / missed under through_1bp) — same window/n/fill/slip/fee

| coin | filled n | filled avg R | filled sum R | missed n | missed avg R | missed sum R | missed R>=5 | missed R>=10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ADAUSDT | 108 | +0.549 | +59.27 | 29 | +1.990 | +57.72 | 4 | 3 |
| AVAXUSDT | 90 | +0.248 | +22.35 | 45 | +6.938 | +312.19 | 5 | 3 |
| BNBUSDT | 88 | +0.409 | +35.98 | 16 | +3.242 | +51.87 | 1 | 1 |
| BTCUSDT | 76 | −0.070 | −5.33 | 16 | −0.750 | −12.01 | 0 | 0 |
| ETHUSDT | 107 | +1.963 | +210.00 | 13 | +0.545 | +7.09 | 2 | 1 |
| LINKUSDT | 87 | +0.760 | +66.14 | 39 | −0.146 | −5.70 | 3 | 1 |
| SOLUSDT | 121 | +0.239 | +28.91 | 26 | −0.823 | −21.40 | 0 | 0 |
| XRPUSDT | 95 | +0.111 | +10.55 | 17 | −1.025 | −17.43 | 0 | 0 |

(full coin × bin table: phase24a_by_coin_bin.csv)

## proxy: limit at/below swept low (s1_anchor, 2dp) — same window/n/fill/slip/fee, recorded without interpretation

| proxy | bin | n | avg R | sum R | n(R>=5) | n(R>=10) |
|---|---|---:|---:|---:|---:|---:|
| above swept low | 0 | 126 | +2.907 | +366.24 | 10 | 6 |
| above swept low | (0,1] | 37 | −0.198 | −7.32 | 2 | 1 |
| above swept low | (1,2] | 55 | +3.548 | +195.13 | 5 | 3 |
| above swept low | (2,5] | 150 | −0.493 | −73.99 | 6 | 2 |
| above swept low | (5,10] | 180 | +1.143 | +205.77 | 16 | 8 |
| above swept low | (10,25] | 147 | +0.168 | +24.74 | 12 | 3 |
| above swept low | >25 | 81 | +0.833 | +67.50 | 7 | 5 |
| at/below swept low (proxy) | 0 | 34 | +0.432 | +14.70 | 3 | 2 |
| at/below swept low (proxy) | (0,1] | 4 | −0.321 | −1.28 | 0 | 0 |
| at/below swept low (proxy) | (1,2] | 14 | +0.170 | +2.38 | 1 | 1 |
| at/below swept low (proxy) | (2,5] | 41 | +0.959 | +39.30 | 3 | 2 |
| at/below swept low (proxy) | (5,10] | 47 | −0.600 | −28.20 | 1 | 0 |
| at/below swept low (proxy) | (10,25] | 43 | −0.725 | −31.19 | 2 | 0 |
| at/below swept low (proxy) | >25 | 14 | +1.887 | +26.42 | 4 | 2 |

Checkpoints: phase24a_touch_depth.csv (per-trade depth + touch bar), phase24a_histogram.csv, phase24a_by_coin_bin.csv, phase24a_by_sweptlow_bin.csv, phase24a_summary.json. Script: v60_lab/analyze_24a.py.
