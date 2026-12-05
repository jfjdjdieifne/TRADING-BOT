# PHASE 2 INTERIM (2.0–2.3) — tables only

> **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026**

## ما انهار أولاً

| item | window / n | detail |
|---|---|---|
| sabotage runners (process incident) | MOD_Y1 | sandbox reset killed both runners mid-run; 2 of 5 dates were already saved PASS, remaining 3 rerun from checkpoint — final 5/5 PASS below |
| adverse selection of through_1bp (measurement on touch book) | 973 trades, fill=touch, slip=0, fee=10bps | 444 of 973 touch fills would NOT fill under through_1bp, and the missed ones are the BETTER trades: avg R +1.312 vs +0.411 filled; 38 of 72 monsters R>=5 and 17 of 35 R>=10 sit in the missed half. A through_1bp book would keep $180.33 of the $338.72 flat — before any seat-refill regeneration |
| fill source-transform risk | — | mitigated, not assumed: touch re-parity after adding the layer = 973/973 (below) |

## 2.0 time split amendment (committed b8d3105, before any 2019–2022 run)

| window | range | role |
|---|---|---|
| B_open | 2019-01 → 2021-12 | accept/reject |
| B_sealed | 2022-01 → 2022-12 | SEALED — guard raises unless config["unseal_B"] is True |
| OOS_A | 2025-01 → 2026-11 | contaminated_informational (display only) |
| decisions | B_open + OOS_C only | |

| guard unit check | result |
|---|---|
| 2021-06→2022-06, no unseal | SEALED-RAISE |
| 2022 full year, unseal_B=True | ALLOWED |
| 2023-01→2024-01 | ALLOWED |
| 2019-01→2021-12 (B_open) | ALLOWED |

## 2.1 causality v2 (MOD_Y1 window, 290 trades, fill=touch, slip=0, fee=10bps)

### (a) sabotage — all bars after T replaced by seeded random prices/volume

| T | trades closed before T | closed byte-identical | open at T | open state byte-identical | verdict |
|---|---:|:---:|---:|:---:|:---:|
| 2025-03-15 | 113 | yes | 1 (XRP 2025-03-14) | yes | PASS |
| 2025-05-01 | 145 | yes | 0 | — | PASS |
| 2025-05-09 17:55 | 151 | yes | 1 (ETH 2025-05-07) | yes | PASS |
| 2025-08-01 | 226 | yes | 0 | — | PASS |
| 2025-09-12 05:00 | 252 | yes | 1 (ETH 2025-09-10) | yes | PASS |

### (c) frame aggregation (BTCUSDT full history)

| frame | bars compared | OHLC violations | stamp violations |
|---|---:|---:|---:|
| 15min | 136,411 | 0 | 0 |
| 1h | 34,103 | 0 | 0 |
| 4h | 8,526 | 0 | 0 |
| total | 179,040 | **0** | **0** |

## 2.2 fill layer (engine_v60, reference file unmodified; layer = source transform of the single limit-touch line on the fresh instance only)

| model | definition implemented | status |
|---|---|---|
| touch | reference verbatim | parity re-run after layer: **973/973, 0 diffs** (W1 138, W2 129, OLD7 165, MOD_Y1 290, MOD_Y2 251; nets +76.37/+79.34/+2.15/+337.48/+41.14) |
| through_1bp | fill only if low <= limit x (1-0.0001) | implemented; full runs in grid 2.4(a) |
| through_tick | fill only if low <= limit - tick (tick = smallest price increment in the symbol's own data, recorded per run) | implemented; full runs in grid 2.4(a) |
| next_bar | touch arms on bar i, fill evaluation only on bar i+1 if low <= limit again | implemented; full runs in grid 2.4(a) |
| stop exits | stop price + slippage_bps against the trade (engine EXIT_SLIPPAGE_BPS) | mapped |
| slippage_bps {0,2,5,10} / fee_bps {10,7.5} | config -> SLIPPAGE_BPS/EXIT_SLIPPAGE_BPS/FEE, live per run | mapped |

### filled_through recorded on the touch book (973 trades) — adverse selection

| group | n | avg R | total R | flat $ | R>=5 | R>=10 |
|---|---:|---:|---:|---:|---:|---:|
| would fill under through_1bp | 529 | +0.411 | +217.6 | +180.33 | 34 | 18 |
| would MISS under through_1bp | 444 | +1.312 | +582.6 | +158.39 | 38 | 17 |

(measurement on the touch book's entry bars; the regenerated through_1bp book itself is grid 2.4(a), where seat-refill effects appear honestly.)

## 2.3 hidden constants audit (engine + SHIPPED/apply58 as used by x2_s3fast24)

| constant | value in x2 stack | where | source (lab/commit lineage) | derived from 2023–2026 data | applies to new coins automatically |
|---|---|---|---|---|---|
| Saturday entry ban | dayofweek==5 blocks fill under V52_MODE=m5_kz | engine :3108 | v52 m5_kz (results/REPORT_AR_v52.md) | yes | yes — calendar rule, symbol-agnostic |
| Sunday killzone | KILLZONE_MODE="exclude", KILLZONE_DOW=(6,) | engine :3527-3532; SHIPPED in lab_v37_anti_fragile | v31/v32 time audit: TRAIN = trades closed before 2023-10-01 (n=198), scored on W1/W2 | partly (train pre-2023-10, validation 2023–24) | yes — calendar rule |
| SMT refs | SMT_REFS=("BTCUSDT","ETHUSDT"), SMT_BRAIN=True, SMT_GATE="prefer" (tie-break order only, no veto) | engine :712-714; SHIPPED | v32 Pillar 2 (lab_v32_superbrain_6m lineage) | yes (books 2021–2026 per engine comments) | new coins are compared against the BTC/ETH legs IF BTC+ETH are in the basket; a basket without them gives SMT no legs — recorded, not changed |
| per-coin cooldown | PER_COIN_COOLDOWN=2, COOLDOWN_DAYS=14.0 | SHIPPED/apply | shipped champion law (v25+) | yes | yes — per-symbol state, created on first use |
| SOL/BTC seat depth | V58_SEAT depth for SOLUSDT/BTCUSDT only | engine :3088 | v58 x3/x5 arms | yes | NOT ACTIVE in x2 (V58_MODE=x2_s3_fast24 is not a SEAT mode) |
| seat priority list | AVAX,ADA,XRP,ETH,LINK,BNB,SOL,BTC | engine :5204 | v54 b6_seat arm | yes | NOT ACTIVE (V54_MODE=off) |
| FULL_START/FULL_END | 2021-01-01 / 2026-10-31 | engine :183-184 | legacy __main__ self-run only (:5673), not in run_backtest path | — | no effect |
| symbol/month-specific stops, targets, sizes | none found | full-text search of engine + apply58 config | — | — | — |

## next (2.4 in order)

| step | content |
|---|---|
| baseline | x2 and x2+C1a x {touch, through_1bp} on IS, OOS_A (informational), B_open, OOS_C + OOS_D registration attempt (LUNA/FTT) |
| (a) | fill x slippage x fee grid on IS+OOS_A-full and B_open, multiprocessing + checkpoints |
| (b) | entry delay 1 bar |
| (c) | leave-one-coin-out |
| (d) | drop-top-N from books (no rerun) |
| (e) | monthly block bootstrap (3-month blocks, 5000) from books |
