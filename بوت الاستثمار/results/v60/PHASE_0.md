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

## COMPLETION (data arrived via GitHub Actions data-v60 branch, SHA256 verified)

### audit — 22 symbols (data/binance_5m_v60 parquet)

| symbol | first | last | bars | expected | missing | gaps>3 | max_gap | zero_vol |
|---|---|---|---:|---:|---:|---:|---:|---:|
| ADAUSDT | 2019-01-01 | 2022-12-31 | 419970 | 420768 | 798 | 20 | 121 | 167 |
| BTCUSDT | 2019-01-01 | 2022-12-31 | 419970 | 420768 | 798 | 20 | 121 | 42 |
| BNBUSDT | 2019-01-01 | 2022-12-31 | 419970 | 420768 | 798 | 20 | 121 | 42 |
| ETHUSDT | 2019-01-01 | 2022-12-31 | 419970 | 420768 | 798 | 20 | 121 | 42 |
| XRPUSDT | 2019-01-01 | 2022-12-31 | 419970 | 420768 | 798 | 20 | 121 | 42 |
| LINKUSDT | 2019-01-16 | 2022-12-31 | 415530 | 416328 | 798 | 20 | 121 | 4412 |
| SOLUSDT | 2020-08-11 | 2022-12-31 | 251085 | 251352 | 267 | 9 | 57 | 177 |
| AVAXUSDT | 2020-09-22 | 2022-12-31 | 238983 | 239250 | 267 | 9 | 57 | 609 |
| DOTUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 46 |
| NEARUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 32 |
| ATOMUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 168 |
| LTCUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 32 |
| BCHUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 135 |
| ETCUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 896 |
| XLMUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 38 |
| ALGOUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 327 |
| HBARUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 56 |
| FILUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 62 |
| INJUSDT | 2021-01-01 | 2026-10-31 | 613227 | 613440 | 213 | 7 | 57 | 1090 |
| OPUSDT | 2022-06-01 | 2026-10-31 | 464720 | 464736 | 16 | 1 | 17 | 134 |
| APTUSDT | 2022-10-19 | 2026-10-31 | 424484 | 424500 | 16 | 1 | 17 | 134 |
| ARBUSDT | 2023-03-23 | 2026-10-31 | 379676 | 379692 | 16 | 1 | 17 | 31 |

### eligibility — strict criterion at fixed 2023-01-01 (avg daily quote vol Jan-2023; age at 2023-01-01)

| symbol | avg_daily_quote_vol_2023_01 | first_candle | age_months_at_2023_01_01 | volume_ok | age_ok | ELIGIBLE |
|---|---:|---|---:|:---:|:---:|:---:|
| DOTUSDT | 31,700,143 | 2021-01* | 23.98* | yes | yes | **YES** |
| NEARUSDT | 41,044,158 | 2021-01* | 23.98* | yes | yes | **YES** |
| ATOMUSDT | 26,235,203 | 2021-01* | 23.98* | yes | yes | **YES** |
| LTCUSDT | 66,270,431 | 2021-01* | 23.98* | yes | yes | **YES** |
| ETCUSDT | 30,037,416 | 2021-01* | 23.98* | yes | yes | **YES** |
| FILUSDT | 35,093,983 | 2021-01* | 23.98* | yes | yes | **YES** |
| BCHUSDT | 8,188,356 | 2021-01* | 23.98* | no | yes | no |
| XLMUSDT | 4,863,760 | 2021-01* | 23.98* | no | yes | no |
| ALGOUSDT | 11,210,752 | 2021-01* | 23.98* | no | yes | no |
| HBARUSDT | 7,408,593 | 2021-01* | 23.98* | no | yes | no |
| INJUSDT | 11,130,385 | 2021-01* | 23.98* | no | yes | no |
| OPUSDT | 58,451,649 | 2022-06 | 7.0 | yes | no | no |
| APTUSDT | 156,188,554 | 2022-10 | 2.4 | yes | no | no |
| ARBUSDT | 0 | 2023-03 | -2.7 | no | no | no |

*2021-01 is the fetched-range floor: true listing is <= that date, so age >= 23.98 months — criterion applied literally at 2023-01-01. No coin admitted later under any circumstance. universe_v1.json committed completed (a9aead4) BEFORE any run() on candidates. Shariah screen: still owner-pending (run-all-then-delete rule stands).

### gate 0

| requirement | status |
|---|---|
| detailed audit table | PASS (above; gaps deleted policy, never interpolated) |
| universe_v1.json complete + committed | PASS (a9aead4) |
| warmup 60d registered | PASS (config_v60.json) |
