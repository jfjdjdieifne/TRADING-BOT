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
