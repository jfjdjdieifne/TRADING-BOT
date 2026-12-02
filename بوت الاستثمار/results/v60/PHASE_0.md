# PHASE 0 — tables only

## 0.1 download attempt (sandbox)

| target | result |
|---|---|
| data.binance.vision BTCUSDT-5m-2019-01.zip | HTTP 000, 0 bytes |
| required window 2019-01-01 → 2022-12-31, bars present locally | 0 / ~420,480 per coin |

## 0.4 data_audit on existing local data (data/binance_5m)

| symbol | first | last | bars | gaps>3 bars | max_gap_bars | zero_vol | bars_2019_2022 |
|---|---|---|---:|---:|---:|---:|---:|
| ADAUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 1 | 17 | 14 | 0 |
| AVAXUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 1 | 17 | 14 | 0 |
| BNBUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 1 | 17 | 14 | 0 |
| BTCUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 1 | 17 | 14 | 0 |
| ETHUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 1 | 17 | 14 | 0 |
| LINKUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 1 | 17 | 14 | 0 |
| SOLUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 1 | 17 | 14 | 0 |
| XRPUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 1 | 17 | 14 | 0 |
| **total** | | | **3273856** | | | | **0** |

## 0.2 universe_v1.json

| item | value |
|---|---|
| file | بوت الاستثمار/v60_lab/universe_v1.json |
| committed before any backtest on new coins | yes (this commit) |
| candidates registered | 14 (DOT, NEAR, ATOM, LTC, BCH, ETC, XLM, ALGO, HBAR, FIL, INJ, OP, ARB, APT) |
| candidates with eligibility filled | 0 / 14 — all PENDING_DATA (no value guessed) |
| shariah screen | not yet given by owner (run-all-then-delete rule registered) |

## 0.3 time split (registered, frozen)

| window | range |
|---|---|
| IS | 2023-01 → 2024-12 |
| OOS_A | 2025-01 → 2026-11 |
| OOS_B | 2019-01 → 2022-12 |
| OOS_C | 2023-01 → 2026-11 |

## ما انهار

| item | status |
|---|---|
| 0.1 historical download 2019–2022 | FAILED in sandbox (HTTP 000, no Binance route; allowed hosts: github/npm/pypi only) |
| 0.2 candidate eligibility (volume 2023-01, listing age) | NOT COMPUTED — no candidate data locally |
| gate 0 | NOT PASSED — phase 1 not started |

## سؤال للمالك (توقف — لا تخمين)

| # | question |
|---|---|
| Q1 | Run locally: `python بوت الاستثمار/v60_lab/fetch_history.py` (downloads 2019–2022 for the base 8 + 2021-01→2023-01 for the 14 candidates), then `python بوت الاستثمار/v60_lab/data_audit.py`, and push the data — or approve an alternative data source reachable from this sandbox. Phase 1 starts only after bars_2019_2022 > 0 in the audit table. |

## ADDENDUM (spec 0.5–0.7 continuation) — tables only

### 0.5 fetch_history.py updated to frozen spec

| item | value |
|---|---|
| base 8 range | 2019-01 → 2022-12 |
| candidates 14 range | 2021-01 → 2026-11 |
| format | parquet, one file per symbol, data/binance_5m_v60/<SYM>_5m.parquet |
| index | Datetime UTC ms (us stamps auto-converted by magnitude) |
| interpolation | none; 404 = skip + log; listing_first_candle.json written |
| sandbox download retry | HTTP 000 (still no Binance route) |
| parquet files present locally | 0 |

### 0.6 data_audit.py (separate columns) on present data — parquet store EMPTY, legacy shown

| symbol | first | last | bars | expected_bars | missing_inside_span | gaps>3 | max_gap_bars | zero_vol |
|---|---|---|---:|---:|---:|---:|---:|---:|
| ADAUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 409248 | 16 | 1 | 17 | 14 |
| AVAXUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 409248 | 16 | 1 | 17 | 14 |
| BNBUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 409248 | 16 | 1 | 17 | 14 |
| BTCUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 409248 | 16 | 1 | 17 | 14 |
| ETHUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 409248 | 16 | 1 | 17 | 14 |
| LINKUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 409248 | 16 | 1 | 17 | 14 |
| SOLUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 409248 | 16 | 1 | 17 | 14 |
| XRPUSDT_5m | 2023-01-01 00:00 | 2026-11-21 23:55 | 409232 | 409248 | 16 | 1 | 17 | 14 |

### 0.6 universe completion

| item | value |
|---|---|
| complete_universe.py | written (strict criterion at fixed 2023-01-01; computes no returns) |
| run result | NO_DATA for all 14 candidates |
| universe_v1.json modified | NO (fields remain PENDING_DATA) |
| candidates admitted | 0 |

### 0.7 warm-up registration

| item | value |
|---|---|
| config file | بوت الاستثمار/v60_lab/config_v60.json |
| warmup_days | 60 |
| rule | indicators computed on 60d before window; trades recorded only inside window |

### ما انهار (addendum)

| item | status |
|---|---|
| data arrival (owner push) | NOT ARRIVED — no new commits, 0 parquet files |
| candidate eligibility | NOT COMPUTED (no data) |
| gate 0 | STILL NOT PASSED — phase 1 not started |

### سؤال للمالك

| # | question |
|---|---|
| Q1 (unchanged) | Run locally `python بوت الاستثمار/v60_lab/fetch_history.py`, then `python بوت الاستثمار/v60_lab/data_audit.py`, then `python بوت الاستثمار/v60_lab/complete_universe.py`, push data + listing_first_candle.json. On arrival I commit the completed universe_v1.json BEFORE any run(), then start phase 1. |
