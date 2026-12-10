"""Independent causal ICT-reference ledger built only from raw Binance 5m OHLCV.

This module deliberately does not import strategy_v36 or engine.causal_primitives.
It emits pivot/sweep/MSS/FVG/dealing-range facts with explicit availability times.
No profitability claims, signal filters, or parameter optimization.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "بوت الاستثمار" / "data" / "binance_5m"
OUT = Path("spot-independent-structure-ledger")
CASES = [
    ("B01","ETHUSDT","2023-04-03 21:30:00"),
    ("B02","BTCUSDT","2023-03-30 20:15:00"),
    ("B03","BNBUSDT","2023-04-06 06:00:00"),
    ("B04","AVAXUSDT","2023-03-07 13:05:00"),
    ("B05","SOLUSDT","2023-03-13 13:45:00"),
    ("B06","ETHUSDT","2023-04-25 13:15:00"),
    ("B07","LINKUSDT","2023-03-09 01:30:00"),
    ("B08","ADAUSDT","2023-03-15 01:50:00"),
    ("B09","AVAXUSDT","2023-03-16 13:00:00"),
    ("B10","ETHUSDT","2023-04-26 22:45:00"),
    ("B11","BNBUSDT","2023-03-30 01:45:00"),
    ("B12","AVAXUSDT","2023-04-21 02:35:00"),
    ("B13","XRPUSDT","2023-04-19 17:30:00"),
]
FRAMES = {"4H":("4h",48),"1H":("1h",12),"15M":("15min",3),"5M":("5min",1)}
PIVOT_SPANS = (2,3,5)

def load_case(symbol, cutoff):
    start = cutoff - pd.Timedelta(days=18)
    end = cutoff + pd.Timedelta(days=4)
    months = pd.period_range(start.tz_localize(None).to_period("M"),
                             end.tz_localize(None).to_period("M"), freq="M")
    parts = []
    for month in months:
        path = DATA / f"{symbol}_5m" / f"{month}.csv.gz"
        if not path.exists():
            raise FileNotFoundError(path)
        d = pd.read_csv(path)
        d.columns = [str(c).strip().capitalize() for c in d.columns]
        d["Datetime"] = pd.to_datetime(d["Datetime"], utc=True)
        for col in ("Open","High","Low","Close","Volume"):
            d[col] = pd.to_numeric(d[col], errors="coerce")
        parts.append(d.set_index("Datetime")[["Open","High","Low","Close","Volume"]])
    raw = pd.concat(parts).sort_index()
    if raw.index.has_duplicates:
        raise ValueError(f"{symbol}: duplicate 5m source timestamps")
    if not raw.index.is_monotonic_increasing:
        raise ValueError(f"{symbol}: source timestamps are not monotonic")
    if not (raw.index == raw.index.floor("5min")).all():
        raise ValueError(f"{symbol}: source timestamps are not aligned to 5m opens")
    bad = ((raw.High < raw[["Open","Close"]].max(axis=1)) |
           (raw.Low > raw[["Open","Close"]].min(axis=1)) |
           (raw.High < raw.Low) | (raw[["Open","High","Low","Close"]] <= 0).any(axis=1) |
           (raw.Volume < 0))
    if bad.any():
        raise ValueError(f"{symbol}: {int(bad.sum())} invalid OHLCV rows")
    raw = raw.loc[start:end].copy()
    expected = pd.date_range(raw.index.min(), raw.index.max(), freq="5min")
    raw.attrs["missing_5m_timestamps"] = int(len(expected.difference(raw.index)))
    return raw

def make_tf(raw, rule, expected):
    d = raw.resample(rule, label="left", closed="left").agg(
        {"Open":"first","High":"max","Low":"min","Close":"last","Volume":"sum"}
    )
    count = raw["Close"].resample(rule, label="left", closed="left").count()
    d = d.loc[count[count == expected].index].dropna()
    d.index = d.index + pd.Timedelta(rule)
    d.index.name = "end_time"
    d.attrs["missing_5m_timestamps"] = int(raw.attrs.get("missing_5m_timestamps",0))
    return d

def atr_wilder(d, period=14):
    h,l,c = (d[x].to_numpy(float) for x in ("High","Low","Close"))
    tr = np.empty(len(d), dtype=float)
    if not len(d):
        return tr
    tr[0] = h[0]-l[0]
    for i in range(1,len(d)):
        tr[i] = max(h[i]-l[i],abs(h[i]-c[i-1]),abs(l[i]-c[i-1]))
    a = np.full(len(d),np.nan)
    if len(d) >= period:
        a[period-1] = np.mean(tr[:period])
        for i in range(period,len(d)):
            a[i] = (a[i-1]*(period-1)+tr[i])/period
    return a

def pivots(d, k):
    h,l = d.High.to_numpy(float), d.Low.to_numpy(float)
    out=[]
    for c in range(k,len(d)-k):
        ci=c+k
        if h[c] > np.max(h[c-k:c]) and h[c] >= np.max(h[c+1:ci+1]):
            out.append({"kind":"HIGH","pivot_i":c,"known_i":ci,"price":float(h[c])})
        if l[c] < np.min(l[c-k:c]) and l[c] <= np.min(l[c+1:ci+1]):
            out.append({"kind":"LOW","pivot_i":c,"known_i":ci,"price":float(l[c])})
    return out

def event_replay(case_id, symbol, frame, d, cutoff):
    events=[]; gaps=[]; summaries=[]
    end_times=list(d.index)
    cutoff_i=int(d.index.searchsorted(cutoff,side="left"))
    pre=d.iloc[:cutoff_i].copy()
    if pre.empty:
        return events,gaps,{"case_id":case_id,"symbol":symbol,"frame":frame,"bars_before_cutoff":0}
    atr=atr_wilder(pre)
    for k in PIVOT_SPANS:
        ps=pivots(pre,k)
        for p in ps:
            events.append({"case_id":case_id,"symbol":symbol,"frame":frame,"family":f"WICK_PIVOT_K{k}",
                "event":"PIVOT_CONFIRMED","direction":p["kind"],"pivot_id":f"{case_id}|{frame}|K{k}|{p['kind']}|{end_times[p['pivot_i']]}", "pivot_time":str(end_times[p["pivot_i"]]),
                "known_time":str(end_times[p["known_i"]]),"level":p["price"],"event_time":str(end_times[p["known_i"]]),
                "confirmation_bars":k})
        highs=[p for p in ps if p["kind"]=="HIGH"]
        lows=[p for p in ps if p["kind"]=="LOW"]
        hi_arr, lo_arr, cl_arr = (pre[x].to_numpy(float) for x in ("High","Low","Close"))
        for p in ps:
            start_i = p["known_i"] + 1
            if start_i >= len(pre):
                continue
            if p["kind"] == "LOW":
                direction, event = "BULLISH", "CANDIDATE_SSL_SWEEP"
                sweep_idx = np.flatnonzero(lo_arr[start_i:] < p["price"]) + start_i
                opposing_pool = highs
            else:
                direction, event = "BEARISH", "CANDIDATE_BSL_SWEEP"
                sweep_idx = np.flatnonzero(hi_arr[start_i:] > p["price"]) + start_i
                opposing_pool = lows
            # One first-touch episode per confirmed pivot. Sweep and reclaim are
            # separate facts: the reclaim may occur on the same candle or later.
            if len(sweep_idx):
                i = int(sweep_idx[0])
                row = pre.iloc[i]
                reclaim_mask = cl_arr[i:] > p["price"] if direction == "BULLISH" else cl_arr[i:] < p["price"]
                reclaim_hits = np.flatnonzero(reclaim_mask)
                ridx = int(i + reclaim_hits[0]) if len(reclaim_hits) else None
                reclaim_row = None if ridx is None else pre.iloc[ridx]
                opposing = [q for q in opposing_pool
                            if q["known_i"] < i and q["pivot_i"] < i]
                ref = max(opposing, key=lambda q:q["known_i"]) if opposing else None
                mss = None
                if ref is not None and ridx is not None and ridx + 1 < len(pre):
                    after = cl_arr[ridx+1:]
                    mask = after > ref["price"] if direction == "BULLISH" else after < ref["price"]
                    breaks = np.flatnonzero(mask)
                    if len(breaks):
                        j = int(ridx + 1 + breaks[0])
                        mss = {"time":str(end_times[j]),"index":j,"level":ref["price"],
                               "bars_after_sweep":j-i,"bars_after_reclaim":j-ridx}
                origin = None
                if mss is not None:
                    leg = pre.iloc[ridx+1:j+1]
                    candidates = leg[leg.Close < leg.Open] if direction == "BULLISH" else leg[leg.Close > leg.Open]
                    if not candidates.empty:
                        origin = candidates.iloc[-1]
                        origin_time = candidates.index[-1]
                    else:
                        origin_time = None
                else:
                    origin_time = None
                events.append({"case_id":case_id,"symbol":symbol,"frame":frame,"family":f"WICK_PIVOT_K{k}",
                    "event":event,"direction":direction,"pivot_id":f"{case_id}|{frame}|K{k}|{p['kind']}|{end_times[p['pivot_i']]}", "pivot_time":str(end_times[p["pivot_i"]]),
                    "known_time":str(end_times[p["known_i"]]),"level":p["price"],
                    "event_time":str(end_times[i]),"sweep_extreme":float(row.Low if direction=="BULLISH" else row.High),
                    "reclaim_confirmed":ridx is not None,
                    "reclaim_time":None if ridx is None else str(end_times[ridx]),
                    "reclaim_close":None if reclaim_row is None else float(reclaim_row.Close),
                    "bars_sweep_to_reclaim":None if ridx is None else ridx-i,
                    "opposing_swing_level":None if ref is None else ref["price"],\n                    "opposing_swing_pivot_time":None if ref is None else str(end_times[ref["pivot_i"]]),\n                    "opposing_swing_known_time":None if ref is None else str(end_times[ref["known_i"]]),\n                    "opposing_swing_kind":None if ref is None else ref["kind"],
                    "candidate_mss_close_break_time":None if mss is None else mss["time"],
                    "candidate_mss_level":None if mss is None else mss["level"],
                    "bars_sweep_to_candidate_break":None if mss is None else mss["bars_after_sweep"],
                    "bars_reclaim_to_candidate_break":None if mss is None else mss["bars_after_reclaim"],
                    "candidate_displacement_body_atr":None if mss is None or not np.isfinite(atr[mss["index"]]) or atr[mss["index"]] <= 0 else abs(float(pre.Close.iloc[mss["index"]])-float(pre.Open.iloc[mss["index"]]))/float(atr[mss["index"]]),
                    "candidate_displacement_range_atr":None if mss is None or not np.isfinite(atr[mss["index"]]) or atr[mss["index"]] <= 0 else (float(pre.High.iloc[mss["index"]]) - float(pre.Low.iloc[mss["index"]])) / float(atr[mss["index"]]),
                    "candidate_origin_candle_time":None if origin_time is None else str(origin_time),
                    "candidate_origin_zone_low":None if origin is None else float(origin.Low if direction=="BULLISH" else min(origin.Open,origin.Close)),
                    "candidate_origin_zone_high":None if origin is None else float(max(origin.Open,origin.Close) if direction=="BULLISH" else origin.High)})
        # All geometric 3-candle FVGs; no arbitrary minimum size filter.
        for i in range(2,len(pre)):
            first,third=pre.iloc[i-2],pre.iloc[i]
            if third.Low > first.High:
                size=float(third.Low-first.High); kind="BULL_FVG"; lo=float(first.High); hi=float(third.Low)
            elif third.High < first.Low:
                size=float(first.Low-third.High); kind="BEAR_FVG"; lo=float(third.High); hi=float(first.Low)
            else:
                continue
            av=float(atr[i]) if np.isfinite(atr[i]) and atr[i]>0 else None
            gaps.append({"case_id":case_id,"symbol":symbol,"frame":frame,"pivot_family":f"K{k}",
                "event":kind,"formation_time":str(end_times[i]),"zone_low":lo,"zone_high":hi,
                "gap_size":size,"atr14_at_formation":av,"gap_over_atr":None if av is None else size/av})
    # A coherent bullish range: most recently confirmed high, paired only
    # with the latest confirmed low whose pivot occurred before that high.
    for k in PIVOT_SPANS:
        ps=pivots(pre,k)
        known=[p for p in ps if p["known_i"] < len(pre)]
        hs=[p for p in known if p["kind"]=="HIGH"]
        if hs:
            high=max(hs,key=lambda p:p["known_i"])
            lows_before=[p for p in known if p["kind"]=="LOW" and p["pivot_i"]<high["pivot_i"]]
        else:
            high=None; lows_before=[]
        low=max(lows_before,key=lambda p:p["known_i"]) if lows_before else None
        legacy_low=max([p for p in known if p["kind"]=="LOW"],key=lambda p:p["known_i"],default=None)
        legacy_high=max(hs,key=lambda p:p["known_i"],default=None)
        price=float(pre.Close.iloc[-1])
        summaries.append({"pivot_k":k,"coherent_bull_range_low":None if low is None else low["price"],
            "coherent_bull_range_high":None if high is None else high["price"],
            "coherent_range_low_known":None if low is None else str(end_times[low["known_i"]]),
            "coherent_range_high_known":None if high is None else str(end_times[high["known_i"]]),
            "coherent_range_position":None if not low or not high or high["price"]<=low["price"] else (price-low["price"])/(high["price"]-low["price"]),
            "legacy_latest_low":None if legacy_low is None else legacy_low["price"],
            "legacy_latest_high":None if legacy_high is None else legacy_high["price"],
            "legacy_latest_low_pivot_time":None if legacy_low is None else str(end_times[legacy_low["pivot_i"]]),
            "legacy_latest_high_pivot_time":None if legacy_high is None else str(end_times[legacy_high["pivot_i"]])})
    return events,gaps,{"case_id":case_id,"symbol":symbol,"frame":frame,"bars_before_cutoff":len(pre),
        "cutoff_exclusive":str(cutoff),"last_available_bar_end":str(pre.index[-1]),
        "last_close":float(pre.Close.iloc[-1]),"source_missing_5m_timestamps":int(d.attrs.get("missing_5m_timestamps",0)),"range_sensitivity":summaries}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    all_events=[]; all_gaps=[]; summaries=[]
    for cid,sym,entry_s in CASES:
        cutoff=pd.Timestamp(entry_s,tz="UTC")
        raw=load_case(sym,cutoff)
        for frame,(rule,expected) in FRAMES.items():
            tf=make_tf(raw,rule,expected)
            ev,gp,sm=event_replay(cid,sym,frame,tf,cutoff)
            all_events.extend(ev); all_gaps.extend(gp); summaries.append(sm)
        print(f"[REPLAY] {cid} {sym} bars={len(raw)} cutoff={cutoff}",flush=True)
    pd.DataFrame(all_events).to_csv(OUT/"independent_structure_events.csv",index=False)
    pd.DataFrame(all_gaps).drop_duplicates(subset=["case_id","frame","event","formation_time"]).to_csv(OUT/"independent_fvg_events.csv",index=False)
    (OUT/"independent_case_summary.json").write_text(json.dumps(summaries,indent=2)+"\n")
    print(f"[DONE] cases={len(CASES)} structure_events={len(all_events)} fvg_events={len(all_gaps)}")
if __name__=="__main__":
    main()
