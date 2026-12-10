"""Capture the exact 1H/4H narrative-box event tape without modifying strategy logic.

Runs the same strict short-window engine path, instrumenting ChartCanvas.on_bar
in memory. Exports box creation/state transitions, box raids with exact UID and
boundary, and per-bar narrative state. The strategy source itself is untouched.
"""
from __future__ import annotations
import csv, json, os, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import strategy_v36_ict_champion as strategy

DATA_DIR = ROOT / "data" / "binance_5m"
START = os.getenv("HALAL_SPOT_AUDIT_START", "2023-03-01")
END = os.getenv("HALAL_SPOT_AUDIT_END", "2023-05-01")
WARMUP_DAYS = int(os.getenv("HALAL_SPOT_AUDIT_WARMUP_DAYS", "60"))
OUT = Path("spot-engine-narrative-event-tape")
BOX_LISTS = {
    "RED": "reds", "BLUE": "blues", "BULL_FVG": "yellows_b",
    "BEAR_FVG": "yellows_s", "BULL_OB_CANDIDATE": "greens",
}

def main():
    if not DATA_DIR.exists():
        raise FileNotFoundError(DATA_DIR)
    OUT.mkdir(parents=True, exist_ok=True)
    Canvas = strategy.ChartCanvas
    original = Canvas.on_bar
    original_init = Canvas.__init__
    Engine = strategy.ICTBoxEngine
    original_narrative = Engine._narrative
    original_seek_setup = Engine._seek_setup
    symbols = strategy.discover_symbols(DATA_DIR)
    if getattr(strategy, "V54_MODE", None) == "b6_seat":
        priority = ["AVAXUSDT", "ADAUSDT", "XRPUSDT", "ETHUSDT", "LINKUSDT",
                    "BNBUSDT", "SOLUSDT", "BTCUSDT"]
        symbols = sorted(symbols, key=lambda x: (priority.index(x.replace("_5m", ""))
                          if x.replace("_5m", "") in priority else 99))
    narrative_canvas_no = 0
    events = []
    snapshots = []
    entry_contexts = []
    pending_context_row = {}
    last_canvas_time = {}
    seen = {}

    def record(kind, canvas, **fields):
        events.append({
            "event": kind, "tf": canvas.tf,
            "bar_index": len(canvas.bars)-1,
            "bar_time": str(canvas.bars[-1][0]) if False else None,
            **fields,
        })

    def instrumented_init(self, tf, narrative=False):
        nonlocal narrative_canvas_no
        original_init(self, tf, narrative)
        if narrative:
            symbol_index = narrative_canvas_no // 2
            self.audit_symbol = symbols[symbol_index] if symbol_index < len(symbols) else "UNKNOWN"
            narrative_canvas_no += 1

    def instrumented(self, o, h, l, c, v, idx, time=None):
        last_canvas_time[self] = time
        if not self.narrative:
            return original(self, o, h, l, c, v, idx, time)

        prev_states = seen.setdefault(self, {})
        raid_dn_n, raid_up_n = len(self.raids_dn), len(self.raids_up)
        result = original(self, o, h, l, c, v, idx, time)

        current = {}
        for label, attr in BOX_LISTS.items():
            for box in getattr(self, attr, []):
                current[box.uid] = (label, box)
                old = prev_states.get(box.uid)
                if old is None:
                    events.append({
                        "event":"BOX_CREATED", "symbol":getattr(self,"audit_symbol","UNKNOWN"), "tf":self.tf, "event_time":str(time),
                        "box_type":label, "box_uid":box.uid, "box_start_idx":box.start_idx,
                        "box_creation_time":str(box.time), "box_bottom":box.y_bottom,
                        "box_top":box.y_top, "box_state":box.state,
                        "structural":bool(getattr(box,"structural",False)),
                    })
                elif old[1] != box.state or old[2] != bool(getattr(box,"structural",False)):
                    events.append({
                        "event":"BOX_STATE_CHANGE" if old[1] != box.state else "BOX_SEMANTIC_CHANGE",
                        "symbol":getattr(self,"audit_symbol","UNKNOWN"), "tf":self.tf, "event_time":str(time),
                        "box_type":label, "box_uid":box.uid, "box_start_idx":box.start_idx,
                        "box_creation_time":str(box.time), "box_bottom":box.y_bottom,
                        "box_top":box.y_top, "prior_state":old[1], "box_state":box.state,
                        "structural":bool(getattr(box,"structural",False)),
                    })
        # Record the precise box(es) whose active boundary generated each raid.
        dn_new = self.raids_dn[raid_dn_n:]
        dn_boxes = [b for b in self.blues if b.state=="ACTIVE" and l < b.y_bottom and c > b.y_bottom]
        if len(dn_new) != len(dn_boxes):
            raise AssertionError("SSL raid-to-box UID mapping is not one-to-one")
        for ev, box in zip(dn_new, dn_boxes):
            events.append({
                "event":"ENGINE_SSL_BOX_RAID", "symbol":getattr(self,"audit_symbol","UNKNOWN"), "tf":self.tf,
                "event_time":str(ev.get("time",time)), "bar_index":ev.get("idx"),
                "box_type":"BLUE", "box_uid":box.uid, "box_start_idx":box.start_idx,
                "box_creation_time":str(box.time), "box_bottom":box.y_bottom,
                "box_top":box.y_top, "sweep_extreme":float(l),
                "reclaim_close":float(c), "bars_from_box_creation":idx-box.start_idx,
            })
        up_new = self.raids_up[raid_up_n:]
        up_boxes = [b for b in self.reds if b.state=="ACTIVE" and h > b.y_top and c < b.y_top]
        if len(up_new) != len(up_boxes):
            raise AssertionError("BSL raid-to-box UID mapping is not one-to-one")
        for ev, box in zip(up_new, up_boxes):
            events.append({
                "event":"ENGINE_BSL_BOX_RAID", "symbol":getattr(self,"audit_symbol","UNKNOWN"), "tf":self.tf,
                "event_time":str(ev.get("time",time)), "bar_index":ev.get("idx"),
                "box_type":"RED", "box_uid":box.uid, "box_start_idx":box.start_idx,
                "box_creation_time":str(box.time), "box_bottom":box.y_bottom,
                "box_top":box.y_top, "sweep_extreme":float(h),
                "reclaim_close":float(c), "bars_from_box_creation":idx-box.start_idx,
            })
        # Narrative state is captured on every completed 1H/4H candle.
        snapshots.append({
            "symbol":getattr(self,"audit_symbol","UNKNOWN"), "tf":self.tf, "bar_index":idx, "bar_time":str(time),
            "open":float(o), "high":float(h), "low":float(l), "close":float(c),
            "flow":self.flow(), "raid_low_reclaimed":self.raid_low_reclaimed(),
            "raid_high_failed":self.raid_high_failed(),
            "last_red_break_idx":self.last_red_break_idx,
            "last_blue_chop_idx":self.last_blue_chop_idx,
            "last_ssl_raid":None if not self.raids_dn else str(self.raids_dn[-1].get("time")),
            "last_bsl_raid":None if not self.raids_up else str(self.raids_up[-1].get("time")),
            "purple_low":None if self.purple is None else self.purple.y_bottom,
            "purple_high":None if self.purple is None else self.purple.y_top,
        })
        seen[self] = {uid:(label,box.state,bool(getattr(box,'structural',False))) for uid,(label,box) in current.items()}
        return result

    def instrumented_narrative(self, entry, stop, risk):
        result = original_narrative(self, entry, stop, risk)
        n1, n4 = getattr(self, "nar1", None), getattr(self, "nar4", None)
        t1 = last_canvas_time.get(n1) if n1 is not None else None
        t4 = last_canvas_time.get(n4) if n4 is not None else None
        exec_time = last_canvas_time.get(getattr(self, "exec_canvas", None))
        entry_contexts.append({
            "symbol": self.symbol, "exec_tf": self.exec_tf,
            "setup_time": str(exec_time),
            "narrative_1h_time": str(t1), "narrative_4h_time": str(t4),
            "entry": float(entry), "stop": float(stop), "risk": float(risk),
            "setup_completion_idx": None,
            "exec_canvas_bar_idx": (len(self.exec_canvas.bars)-1
                                    if getattr(self, "exec_canvas", None) is not None
                                    else None),
            **{k: result.get(k) for k in (
                "nar_flow_1h", "nar_flow_4h", "nar_raid_low_1h",
                "nar_raid_high_1h", "nar_raid_high_4h", "nar_range_pos_4h",
                "nar_in_demand_1h", "nar_in_demand_4h",
                "nar_unicorn_1h", "nar_unicorn_4h", "nar_unicorn_exec",
                "nar_ifvg_r_1h", "nar_ifvg_r_4h", "nar_board",
            )},
            "last_1h_ssl_raid": None if n1 is None or not n1.raids_dn else str(n1.raids_dn[-1].get("time")),
            "last_4h_ssl_raid": None if n4 is None or not n4.raids_dn else str(n4.raids_dn[-1].get("time")),
            "last_1h_red_break_idx": None if n1 is None else n1.last_red_break_idx,
            "last_1h_blue_chop_idx": None if n1 is None else n1.last_blue_chop_idx,
            "last_4h_red_break_idx": None if n4 is None else n4.last_red_break_idx,
            "last_4h_blue_chop_idx": None if n4 is None else n4.last_blue_chop_idx,
        })
        pending_context_row[self] = len(entry_contexts) - 1
        return result

    def instrumented_seek_setup(self, *args, **kwargs):
        prior_setup = getattr(self, "setup", None)
        result = original_seek_setup(self, *args, **kwargs)
        row_i = pending_context_row.pop(self, None)
        current_setup = getattr(self, "setup", None)
        if row_i is not None and current_setup is not None and current_setup is not prior_setup:
            entry_contexts[row_i]["setup_completion_idx"] = current_setup.gate_idx
        return result

    Canvas.__init__ = instrumented_init
    Canvas.on_bar = instrumented
    Engine._narrative = instrumented_narrative
    Engine._seek_setup = instrumented_seek_setup
    run = None
    try:
        os.environ["HALAL_SPOT_STRICT_DATA_PIPELINE"] = "1"
        os.environ.pop("HALAL_SPOT_EXCLUDE_ZERO_VOLUME_FLAT", None)
        end_inclusive=(pd.Timestamp(END)-pd.Timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S")
        run = strategy.run_backtest(DATA_DIR, START, end_inclusive,
                                    warmup_days=WARMUP_DAYS, tag="narrative-event-tape")
    finally:
        Canvas.on_bar = original
        Canvas.__init__ = original_init
        Engine._narrative = original_narrative
        Engine._seek_setup = original_seek_setup
        os.environ.pop("HALAL_SPOT_STRICT_DATA_PIPELINE", None)
    if run is None:
        raise RuntimeError("run_backtest returned no run object")
    pd.DataFrame(run.get("trades", [])).to_csv(OUT/"engine_trades.csv", index=False)
    for name, rows in (("engine_narrative_events.csv",events),
                       ("engine_narrative_state.csv",snapshots),
                       ("engine_setup_contexts.csv",entry_contexts)):
        if rows:
            fields=sorted({k for row in rows for k in row})
            with (OUT/name).open("w",newline="",encoding="utf-8") as f:
                w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
        else:
            (OUT/name).write_text("",encoding="utf-8")
    summary={
        "study":"HALAL_SPOT_ENGINE_NARRATIVE_EVENT_TAPE",
        "strategy_source_unchanged":True,
        "strict_data_pipeline":True,
        "period_start":START,"period_end_exclusive":END,"warmup_days":WARMUP_DAYS,
        "event_rows":len(events),"state_rows":len(snapshots),
        "setup_context_rows":len(entry_contexts),
        "trade_rows":len(run.get("trades", [])),
        "event_counts":{k:sum(1 for e in events if e["event"]==k)
                        for k in sorted({e["event"] for e in events})},
        "guardrails":[
            "This is a read-only in-memory instrumentation of the existing engine.",
            "No strategy parameters or execution rules were changed.",
            "Box raids are not relabelled as classic swing-pivot liquidity raids.",
            "The output records exact engine box UIDs, geometry, creation and event times.",
        ],
    }
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2),flush=True)

if __name__=="__main__":
    main()
