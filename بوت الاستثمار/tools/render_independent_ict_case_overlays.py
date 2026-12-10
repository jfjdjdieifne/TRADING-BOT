"""Render causal multi-timeframe overlays for the 13 blind cases.

The chart is cut at the engine's actual setup timestamp, not the later fill.
All marks are independent candidate events; none are promoted to definitive
ICT labels. Incomplete higher-timeframe bars are excluded.
"""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import reconstruct_independent_ict_events as independent

ENGINE=Path("spot-engine-narrative-event-tape")
INDEP=Path("spot-independent-structure-ledger")
OUT=Path("spot-forensic-reconciliation")/"annotated_cases"
CASES=[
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
FRAMES=[("4H","4h",48,120),("1H","1h",12,120),("15M","15min",3,120),("5M","5min",1,180)]

def draw_candles(ax,d,title,max_bars):
    d=d.tail(max_bars)
    if d.empty:
        ax.set_title(title+" — no complete bars")
        return d
    for x,(_,r) in enumerate(d.iterrows()):
        up=r.Close>=r.Open
        body_low=min(r.Open,r.Close)
        body_h=max(abs(r.Close-r.Open),(r.High-r.Low)*0.008,1e-12)
        ax.vlines(x,r.Low,r.High,linewidth=0.65)
        ax.add_patch(Rectangle((x-0.30,body_low),0.60,body_h,
                               fill=up,linewidth=0.55))
    ticks=list(range(0,len(d),max(1,len(d)//6)))
    ax.set_xticks(ticks)
    ax.set_xticklabels([d.index[x].strftime("%m-%d %H:%M") for x in ticks],
                       rotation=20,ha="right",fontsize=6)
    ax.set_title(title,loc="left",fontsize=8)
    ax.grid(alpha=0.16)
    ax.tick_params(axis="y",labelsize=7)
    return d

def x_for(d,t):
    if d.empty or pd.isna(t):
        return None
    ts=pd.Timestamp(t)
    if ts < d.index.min() or ts > d.index.max():
        return None
    i=int(d.index.searchsorted(ts,side="left"))
    if i>=len(d):
        return None
    return i

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    contexts=pd.read_csv(ENGINE/"engine_setup_contexts.csv")
    trades=pd.read_csv(ENGINE/"engine_trades.csv")
    events=pd.read_csv(INDEP/"independent_structure_events.csv")
    gaps=pd.read_csv(INDEP/"independent_fvg_events.csv")
    contexts["setup_dt"]=pd.to_datetime(contexts.setup_time,utc=True)
    trades["fill_dt"]=pd.to_datetime(trades.entry_time,utc=True)
    events["event_dt"]=pd.to_datetime(events.event_time,utc=True)
    events["mss_dt"]=pd.to_datetime(events.candidate_mss_close_break_time,utc=True,errors="coerce")
    gaps["formation_dt"]=pd.to_datetime(gaps.formation_time,utc=True)
    manifest=[]
    for cid,symbol,fill_s,entry,stop in CASES:
        fill=pd.Timestamp(fill_s,tz="UTC");sym=symbol+"_5m"
        t=trades[(trades.symbol==sym)&(trades.fill_dt==fill)&
                 ((trades.entry_price-entry).abs()<1e-9)&
                 ((trades.stop_price-stop).abs()<1e-9)]
        if len(t)!=1:
            raise AssertionError(f"{cid}: expected one exact trade, got {len(t)}")
        tr=t.iloc[0]
        ctx=contexts[(contexts.symbol==sym)&(contexts.exec_tf==tr.exec_tf)&
                     (contexts.setup_completion_idx==tr.setup_completion_idx)&
                     ((contexts.entry-entry).abs()<1e-9)&
                     ((contexts.stop-stop).abs()<1e-9)]
        if len(ctx)!=1:
            raise AssertionError(f"{cid}: expected one exact setup context, got {len(ctx)}")
        c=ctx.iloc[0];setup=pd.Timestamp(c.setup_time)
        raw=independent.load_case(symbol,fill)
        fig,axes=plt.subplots(4,1,figsize=(16,13),constrained_layout=True)
        case_events=events[(events.case_id==cid)&(events.event_dt<=setup)]
        case_gaps=gaps[(gaps.case_id==cid)&(gaps.formation_dt<=setup)]
        overlay_rows=[]
        for ax,(label,rule,expected,max_bars) in zip(axes,FRAMES):
            d=independent.make_tf(raw,rule,expected)
            d=d.loc[d.index<=setup]
            d=draw_candles(ax,d,f"{label} — {symbol} | complete bars through setup",max_bars)
            if d.empty:
                continue
            ax.axhline(entry,linestyle="--",linewidth=0.8)
            ax.axhline(stop,linestyle=":",linewidth=0.8)
            fr=label
            # Latest candidate SSL and BSL level for each pivot sensitivity.
            for family,kind in (("SSL","CANDIDATE_SSL_SWEEP"),("BSL","CANDIDATE_BSL_SWEEP")):
                for k in (2,3,5):
                    q=case_events[(case_events.frame==fr)&
                                  (case_events.family==f"WICK_PIVOT_K{k}")&
                                  (case_events.event==kind)].sort_values("event_dt")
                    if q.empty:
                        continue
                    r=q.iloc[-1]
                    xx=x_for(d,r.event_dt)
                    if xx is not None:
                        ax.axhline(float(r.level),xmin=0,xmax=1,linewidth=0.55,
                                   linestyle="--" if family=="SSL" else ":",
                                   alpha=0.55)
                        ax.annotate(f"{family}? K{k}",(xx,float(r.level)),
                                    xytext=(3,4),textcoords="offset points",
                                    fontsize=5,rotation=0)
                    overlay_rows.append({"case_id":cid,"frame":fr,"kind":family,
                                         "pivot_span":k,"event_time":str(r.event_time),
                                         "pivot_time":str(r.pivot_time),"level":float(r.level),
                                         "reclaim_time":r.reclaim_time})
            # Latest candidate close-break for each pivot sensitivity.
            for k in (2,3,5):
                q=case_events[(case_events.frame==fr)&
                              (case_events.family==f"WICK_PIVOT_K{k}")&
                              (case_events.event=="CANDIDATE_SSL_SWEEP")&
                              case_events.mss_dt.notna()&
                              (case_events.mss_dt<=setup)].sort_values("mss_dt")
                if q.empty:
                    continue
                r=q.iloc[-1];xx=x_for(d,r.mss_dt)
                if xx is not None:
                    ax.axvline(xx,linewidth=0.7,linestyle="-.",alpha=0.7)
                    ax.annotate(f"MSS? K{k} {float(r.candidate_displacement_body_atr):.2f}ATR",
                                (xx,d.Low.min()),xytext=(2,6),textcoords="offset points",
                                fontsize=5,rotation=90,va="bottom")
                overlay_rows.append({"case_id":cid,"frame":fr,"kind":"MSS_CANDIDATE",
                                     "pivot_span":k,"event_time":str(r.candidate_mss_close_break_time),
                                     "pivot_id":r.pivot_id,
                                     "body_atr":r.candidate_displacement_body_atr})
            # Latest two geometric FVGs per direction; geometry only.
            for gap_kind in ("BULL_FVG","BEAR_FVG"):
                q=case_gaps[(case_gaps.frame==fr)&(case_gaps.event==gap_kind)].sort_values("formation_dt").tail(2)
                for _,g in q.iterrows():
                    x0=x_for(d,g.formation_dt)
                    if x0 is None:
                        continue
                    ax.add_patch(Rectangle((x0,float(g.zone_low)),
                                           max(0.8,len(d)-x0),float(g.zone_high-g.zone_low),
                                           alpha=0.12,linewidth=0.4,fill=True))
                    overlay_rows.append({"case_id":cid,"frame":fr,"kind":gap_kind,
                                         "formation_time":str(g.formation_time),
                                         "zone_low":float(g.zone_low),"zone_high":float(g.zone_high)})
        delay=(fill-setup).total_seconds()/60
        fig.suptitle(
            f"{cid} {symbol} | outcome={tr.get('class')} | setup={setup} | "
            f"fill={fill} (+{delay:.0f}m) | engine flow 1H/4H="
            f"{c.nar_flow_1h}/{c.nar_flow_4h} | 1H raid={c.nar_raid_low_1h}\n"
            "Independent candidates only: SSL?/BSL?/MSS? and geometric FVG; not certified ICT labels",
            fontsize=10)
        fig.savefig(OUT/f"{cid}_independent_overlay.png",dpi=150)
        plt.close(fig)
        manifest.append({"case_id":cid,"symbol":symbol,"setup_time":str(setup),
                         "fill_time":str(fill),"fill_delay_minutes":delay,
                         "outcome":tr.get("class"),"overlay_events":len(overlay_rows),
                         "image":f"{cid}_independent_overlay.png"})
        pd.DataFrame(overlay_rows).to_csv(OUT/f"{cid}_overlay_events.csv",index=False)
        print(f"[OVERLAY] {cid} setup={setup} fill_delay={delay:.0f}m events={len(overlay_rows)}")
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"[DONE] annotated_cases={len(manifest)} output={OUT}")

if __name__=="__main__":
    main()
