# Paper trader — how to run

> **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026**

- Frozen configuration: RB (x2_s3fast24, fill=through_1bp, slippage=2bps, fee=10bps), spot, long-only, leverage 1.0. No real orders are ever placed.
- Live: `python v60_lab/paper_trader.py --live` (needs `websocket-client`, internet access to Binance). It stores closed 5m bars under `results/v60/paper/bars/`, re-evaluates the frozen engine hourly, appends new paper trades to `results/v60/paper/paper_trades.csv` with `filled_through_1bp_actual` (whether the entry bar actually traded through the limit), and refreshes `results/v60/paper/weekly_report.csv`.
- Replay check: `python v60_lab/paper_trader.py --replay data/binance_5m 2024-11-01 2024-11-14` — the replay trades must match `engine_v60.run()` trade-by-trade on the same window (asserted in the section-11 test).
- Law: minimum 60 days of paper trading before any real money is considered.
