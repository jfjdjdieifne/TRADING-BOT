"""Build decision-time Price Action, Volume-Spread and SMT summaries for blind cases.

This is descriptive only. It uses confirmed wick pivots and same-slot volume
history, does not impose confluence weights, and never emits a trade signal.
"""
from __future__ import annotations
from dataclasses import asdict
from datetime import timedelta
import json
from pathlib import Path
import sys
import pandas as pd

TOOLS=Path(__file__).resolve().parent
sys.path.insert(0,str(TOOLS))
sys.path.insert(0,str(TOOLS.parent))
import reconstruct_independent_ict_events as independent
from market_perception.observations import (
    ConfirmedPivot, PivotSide, compare_smt_highs, compare_smt_lows,
    measure_candle, measure_volume_effort, read_swing_sequence,
)
from market_perception.school_views import (
    price_action_view, smt_view, volume_spread_view,
)

ENGINE=Path("spot-engine-narrative-event-tape")
OUT=Path("spot-forensic-reconciliation")/"multi_school_views"
CASES=[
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
FRAMES=[("4H","4h",48),("1H","1h",12),("15M","15min",3),("5M","5min",1)]
PEERS={"BTCUSDT":"ETHUSDT","ETHUSDT":"BTCUSDT"}

def peer_for(symbol):
    return PEERS.get(symbol,"BTCUSDT")

def aware(value):
    x=pd.Timestamp(value)
    if x.tzinfo is None:
        x=x.tz_localize("UTC")
    else:
        x=x.tz_convert("UTC")
    return x.to_pydatetime()

def pivots_known_by(d, symbol, frame, k, cutoff):
    result=[]
    for p in independent.pivots(d,k):
        known=aware(d.index[int(p["known_i"])])
        if known>cutoff:
            continue
        pivot_time=aware(d.index[int(p["pivot_i"])])
        side=PivotSide.HIGH if p["kind"]=="HIGH" else PivotSide.LOW
        pid=f"{symbol}|{frame}|K{k}|{p['kind']}|{pivot_time.isoformat()}"
        result.append(ConfirmedPivot(pid,side,float(p["price"]),pivot_time,known))
    return result

def candle_and_volume(d):
    if len(d)<2:
        return None,None
    cur=d.iloc[-1];prev=d.iloc[-2]
    tr=(d.High-d.Low).combine((d.High-d.Close.shift(1)).abs(),max).combine(
        (d.Low-d.Close.shift(1)).abs(),max)
    atr=float(tr.iloc[:-1].median()) if len(tr.iloc[:-1].dropna()) else None
    slot=d.index[-1].strftime("%H:%M")
    prior_vol=[float(v) for t,v in zip(d.index[:-1],d.Volume.iloc[:-1])
               if t.strftime("%H:%M")==slot]
    candle=measure_candle(
        float(cur.Open),float(cur.High),float(cur.Low),float(cur.Close),
        float(cur.Volume),atr=atr,
        prior_open=float(prev.Open),prior_high=float(prev.High),
        prior_low=float(prev.Low),prior_close=float(prev.Close),
        prior_volume_baseline=(float(pd.Series(prior_vol).median()) if prior_vol else None),
    )
    effort=measure_volume_effort(
        float(cur.Volume),prior_vol,float(cur.High-cur.Low),atr,
        abs(float(cur.Close-cur.Open)),
    )
    return candle,effort

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    contexts=pd.read_csv(ENGINE/"engine_setup_contexts.csv")
    trades=pd.read_csv(ENGINE/"engine_trades.csv")
    trades["fill_dt"]=pd.to_datetime(trades.entry_time,utc=True)
    raw_cache={}
    frame_cache={}
    manifest=[]
    for cid,symbol,fill_s in CASES:
        fill=pd.Timestamp(fill_s,tz="UTC")
        tr=trades[(trades.symbol==symbol+"_5m")&(trades.fill_dt==fill)]
        if len(tr)!=1:
            raise AssertionError(f"{cid}: expected exactly one engine trade, got {len(tr)}")
        trade=tr.iloc[0]
        trctx=contexts[(contexts.symbol==symbol+"_5m")&
                       (contexts.exec_tf==trade.exec_tf)&
                       (contexts.setup_completion_idx==trade.setup_completion_idx)&
                       ((contexts.entry-trade.entry_price).abs()<1e-9)&
                       ((contexts.stop-trade.stop_price).abs()<1e-9)]
        if len(trctx)!=1:
            raise AssertionError(f"{cid}: exact setup context join failed")
        ctx=trctx.iloc[0];cut=aware(ctx.setup_time)
        if fill.to_pydatetime() < cut:
            raise AssertionError(f"{cid}: fill precedes the exact setup timestamp")
        for sym in {symbol,peer_for(symbol)}:
            cache_key=(sym,fill.isoformat())
            if cache_key not in raw_cache:
                raw_cache[cache_key]=independent.load_case(sym,fill)
        case_payload={
            "case_id":cid,"symbol":symbol,"peer_symbol":peer_for(symbol),
            "setup_time":cut.isoformat(),"fill_time":fill.isoformat(),
            "fill_delay_minutes":(fill-cut).total_seconds()/60,
            "outcome":trade.get("class"),
            "decision_state":"NO_TRADE",
            "school_views":{"PRICE_ACTION":[],"VOLUME_SPREAD":[],"SMT":[]},
            "candle_observations":{},"smt_comparisons":[],
            "range_school_status":"NOT_EVALUATED_NO_VALIDATED_RANGE_CONTEXT",
        }
        for label,rule,expected in FRAMES:
            d=independent.make_tf(raw_cache[(symbol,fill.isoformat())],rule,expected)
            d=d.loc[d.index<=pd.Timestamp(cut)]
            frame_cache[(symbol,label)]=d
            if d.empty:
                continue
            candle,effort=candle_and_volume(d)
            case_payload["candle_observations"][label]={
                "bar_time":d.index[-1].isoformat(),
                "ohlcv":{k:float(d.iloc[-1][k]) for k in ("Open","High","Low","Close","Volume")},
                "candle_metrics":asdict(candle),
                "volume_effort":asdict(effort),
            }
            candle_id=f"{cid}:{symbol}:{label}:{d.index[-1].isoformat()}:CANDLE"
            case_payload["school_views"]["VOLUME_SPREAD"].append(asdict(
                volume_spread_view(effort,(candle_id,))
            ) | {"state":volume_spread_view(effort,(candle_id,)).state.value})
            for k in (2,3,5):
                pv=pivots_known_by(d,symbol,label,k,cut)
                seq=read_swing_sequence(pv,cut)
                view=price_action_view(seq)
                case_payload["school_views"]["PRICE_ACTION"].append({
                    "timeframe":label,"pivot_span":k,
                    "view":asdict(view)|{"state":view.state.value},
                    "swing_sequence":asdict(seq),
                })

        # SMT compares latest two confirmed pivot pairs in the same timeframe
        # and sensitivity variant. Pivot times are exported so temporal alignment
        # can be judged; the result is not a standalone trading signal.
        peer=peer_for(symbol)
        for label,rule,expected in FRAMES[:2]:
            primary_d=frame_cache[(symbol,label)]
            peer_d=independent.make_tf(raw_cache[(peer,fill.isoformat())],rule,expected)
            peer_d=peer_d.loc[peer_d.index<=pd.Timestamp(cut)]
            if primary_d.empty or peer_d.empty:
                continue
            for k in (2,3,5):
                pp=pivots_known_by(primary_d,symbol,label,k,cut)
                qp=pivots_known_by(peer_d,peer,label,k,cut)
                result={"timeframe":label,"pivot_span":k,"peer_relationship":"candidate_peer_only"}
                for side,name,compare in (
                    (PivotSide.LOW,"LOW",compare_smt_lows),
                    (PivotSide.HIGH,"HIGH",compare_smt_highs),
                ):
                    a=sorted([p for p in pp if p.side==side],key=lambda p:p.pivot_time)[-2:]
                    b=sorted([p for p in qp if p.side==side],key=lambda p:p.pivot_time)[-2:]
                    if len(a)<2 or len(b)<2:
                        result[name]={"status":"INSUFFICIENT_CONFIRMED_PIVOTS"}
                        continue
                    comp=compare(a[0].price,a[1].price,b[0].price,b[1].price)
                    ids=(a[0].pivot_id,a[1].pivot_id,b[0].pivot_id,b[1].pivot_id)
                    view=smt_view(comp,ids)
                    result[name]={
                        "comparison":comp,
                        "view":asdict(view)|{"state":view.state.value},
                        "primary_pivot_times":[a[0].pivot_time.isoformat(),a[1].pivot_time.isoformat()],
                        "peer_pivot_times":[b[0].pivot_time.isoformat(),b[1].pivot_time.isoformat()],
                        "latest_pivot_time_delta_minutes":abs((a[1].pivot_time-b[1].pivot_time).total_seconds())/60,
                        "evidence_ids":ids,
                    }
                case_payload["smt_comparisons"].append(result)
        path=OUT/f"{cid}_multi_school.json"
        path.write_text(json.dumps(case_payload,indent=2,default=str)+"\n")
        manifest.append({
            "case_id":cid,"symbol":symbol,"peer_symbol":peer,
            "setup_time":cut.isoformat(),"fill_time":fill.isoformat(),
            "fill_delay_minutes":case_payload["fill_delay_minutes"],
            "outcome":case_payload["outcome"],
            "price_action_views":len(case_payload["school_views"]["PRICE_ACTION"]),
            "volume_spread_views":len(case_payload["school_views"]["VOLUME_SPREAD"]),
            "smt_comparisons":len(case_payload["smt_comparisons"]),
            "range_school_status":case_payload["range_school_status"],
            "decision_state":"NO_TRADE",
        })
        print(f"[SCHOOLS] {cid} PA={len(case_payload['school_views']['PRICE_ACTION'])} "
              f"VSA={len(case_payload['school_views']['VOLUME_SPREAD'])} "
              f"SMT={len(case_payload['smt_comparisons'])}")
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"[DONE] multi_school_cases={len(manifest)}")

if __name__=="__main__":
    main()
