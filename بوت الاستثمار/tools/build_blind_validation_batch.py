"""Blinded independent chart pack for selected HALAL Spot trades.

Produces raw OHLCV slices and candle-only charts. No ICT labels are drawn.
Pre-entry charts stop at the decision timestamp; outcome charts are separate.
"""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "بوت الاستثمار" / "data" / "binance_5m"
OUT = Path("spot-independent-blind-validation")
PRE, POST, RAW = OUT / "blind_pre", OUT / "sealed_outcome", OUT / "raw_ohlcv"
CASES = [
    ("B01","ETHUSDT","2023-04-03 21:30:00","2023-04-06 01:35:00",1780.99,1775.63),
    ("B02","BTCUSDT","2023-03-30 20:15:00","2023-03-30 23:00:00",27903.69,27844.03),
    ("B03","BNBUSDT","2023-04-06 06:00:00","2023-04-06 07:30:00",313.0,312.3),
    ("B04","AVAXUSDT","2023-03-07 13:05:00","2023-03-07 14:00:00",16.27,16.23),
    ("B05","SOLUSDT","2023-03-13 13:45:00","2023-03-14 07:30:00",19.09,18.87),
    ("B06","ETHUSDT","2023-04-25 13:15:00","2023-04-25 13:45:00",1822.81,1816.49),
    ("B07","LINKUSDT","2023-03-09 01:30:00","2023-03-09 08:05:00",6.565,6.54),
    ("B08","ADAUSDT","2023-03-15 01:50:00","2023-03-15 02:15:00",0.3439,0.3430),
    ("B09","AVAXUSDT","2023-03-16 13:00:00","2023-03-18 12:00:00",15.49,15.34),
    ("B10","ETHUSDT","2023-04-26 22:45:00","2023-04-28 12:00:00",1857.88,1849.58),
    ("B11","BNBUSDT","2023-03-30 01:45:00","2023-03-30 02:20:00",312.5,311.9),
    ("B12","AVAXUSDT","2023-04-21 02:35:00","2023-04-21 05:55:00",18.26,18.23),
    ("B13","XRPUSDT","2023-04-19 17:30:00","2023-04-19 20:15:00",0.4923,0.4898),
]
UTC = "UTC"

def load_month(symbol, month):
    path = DATA / f"{symbol}_5m" / f"{month}.csv.gz"
    if not path.exists():
        raise FileNotFoundError(path)
    df = pd.read_csv(path, compression="gzip")
    df.columns = [str(c).strip().capitalize() for c in df.columns]
    df["Datetime"] = pd.to_datetime(df["Datetime"], utc=True)
    for c in ["Open","High","Low","Close","Volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df.dropna(subset=["Datetime","Open","High","Low","Close"]).set_index("Datetime").sort_index()

def candles(df, rule):
    return df.resample(rule, label="left", closed="left").agg(
        {"Open":"first","High":"max","Low":"min","Close":"last","Volume":"sum"}
    ).dropna(subset=["Open","High","Low","Close"])

def draw_panel(ax, df, title, max_bars):
    d = df.tail(max_bars)
    if d.empty:
        ax.set_title(title + " (no data)")
        return
    for i, (_, r) in enumerate(d.iterrows()):
        up = r.Close >= r.Open
        body_low = min(r.Open, r.Close)
        body_h = max(abs(r.Close-r.Open), (r.High-r.Low)*0.008, 1e-12)
        ax.vlines(i, r.Low, r.High, linewidth=0.75)
        ax.add_patch(Rectangle((i-0.32, body_low), 0.64, body_h, fill=up, linewidth=0.65))
    ticks = list(range(0, len(d), max(1, len(d)//6)))
    ax.set_xticks(ticks)
    ax.set_xticklabels([d.index[i].strftime("%m-%d %H:%M") for i in ticks], rotation=20, ha="right", fontsize=7)
    ax.set_title(title, loc="left", fontsize=9)
    ax.grid(alpha=0.18)
    ax.tick_params(axis="y", labelsize=7)

def make_chart(case, frame, dest, phase, cutoff=None):
    cid, symbol, entry_s, exit_s, entry, stop = case
    fig, axes = plt.subplots(4, 1, figsize=(15, 12), constrained_layout=True)
    for ax, label, rule, n in zip(
        axes, ["4H","1H","15M","5M"], ["4h","1h","15min","5min"], [120,120,120,180]
    ):
        d = candles(frame, rule)
        if phase == "blind" and cutoff is not None:
            d = d.loc[(d.index + pd.Timedelta(rule)) <= cutoff]
        draw_panel(ax, d, f"{label} — {symbol}", n)
        ax.axhline(entry, linestyle="--", linewidth=0.9)
        ax.axhline(stop, linestyle=":", linewidth=0.8)
        if phase == "outcome":
            et, xt = pd.Timestamp(entry_s, tz=UTC), pd.Timestamp(exit_s, tz=UTC)
            if et in d.index:
                ax.axvline(list(d.index).index(et), linestyle="--", linewidth=0.8)
            if xt in d.index:
                ax.axvline(list(d.index).index(xt), linestyle=":", linewidth=0.8)
    axes[0].set_ylabel("Price")
    fig.suptitle(f"{cid} | {symbol} | {phase.upper()} | entry={entry_s} UTC", fontsize=12)
    fig.savefig(dest, dpi=150)
    plt.close(fig)

def main():
    for p in [PRE, POST, RAW]:
        p.mkdir(parents=True, exist_ok=True)
    manifest = []
    for cid, sym, entry_s, exit_s, entry, stop in CASES:
        et, xt = pd.Timestamp(entry_s, tz=UTC), pd.Timestamp(exit_s, tz=UTC)
        start, end = et-pd.Timedelta(days=16), xt+pd.Timedelta(days=3)
        months = pd.period_range(start.tz_localize(None).to_period("M"), end.tz_localize(None).to_period("M"), freq="M")
        df = pd.concat([load_month(sym, str(m)) for m in months]).sort_index()
        df = df[~df.index.duplicated(keep="first")]
        window = df.loc[start:end].copy()
        # Conservative causal cutoff: exclude the bar stamped at entry and any\n        # source 5m candle not fully closed by the decision timestamp.\n        pre = window.loc[(window.index + pd.Timedelta(minutes=5)) <= et].copy()
        window.to_csv(RAW / f"{cid}_{sym}_5m.csv")
        make_chart((cid,sym,entry_s,exit_s,entry,stop), pre, PRE / f"{cid}_blind.png", "blind", cutoff=et)
        make_chart((cid,sym,entry_s,exit_s,entry,stop), window, POST / f"{cid}_outcome.png", "outcome")
        manifest.append({"case_id":cid,"symbol":sym,"entry_time_utc":entry_s,"exit_time_utc":exit_s,
                         "entry_price":entry,"initial_stop":stop,"raw_5m_rows":len(window),
                         "pre_entry_5m_rows":len(pre),"pre_entry_cutoff_exclusive":str(et),\n                         "entry_timestamp_candle_included":False,"raw_start":str(window.index.min()),
                         "raw_end":str(window.index.max()),"source":"repository Binance Spot 5m OHLCV"})
        print(f"[CASE] {cid} {sym} pre_closed={len(pre)} total={len(window)} cutoff_exclusive={et}")
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"[DONE] cases={len(manifest)} output={OUT}")

if __name__ == "__main__":
    main()
