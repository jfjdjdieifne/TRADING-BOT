# OOS_D registration — committed BEFORE any run on these symbols

> **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026**

Purpose (owner 2.4d): engine behaviour on collapsed/delisted assets, NOT profit.
Window / n / fill_model / slippage / fee: to be stated on the run table when run; no run has been made at registration time.

| symbol | status | data sought (Binance Vision, same fetch_v60 workflow) | note |
|---|---|---|---|
| LUNAUSDT | collapsed May 2022 (Terra) | 5m monthly klines, first available → last available | Binance later reused LUNAUSDT for Terra 2.0; the series break will be recorded as-is, gaps deleted, never interpolated |
| FTTUSDT | collapsed Nov 2022 (FTX), delisted | 5m monthly klines, first available → last available | |
| SRMUSDT | delisted from Binance spot | 5m monthly klines, first available → last available | if Vision has none: recorded as unavailable |

Fetch route: same GitHub Actions workflow `fetch_v60_data.yml` (fetch_history.py, DEAD list), publishing to the `data-v60` branch. If a symbol is unavailable there, one line will be written here instead of a run.
