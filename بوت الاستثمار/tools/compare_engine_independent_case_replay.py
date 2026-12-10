"""Join the engine's setup-time context to an independent raw-OHLC event ledger.

Inputs are generated in the same CI job by:
- audit_engine_narrative_event_tape.py
- reconstruct_independent_ict_events.py

No strategy labels are treated as ground truth. Pivot spans remain sensitivity
variants; candidate MSS fields are explicitly provisional.
"""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

ENGINE = Path("spot-engine-narrative-event-tape")
INDEP = Path("spot-independent-structure-ledger")
OUT = Path("spot-forensic-reconciliation")
OUT.mkdir(parents=True, exist_ok=True)

CASES = [
    ("B01","ETHUSDT","2023-04-03 21:30:00",1780.99,1775.63),
    ("B02","BTCUSDT","2023-03-30 20:15:00",27903.69,27844.03),
    ("B03","BNBUSDT","2023-04-06 06:00:00",313.0,312.3),
    ("B04","AVAXUSDT","2023-03-07 13:05:00",16.27,16.23),
    ("B05","SOLUSDT","2023-03-13 13:45:00",19.09,18.87),
    ("B06","ETHUSDT","2023-04-25 13:15:00",1822.81,1816.49),
    ("B07","LINKUSDT","2023-03-09 01:30:00",6.565,6.54),
    ("B08","ADAUSDT","2023-03-15 01:50:00",0.3439,0.3430),
    ("B09","AVAXUSDT","2023-03-16 13:00:00",15.49,15.34),
    ("B10","ETHUSDT","2023-04-26 22:45:00",1857.88,1849.58),
    ("B11","BNBUSDT","2023-03-30 01:45:00",312.5,311.9),
    ("B12","AVAXUSDT","2023-04-21 02:35:00",18.26,18.23),
    ("B13","XRPUSDT","2023-04-19 17:30:00",0.4923,0.4898),
]

def latest_mss(events: pd.DataFrame, case_id: str, frame: str,
               family: str, cutoff: pd.Timestamp):
    x = events[
        (events.case_id == case_id) &
        (events.frame == frame) &
        (events.family == family) &
        (events.event == "CANDIDATE_SSL_SWEEP")
    ].copy()
    x["mss_dt"] = pd.to_datetime(x.candidate_mss_close_break_time,
                                 utc=True, errors="coerce")
    x = x[x.mss_dt.notna() & (x.mss_dt < cutoff)].sort_values("mss_dt")
    if x.empty:
        return {}
    r = x.iloc[-1]
    return {
        "time": str(r.candidate_mss_close_break_time),
        "pivot_id": r.pivot_id,
        "sweep_time": r.event_time,
        "reclaim_time": r.reclaim_time,
        "level": None if pd.isna(r.candidate_mss_level) else float(r.candidate_mss_level),
        "body_atr": None if pd.isna(r.candidate_displacement_body_atr) else float(r.candidate_displacement_body_atr),
        "range_atr": None if pd.isna(r.candidate_displacement_range_atr) else float(r.candidate_displacement_range_atr),
        "age_minutes": (cutoff-r.mss_dt).total_seconds()/60,
    }

def latest_sweep(events: pd.DataFrame, case_id: str, frame: str,
                  family: str, cutoff: pd.Timestamp,
                  event_kind: str = "CANDIDATE_SSL_SWEEP"):
    x = events[
        (events.case_id == case_id) &
        (events.frame == frame) &
        (events.family == family) &
        (events.event == event_kind)
    ].copy()
    x["event_dt"] = pd.to_datetime(x.event_time, utc=True, errors="coerce")
    x = x[x.event_dt < cutoff].sort_values("event_dt")
    if x.empty:
        return {}
    r = x.iloc[-1]
    return {
        "time": str(r.event_time), "pivot_id": r.pivot_id,
        "pivot_time": str(r.pivot_time), "known_time": str(r.known_time),
        "level": float(r.level), "sweep_extreme": float(r.sweep_extreme),
        "reclaim_confirmed": bool(r.reclaim_confirmed),
        "reclaim_time": None if pd.isna(r.reclaim_time) else str(r.reclaim_time),
    }

def main():
    trades = pd.read_csv(ENGINE/"engine_trades.csv")
    contexts = pd.read_csv(ENGINE/"engine_setup_contexts.csv")
    tape = pd.read_csv(ENGINE/"engine_narrative_events.csv")
    events = pd.read_csv(INDEP/"independent_structure_events.csv")
    fvg = pd.read_csv(INDEP/"independent_fvg_events.csv")
    for d, col in ((trades,"entry_time"),(contexts,"setup_time"),
                   (events,"event_time"),(tape,"event_time"),
                   (fvg,"formation_time")):
        d[col+"_dt"] = pd.to_datetime(d[col], utc=True, errors="coerce")

    rows=[]
    join_counts={"exact_gate_index":0,"fallback_unique_price_time":0,"unmatched":0}
    for cid,symbol,fill_s,entry,stop in CASES:
        fill=pd.Timestamp(fill_s,tz="UTC")
        sym=symbol+"_5m"
        tr=trades[
            (trades.symbol==sym) &
            (trades.entry_time_dt==fill) &
            ((trades.entry_price-entry).abs()<1e-9) &
            ((trades.stop_price-stop).abs()<1e-9)
        ]
        if len(tr)!=1:
            join_counts["unmatched"]+=1
            rows.append({"case_id":cid,"symbol":symbol,"fill_time":fill_s,
                         "join_status":f"trade_match_count_{len(tr)}"})
            continue
        t=tr.iloc[0]
        ctx=contexts[
            (contexts.symbol==sym) &
            (contexts.exec_tf==t.exec_tf) &
            ((contexts.entry-entry).abs()<1e-9) &
            ((contexts.stop-stop).abs()<1e-9)
        ].copy()
        # Exact setup.gate_idx is the canonical linkage. A fallback is allowed
        # only when there is exactly one matching setup before this fill.
        exact=ctx[ctx.setup_completion_idx==t.setup_completion_idx]
        if len(exact)==1:
            c=exact.iloc[0]; join="exact_gate_index"; join_counts[join]+=1
        else:
            fallback=ctx[ctx.setup_time_dt<=fill].sort_values("setup_time_dt")
            if len(fallback)==1:
                c=fallback.iloc[0];join="fallback_unique_price_time";join_counts[join]+=1
            elif len(fallback)>1:
                # If repeated same-price setups exist, choose the latest only
                # when it also equals the engine's stored setup timestamp
                # implied by setup_completion_idx; otherwise mark ambiguous.
                c=None;join="ambiguous_setup_context"
                join_counts["unmatched"]+=1
            else:
                c=None;join="no_setup_context";join_counts["unmatched"]+=1
        if c is None:
            rows.append({"case_id":cid,"symbol":symbol,"fill_time":fill_s,
                         "join_status":join,"trade_exec_tf":t.exec_tf,
                         "trade_setup_completion_idx":int(t.setup_completion_idx)})
            continue
        setup=pd.Timestamp(c.setup_time)
        row={
            "case_id":cid,"symbol":symbol,"fill_time":fill_s,
            "setup_time":str(c.setup_time),
            "fill_delay_minutes":(fill-setup).total_seconds()/60,
            "outcome":t.get("class"),"net_pnl":float(t.net_pnl),
            "mfe_R":float(t.mfe_R),"exec_tf":t.exec_tf,
            "join_status":join,
            "setup_completion_idx_trade":int(t.setup_completion_idx),
            "setup_completion_idx_context":int(c.setup_completion_idx),
            "engine_flow_1h":c.nar_flow_1h,"engine_flow_4h":c.nar_flow_4h,
            "engine_raid_low_1h":bool(c.nar_raid_low_1h),
            "engine_last_ssl_raid_1h":c.last_1h_ssl_raid,
            "engine_last_ssl_raid_4h":c.last_4h_ssl_raid,
        }
        for fr in ("4H","1H","15M","5M"):
            for k in (2,3,5):
                sw=latest_sweep(events,cid,fr,f"WICK_PIVOT_K{k}",setup)
                row[f"ind_{fr}_K{k}_ssl_sweep_time"]=sw.get("time")
                row[f"ind_{fr}_K{k}_ssl_pivot_id"]=sw.get("pivot_id")
                row[f"ind_{fr}_K{k}_ssl_level"]=sw.get("level")
                row[f"ind_{fr}_K{k}_ssl_reclaim_time"]=sw.get("reclaim_time")
                bw=latest_sweep(events,cid,fr,f"WICK_PIVOT_K{k}",setup,
                                event_kind="CANDIDATE_BSL_SWEEP")
                row[f"ind_{fr}_K{k}_bsl_sweep_time"]=bw.get("time")
                row[f"ind_{fr}_K{k}_bsl_pivot_id"]=bw.get("pivot_id")
                row[f"ind_{fr}_K{k}_bsl_level"]=bw.get("level")
                row[f"ind_{fr}_K{k}_bsl_reclaim_time"]=bw.get("reclaim_time")
                m=latest_mss(events,cid,fr,f"WICK_PIVOT_K{k}",setup)
                row[f"ind_{fr}_K{k}_mss_time"]=m.get("time")
                row[f"ind_{fr}_K{k}_mss_age_min"]=m.get("age_minutes")
                row[f"ind_{fr}_K{k}_mss_body_atr"]=m.get("body_atr")
                row[f"ind_{fr}_K{k}_mss_pivot_id"]=m.get("pivot_id")
        # Recover the exact custom Red-break / Blue-chop transitions that
        # feed the engine's flow() state, without calling them classic BOS.
        for tf in ("1h","4h"):
            z=tape[(tape.symbol==sym)&(tape.tf==tf)&
                   (tape.event=="BOX_STATE_CHANGE")].copy()
            z["event_dt"]=pd.to_datetime(z.event_time,utc=True,errors="coerce")
            for typ,state,label in (("RED","BROKEN","red_break"),
                                    ("BLUE","DEAD","blue_chop")):
                q=z[(z.box_type==typ)&(z.box_state==state)&
                    (z.event_dt<=setup)].sort_values("event_dt")
                if q.empty:
                    row[f"engine_{tf}_last_{label}_time"]=None
                    row[f"engine_{tf}_last_{label}_uid"]=None
                    row[f"engine_{tf}_last_{label}_range"]=None
                else:
                    v=q.iloc[-1]
                    row[f"engine_{tf}_last_{label}_time"]=str(v.event_time)
                    row[f"engine_{tf}_last_{label}_uid"]=int(v.box_uid)
                    row[f"engine_{tf}_last_{label}_range"]=f"[{v.box_bottom},{v.box_top}]"
        # Exact engine box UID(s) corresponding to its most recent SSL raid
        # timestamp at setup; multiple boxes on one candle remain explicit.
        for tf,stamp in (("1h",c.last_1h_ssl_raid),("4h",c.last_4h_ssl_raid)):
            if pd.isna(stamp):
                uids=[]
            else:
                q=tape[(tape.symbol==sym)&(tape.tf==tf)&
                       (tape.event=="ENGINE_SSL_BOX_RAID")&
                       (tape.event_time==stamp)]
                uids=sorted({int(v) for v in q.box_uid.dropna().tolist()})
            row[f"engine_{tf}_last_ssl_box_uids"]=";".join(map(str,uids))
            if pd.isna(stamp):
                details=[]
            else:
                q=tape[(tape.symbol==sym)&(tape.tf==tf)&
                       (tape.event=="ENGINE_SSL_BOX_RAID")&
                       (tape.event_time==stamp)]
                details=[f"{int(v.box_uid)}:[{v.box_bottom},{v.box_top}]"
                         for _,v in q.drop_duplicates("box_uid").iterrows()]
            row[f"engine_{tf}_last_ssl_box_geometry"]=";".join(details)
        rows.append(row)

    out=pd.DataFrame(rows)
    out.to_csv(OUT/"case_reconciliation.csv",index=False)
    # Deduplicated exact FVG set comparison.
    eg=tape[(tape.event=="BOX_CREATED")&
            tape.box_type.isin(["BULL_FVG","BEAR_FVG"])].copy()
    eg["time"]=pd.to_datetime(eg.box_creation_time,utc=True)
    eg["symbol_clean"]=eg.symbol.str.replace("_5m","",regex=False)
    ig=fvg.copy();ig["time"]=pd.to_datetime(ig.formation_time,utc=True)
    fvg_parity={}
    for engine_type,ind_type in (("BULL_FVG","BULL_FVG"),("BEAR_FVG","BEAR_FVG")):
        for tf,fr in (("1h","1H"),("4h","4H")):
            a=set(map(tuple,eg[(eg.tf==tf)&(eg.box_type==engine_type)]
                      [["symbol_clean","time","box_bottom","box_top"]]
                      .drop_duplicates().to_numpy()))
            b=set(map(tuple,ig[(ig.frame==fr)&(ig.event==ind_type)]
                      [["symbol","time","zone_low","zone_high"]]
                      .drop_duplicates().to_numpy()))
            fvg_parity[f"{engine_type}_{fr}"]={
                "engine_unique":len(a),"independent_unique":len(b),
                "exact_matches":len(a&b),"independent_unmatched":len(b-a),
                "engine_outside_case_windows":len(a-b),
            }
    raids=tape[tape.event.isin(["ENGINE_SSL_BOX_RAID","ENGINE_BSL_BOX_RAID"])]
    raid_repeats={}
    for tf in ("1h","4h"):
        x=raids[raids.tf==tf]
        g=x.groupby(["symbol","box_uid","event"]).size()
        raid_repeats[tf]={
            "rows":int(len(x)),"unique_box_direction":int(len(g)),
            "repeated_box_direction":int((g>1).sum()),
            "rows_in_repeated_groups":int(g[g>1].sum()),
            "max_repeats":int(g.max()) if len(g) else 0,
        }
    promotions=tape[tape.event=="BOX_SEMANTIC_CHANGE"]
    summary={
        "study":"HALAL_SPOT_ENGINE_VS_INDEPENDENT_OHLC_RECONCILIATION",
        "cases":len(CASES),"case_rows":len(rows),
        "setup_join_counts":join_counts,
        "fvg_exact_parity":fvg_parity,
        "engine_structural_promotions":{
            "count":int(len(promotions)),
            "all_blue":bool((promotions.box_type=="BLUE").all()),
            "all_promoted_true":bool(promotions.structural.astype(str).eq("True").all()),
        },
        "repeated_box_raid_statistics":raid_repeats,
        "guardrails":[
            "Independent pivots are candidate wick pivots, not definitive external liquidity.",
            "Candidate MSS is a close through the latest opposing confirmed pivot after a candidate sweep/reclaim.",
            "K=2/3/5 are sensitivity variants; no best-performing variant is selected.",
            "FVG parity validates geometric gap calculation only, not displacement or BOS causality.",
            "No profitability or strategy-improvement claim is made.",
        ],
    }
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2,default=str)+"\n")
    print(json.dumps(summary,indent=2,default=str),flush=True)
    if join_counts["unmatched"]:
        raise AssertionError(f"Unmatched case setup joins: {join_counts}")

if __name__=="__main__":
    main()
