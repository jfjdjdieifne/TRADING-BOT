"""Adapt independent raw-OHLC events into decision-time evidence graphs."""
from __future__ import annotations
from dataclasses import asdict
from datetime import timedelta
import json
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from market_perception.evidence_graph import (
    CausalRelation, DecisionState, EvidenceClaim, EvidenceEvent,
    EvidenceGraph, RelationKind, SupportState,
)

ENGINE=Path("spot-engine-narrative-event-tape")
INDEP=Path("spot-independent-structure-ledger")
OUT=Path("spot-forensic-reconciliation")/"evidence_graphs"
DUR={"4H":timedelta(hours=4),"1H":timedelta(hours=1),
     "15M":timedelta(minutes=15),"5M":timedelta(minutes=5)}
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

def dt(value):
    x=pd.Timestamp(value)
    if x.tzinfo is None:
        x=x.tz_localize("UTC")
    else:
        x=x.tz_convert("UTC")
    return x.to_pydatetime()

def event_json(e):
    x=asdict(e)
    for k,v in list(x.items()):
        if hasattr(v,"isoformat"):
            x[k]=v.isoformat()
    return x

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    setup=pd.read_csv(ENGINE/"engine_setup_contexts.csv")
    trades=pd.read_csv(ENGINE/"engine_trades.csv")
    structure=pd.read_csv(INDEP/"independent_structure_events.csv")
    gaps=pd.read_csv(INDEP/"independent_fvg_events.csv")
    setup["setup_dt"]=pd.to_datetime(setup.setup_time,utc=True)
    trades["fill_dt"]=pd.to_datetime(trades.entry_time,utc=True)
    structure["event_dt"]=pd.to_datetime(structure.event_time,utc=True)
    gaps["formation_dt"]=pd.to_datetime(gaps.formation_time,utc=True)
    manifest=[]
    for cid,symbol,fill_s in CASES:
        fill=pd.Timestamp(fill_s,tz="UTC")
        tr=trades[(trades.symbol==symbol+"_5m")&(trades.fill_dt==fill)]
        if len(tr)!=1:
            raise AssertionError(f"{cid}: expected exactly one trade, got {len(tr)}")
        trade=tr.iloc[0]
        ctx=setup[(setup.symbol==symbol+"_5m")&
                  (setup.exec_tf==trade.exec_tf)&
                  (setup.setup_completion_idx==trade.setup_completion_idx)&
                  ((setup.entry-trade.entry_price).abs()<1e-9)&
                  ((setup.stop-trade.stop_price).abs()<1e-9)]
        if len(ctx)!=1:
            raise AssertionError(f"{cid}: expected exact setup context, got {len(ctx)}")
        c=ctx.iloc[0];cut=dt(c.setup_time)
        g=EvidenceGraph(symbol)
        rel_ids=set();claim_ids=set();event_ids=set()
        case_rows=structure[structure.case_id==cid]
        pivot_map={}

        # Confirmed pivots: the pivot occurs at pivot_time but is not knowable
        # until known_time. This distinction is preserved in the graph.
        for _,r in case_rows[case_rows.event=="PIVOT_CONFIRMED"].iterrows():
            known=dt(r.known_time)
            if known>cut:
                continue
            eid=f"{cid}:{r.pivot_id}:PIVOT"
            if eid in event_ids:
                continue
            e=EvidenceEvent(
                event_id=eid,symbol=symbol,timeframe=r.frame,kind="PIVOT_CONFIRMED",
                occurred_at=dt(r.pivot_time),known_at=known,
                source_ref=f"independent_structure_events:{cid}:{r.pivot_id}",
                side=str(r.direction),pool_id=str(r.pivot_id),
                reference_price=float(r.level),
                attributes={"pivot_family":r.family,"confirmation_bars":int(r.confirmation_bars)},
            )
            g.add_event(e);event_ids.add(eid);pivot_map[str(r.pivot_id)]=eid

        # Liquidity interactions and their later reclaim are separate events.
        for _,r in case_rows[case_rows.event.isin(["CANDIDATE_SSL_SWEEP","CANDIDATE_BSL_SWEEP"])].iterrows():
            frame=str(r.frame);bar_delta=DUR[frame]
            sweep_time=dt(r.event_time)
            if sweep_time>cut:
                continue
            pivot_id=str(r.pivot_id)
            direction="SELL_SIDE" if r.event=="CANDIDATE_SSL_SWEEP" else "BUY_SIDE"
            interaction_id=f"{pivot_id}:{direction}:{sweep_time.isoformat()}"
            sweep_id=f"{cid}:{interaction_id}:BREACH"
            if sweep_id not in event_ids:
                level=float(r.level);extreme=float(r.sweep_extreme)
                e=EvidenceEvent(
                    event_id=sweep_id,symbol=symbol,timeframe=frame,kind="POOL_BREACH_CANDIDATE",
                    occurred_at=sweep_time-bar_delta,known_at=sweep_time,
                    source_ref=f"independent_structure_events:{cid}:{pivot_id}:{sweep_time.isoformat()}",
                    side=direction,pool_id=pivot_id,interaction_id=interaction_id,
                    price_low=min(level,extreme),price_high=max(level,extreme),
                    reference_price=level,
                    attributes={"pivot_family":r.family,
                                "reclaim_confirmed":bool(r.reclaim_confirmed) if pd.notna(r.reclaim_confirmed) else False,
                                "sweep_extreme":extreme},
                )
                g.add_event(e);event_ids.add(sweep_id)
                if pivot_id in pivot_map:
                    rid=f"{cid}:pivot-context:{pivot_id}:{sweep_id}"
                    g.add_relation(CausalRelation(rid,pivot_map[pivot_id],sweep_id,
                                                  RelationKind.CONTEXT_FOR,
                                                  "The confirmed pivot is the reference level for this interaction."))
                    rel_ids.add(rid)
                claim_id=f"{sweep_id}:claim"
                g.add_claim(EvidenceClaim(
                    claim_id=claim_id,school="RAW_STRUCTURE",
                    statement=f"{direction} candidate wick breach of confirmed pivot at {level}",
                    state=SupportState.SUPPORTED,
                    evidence_ids=(sweep_id,),counter_evidence_ids=(),known_at=sweep_time,
                ));claim_ids.add(claim_id)

            reclaim_time=None if pd.isna(r.reclaim_time) else dt(r.reclaim_time)
            reclaim_id=None
            if pd.notna(r.reclaim_confirmed) and bool(r.reclaim_confirmed) and reclaim_time is not None and reclaim_time<=cut:
                reclaim_id=f"{cid}:{interaction_id}:RECLAIM"
                if reclaim_id not in event_ids:
                    close=float(r.reclaim_close)
                    e=EvidenceEvent(
                        event_id=reclaim_id,symbol=symbol,timeframe=frame,kind="POOL_RECLAIM",
                        occurred_at=reclaim_time,known_at=reclaim_time,
                        source_ref=f"independent_structure_events:{cid}:{pivot_id}:reclaim",
                        side=direction,pool_id=pivot_id,interaction_id=interaction_id,
                        reference_price=float(r.level),
                        attributes={"reclaim_close":close,
                                    "bars_sweep_to_reclaim":int(r.bars_sweep_to_reclaim)},
                    )
                    g.add_event(e);event_ids.add(reclaim_id)
                    if sweep_time<reclaim_time:
                        rid=f"{cid}:breach-precedes-reclaim:{interaction_id}"
                        g.add_relation(CausalRelation(rid,sweep_id,reclaim_id,
                                                      RelationKind.PRECEDES,
                                                      "The breach bar completed before the reclaim bar."))
                        rel_ids.add(rid)
                    claim_id=f"{reclaim_id}:claim"
                    g.add_claim(EvidenceClaim(
                        claim_id=claim_id,school="RAW_STRUCTURE",
                        statement=f"Price closed back through the {direction} reference level",
                        state=SupportState.SUPPORTED,
                        evidence_ids=(sweep_id,reclaim_id),counter_evidence_ids=(),
                        known_at=reclaim_time,
                    ));claim_ids.add(claim_id)

            mss_time=None if pd.isna(r.candidate_mss_close_break_time) else dt(r.candidate_mss_close_break_time)
            if mss_time is not None and mss_time<=cut:
                if reclaim_id is None or reclaim_time is None or reclaim_time>=mss_time:
                    raise AssertionError(f"{cid}: candidate close-break lacks a strictly prior reclaim for {pivot_id}")
                mss_id=f"{cid}:{interaction_id}:CLOSE_BREAK"
                if mss_id not in event_ids:
                    e=EvidenceEvent(
                        event_id=mss_id,symbol=symbol,timeframe=frame,
                        kind="OPPOSING_PIVOT_CLOSE_BREAK_CANDIDATE",
                        occurred_at=mss_time,known_at=mss_time,
                        source_ref=f"independent_structure_events:{cid}:{pivot_id}:candidate_mss",
                        side="BULLISH" if direction=="SELL_SIDE" else "BEARISH",
                        pool_id=pivot_id,
                        reference_price=None if pd.isna(r.candidate_mss_level) else float(r.candidate_mss_level),
                        attributes={"opposing_pivot_time":None if pd.isna(r.opposing_swing_pivot_time) else str(r.opposing_swing_pivot_time),
                                    "opposing_pivot_known_time":None if pd.isna(r.opposing_swing_known_time) else str(r.opposing_swing_known_time),
                                    "body_atr":None if pd.isna(r.candidate_displacement_body_atr) else float(r.candidate_displacement_body_atr),
                                    "range_atr":None if pd.isna(r.candidate_displacement_range_atr) else float(r.candidate_displacement_range_atr)},
                    )
                    g.add_event(e);event_ids.add(mss_id)
                    if reclaim_id is not None and reclaim_time is not None and reclaim_time<mss_time:
                        rid=f"{cid}:reclaim-precedes-close-break:{interaction_id}"
                        g.add_relation(CausalRelation(rid,reclaim_id,mss_id,
                                                      RelationKind.PRECEDES,
                                                      "The reclaim was knowable before the opposing-pivot close-break."))
                        rel_ids.add(rid)
                    claim_id=f"{mss_id}:claim"
                    mss_evidence=[sweep_id,mss_id]
                    if reclaim_id is not None:
                        mss_evidence.append(reclaim_id)
                    if pivot_id in pivot_map:
                        mss_evidence.append(pivot_map[pivot_id])
                    g.add_claim(EvidenceClaim(
                        claim_id=claim_id,school="RAW_STRUCTURE",
                        statement="Close crossed a previously confirmed opposing pivot after the candidate interaction sequence",
                        state=SupportState.SUPPORTED,
                        evidence_ids=tuple(dict.fromkeys(mss_evidence)),
                        counter_evidence_ids=(),known_at=mss_time,
                    ));claim_ids.add(claim_id)

                # Origin zone is only a candidate; it is identified later than
                # the candle itself and is not automatically called an OB.
                if pd.notna(r.candidate_origin_candle_time):
                    origin_time=dt(r.candidate_origin_candle_time)
                    origin_id=f"{cid}:{interaction_id}:ORIGIN_CANDIDATE"
                    if origin_id not in event_ids:
                        e=EvidenceEvent(
                            event_id=origin_id,symbol=symbol,timeframe=frame,
                            kind="OPPOSING_CANDLE_ORIGIN_CANDIDATE",
                            occurred_at=origin_time-bar_delta,known_at=mss_time,
                            source_ref=f"independent_structure_events:{cid}:{pivot_id}:origin",
                            side="BULLISH" if direction=="SELL_SIDE" else "BEARISH",
                            price_low=None if pd.isna(r.candidate_origin_zone_low) else float(r.candidate_origin_zone_low),
                            price_high=None if pd.isna(r.candidate_origin_zone_high) else float(r.candidate_origin_zone_high),
                            attributes={"origin_candle_time":str(r.candidate_origin_candle_time),
                                        "not_validated_as_order_block":True},
                        )
                        g.add_event(e);event_ids.add(origin_id)
                        rid=f"{cid}:origin-context:{origin_id}:{mss_id}"
                        g.add_relation(CausalRelation(rid,origin_id,mss_id,
                                                      RelationKind.CONTEXT_FOR,
                                                      "Candidate origin zone associated with this close-break; not OB-certified."))
                        rel_ids.add(rid)

        # Deduplicate geometric FVGs across pivot-sensitivity copies.
        q=gaps[(gaps.case_id==cid)&(gaps.formation_dt<=pd.Timestamp(cut))]
        for _,r in q.drop_duplicates(["frame","formation_time","zone_low","zone_high","event"]).iterrows():
            formed=dt(r.formation_time)
            eid=f"{cid}:{r.frame}:{r.event}:{formed.isoformat()}:{r.zone_low}:{r.zone_high}"
            if eid in event_ids:
                continue
            side="BULLISH" if r.event=="BULL_FVG" else "BEARISH"
            e=EvidenceEvent(
                event_id=eid,symbol=symbol,timeframe=r.frame,kind="GEOMETRIC_FVG",
                occurred_at=formed,known_at=formed,
                source_ref=f"independent_fvg_events:{cid}:{r.frame}:{formed.isoformat()}",
                side=side,price_low=float(r.zone_low),price_high=float(r.zone_high),
                attributes={"gap_size":float(r.gap_size),
                            "gap_over_atr":None if pd.isna(r.gap_over_atr) else float(r.gap_over_atr),
                            "geometry_only":True},
            )
            g.add_event(e);event_ids.add(eid)
            claim_id=f"{eid}:claim"
            g.add_claim(EvidenceClaim(
                claim_id=claim_id,school="RAW_GEOMETRY",
                statement=f"{side} three-candle wick-gap geometry exists",
                state=SupportState.SUPPORTED,evidence_ids=(eid,),
                counter_evidence_ids=(),known_at=formed,
            ));claim_ids.add(claim_id)

        g.validate_pool_interactions()
        g.validate_no_future_relations()
        snap=g.snapshot(cut)
        payload={
            "case_id":cid,"symbol":symbol,"decision_time":cut.isoformat(),
            "fill_time":fill.isoformat(),"fill_delay_minutes":(fill-cut).total_seconds()/60,
            "outcome":trade.get("class"),
            "decision_state":DecisionState.NO_TRADE.value,
            "decision_reason":"Research evidence graph only; no fully validated execution decision is produced.",
            "event_count":len(snap.events),"relation_count":len(snap.relations),
            "claim_count":len(snap.claims),
            "events":[event_json(e) for e in snap.events],
            "relations":[asdict(r) | {"kind":r.kind.value} for r in snap.relations],
            "claims":[asdict(cl) | {"state":cl.state.value,"known_at":cl.known_at.isoformat()}
                      for cl in snap.claims],
        }
        (OUT/f"{cid}.json").write_text(json.dumps(payload,indent=2,default=str)+"\n")
        manifest.append({k:payload[k] for k in ("case_id","symbol","decision_time","fill_time",
                         "fill_delay_minutes","outcome","decision_state","event_count",
                         "relation_count","claim_count")})
        print(f"[GRAPH] {cid} events={len(snap.events)} relations={len(snap.relations)} claims={len(snap.claims)}")
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"[DONE] evidence_graph_cases={len(manifest)}")

if __name__=="__main__":
    main()
