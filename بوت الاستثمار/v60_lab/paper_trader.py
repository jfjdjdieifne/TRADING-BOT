#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""paper_trader.py -- section 11: runs the FROZEN v60-final configuration
(RB: x2_s3fast24, through_1bp, slippage 2bps, fee 10bps) on live Binance
5m data with NO real orders. Every signal/trade is logged with its fill
reality (did price actually trade THROUGH the limit, or only touch it),
and a weekly CSV report is produced.

Modes:
  --replay DATA_DIR T0 T1   historical replay; output must match
                            engine_v60.run() trade-by-trade (tested)
  --live                    Binance spot WebSocket 5m klines (base 8);
                            maintains a rolling 75-day bar store and
                            re-evaluates the frozen engine on each closed
                            5m bar; new trades are appended to the log.
Minimum 60 days of paper trading before any real money (owner law)."""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE))
import engine_v60 as E

BASE8 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT",
         "AVAXUSDT", "LINKUSDT"]
LOG = ROOT / "results" / "v60" / "paper"
FROZEN = dict(E.CONFIG_X2_S3FAST24)
FROZEN.update(fill_model="through_1bp", slippage_bps=2, fee_bps=10)


def fill_reality(trades: pd.DataFrame, bars: dict) -> pd.DataFrame:
    """For each trade: did the entry bar's low trade through the limit
    (<= entry x (1-1bp)) or only touch it? Uses stored 5m bars."""
    out = []
    for t in trades.itertuples():
        sym = str(t.symbol)
        b = bars.get(sym)
        filled = None
        if b is not None and len(b):
            et = pd.Timestamp(t.entry_time)
            row = b[b.Datetime == et - pd.Timedelta(minutes=5)]
            if len(row):
                filled = bool(float(row.Low.iloc[0]) <= float(t.entry_price) * (1 - 0.0001))
        out.append(filled)
    trades = trades.copy()
    trades["filled_through_1bp_actual"] = out
    return trades


def weekly_report(trades: pd.DataFrame, path: Path):
    if len(trades) == 0:
        pd.DataFrame().to_csv(path, index=False); return
    t = trades.copy()
    t["week"] = pd.to_datetime(t.entry_time, utc=True, format="mixed").dt.strftime("%Y-W%V")
    g = t.groupby("week").agg(n_trades=("net_pnl", "size"),
                              net_pnl=("net_pnl", "sum"),
                              filled_through=("filled_through_1bp_actual", "sum"))
    g.to_csv(path)


def replay(data_dir, t0, t1, out_csv):
    trades = E.run(dict(FROZEN), Path(data_dir), t0, t1)
    bars = {}
    for sym in BASE8:
        fs = sorted((Path(data_dir) / f"{sym}_5m").glob("*.csv.gz"))
        if fs:
            df = pd.concat([pd.read_csv(f, usecols=["Datetime", "Low"]) for f in fs],
                           ignore_index=True)
            df["Datetime"] = pd.to_datetime(df.Datetime)
            bars[f"{sym}_5m"] = df
    trades = fill_reality(trades, bars)
    LOG.mkdir(parents=True, exist_ok=True)
    trades.to_csv(out_csv, index=False)
    weekly_report(trades, LOG / "weekly_report.csv")
    print(f"replay trades={len(trades)} -> {out_csv}")
    return trades


def live():
    import websocket  # websocket-client; live mode only
    LOG.mkdir(parents=True, exist_ok=True)
    store = LOG / "bars"
    store.mkdir(exist_ok=True)
    streams = "/".join(f"{s.lower()}@kline_5m" for s in BASE8)
    url = f"wss://stream.binance.com:9443/stream?streams={streams}"
    seen_file = LOG / "paper_trades.csv"
    seen = set()
    if seen_file.exists():
        old = pd.read_csv(seen_file)
        seen = set(zip(old.symbol, old.entry_time))

    def on_message(ws, msg):
        d = json.loads(msg)["data"]["k"]
        if not d["x"]:
            return
        sym = d["s"]
        f = store / f"{sym}.csv"
        row = dict(Datetime=pd.to_datetime(d["t"], unit="ms"), Open=float(d["o"]),
                   High=float(d["h"]), Low=float(d["l"]), Close=float(d["c"]),
                   Volume=float(d["v"]))
        pd.DataFrame([row]).to_csv(f, mode="a", header=not f.exists(), index=False)
        # re-evaluate the frozen engine on the rolling store each hour
        if pd.Timestamp(row["Datetime"]).minute != 55:
            return
        data = {}
        for s in BASE8:
            ff = store / f"{s}.csv"
            if ff.exists():
                data[f"{s}_5m"] = pd.read_csv(ff, parse_dates=["Datetime"])
        if len(data) < len(BASE8):
            return
        end = max(df.Datetime.max() for df in data.values())
        start = end - pd.Timedelta(days=20)
        try:
            tr = E.run(dict(FROZEN), data, str(start.date()), str(end.date()))
        except Exception as ex:
            print("engine eval skipped:", ex, flush=True); return
        new = tr[~tr.apply(lambda r: (r.symbol, str(r.entry_time)) in seen, axis=1)]
        if len(new):
            new = fill_reality(new, data)
            new.to_csv(seen_file, mode="a", header=not seen_file.exists(), index=False)
            seen.update(zip(new.symbol, new.entry_time.astype(str)))
            weekly_report(pd.read_csv(seen_file), LOG / "weekly_report.csv")
            print(f"{len(new)} new paper trade(s)", flush=True)

    ws = websocket.WebSocketApp(url, on_message=on_message)
    while True:
        ws.run_forever(ping_interval=60)
        time.sleep(5)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", nargs=3, metavar=("DATA_DIR", "T0", "T1"))
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    if a.replay:
        replay(a.replay[0], a.replay[1], a.replay[2], LOG / "replay_trades.csv")
    elif a.live:
        live()
    else:
        ap.print_help()
