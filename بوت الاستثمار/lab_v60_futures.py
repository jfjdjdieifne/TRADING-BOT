#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v60_futures.py -- v60 futures lab.
Phase 1 forensic on the v59 books + Phase 2/3 arms:
  g1 = long-only, x4_p1_shield exact, futures fee 0.04%, UNCHOKED at 1x
  g2 = long+short free merge (one seat, shared-cash sequential resim)
  g3 = long free + smart short (forensic HTF filter on shorts)
SHORT = same ICT long logic on the reciprocal tape (as v59).
Cells cached in results/v60_cells/<arm>__<win>__<slip>.json; finished
window books are skipped. Single process only.
USAGE: forensic | gate1 | gate2 <arms csv>
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import strategy_v59_futures_engine as SF
import lab_v50_tournament as T

ENG = T.RES / "v60_engine"; ENG.mkdir(parents=True, exist_ok=True)
RAW = T.RES / "v60_engine_raw"; RAW.mkdir(parents=True, exist_ok=True)
CELLS = T.RES / "v60_cells"; CELLS.mkdir(parents=True, exist_ok=True)
T.REP.render = lambda: None
DATA = HERE / "data" / "binance_5m"
INV = HERE / "data" / "binance_5m_inv"
WINS60 = dict(T.WINDOWS); WINS60["NOV26"] = ("2026-11-01", "2026-11-21")
GATE1_WINS = ("W1", "MOD_Y2", "OLD7")
GATE2_WINS = ("W2", "MOD_Y1")
ALL_WINS = ("W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2")
FCOST = 0.0004
for n in ["gL", "gS"]:
    T.V50_SPEC[n] = ("p1_knife", -0.25)
_orig_apply = T.apply


def apply_fut(mode, bps):
    _orig_apply(mode, bps)
    SF.V52_MODE = "m5_kz"; SF.V52_DEPTH = 0.35
    SF.V53_MODE = "off"; SF.V54_MODE = "off"; SF.V55_MODE = "off"; SF.V56_MODE = "off"
    SF.V57_MODE = "u1_stop_streak"
    SF.V58_MODE = "x4_p1_shield"          # the v58 shield winner, NOT x6
    SF.FUT_LEVERAGE = 1.0                  # unchoked at 1x: no cap applied


def run_pass(mode, wins, data_dir):
    T.S = SF; T.ENG = RAW
    T.apply = lambda m, bps: apply_fut(m, bps)
    for win in wins:
        a, b = WINS60[win]
        T.run_cell(mode, win, 0, data_dir, a, b)
        src = RAW / f"{mode}__{win}__0.json"
        cell = CELLS / f"{mode}__{win}__0.json"
        if src.exists() and not cell.exists():
            cell.write_text(src.read_text())
    T.apply = _orig_apply


def ensure_inv():
    if INV.exists() and len(list(INV.glob("*/*.csv.gz"))) > 300:
        return
    INV.mkdir(parents=True, exist_ok=True)
    for symdir in sorted(DATA.glob("*_5m")):
        out = INV / symdir.name; out.mkdir(exist_ok=True)
        for f in sorted(symdir.glob("*.csv.gz")):
            p = out / f.name
            if p.exists():
                continue
            d = pd.read_csv(f)
            q = pd.DataFrame({"Datetime": d["Datetime"],
                              "Open": 1.0 / d["Open"], "High": 1.0 / d["Low"],
                              "Low": 1.0 / d["High"], "Close": 1.0 / d["Close"],
                              "Volume": d["Volume"]})
            q.to_csv(p, index=False, compression="gzip")
    print("inverted tape ready:", len(list(INV.glob('*/*.csv.gz'))), flush=True)


# ------------------------------------------------------------------ forensic
def _seg(d, mask):
    s = d[mask]
    if not len(s):
        return {"n": 0, "net": 0.0, "pf": 0.0, "wr": 0.0, "golden%": 0.0}
    w, l = s[s.net_pnl > 0], s[s.net_pnl < 0]
    return {"n": int(len(s)), "net": round(float(s.net_pnl.sum()), 2),
            "pf": round(float(w.net_pnl.sum() / -l.net_pnl.sum()), 3) if len(l) and l.net_pnl.sum() < 0 else 0.0,
            "wr": round(float((s.net_pnl > 0).mean() * 100), 1),
            "golden%": round(float((s.mfe_R >= 3.0).mean() * 100), 1)}


def forensic():
    out = {}
    books = {}
    for side, pat in (("LONG", "fL"), ("SHORT", "fS")):
        frames = []
        for w in ALL_WINS:
            p = T.RES / "v59_engine_raw" / f"{pat}__{w}__0.csv"
            if p.exists():
                d = pd.read_csv(p); d["win"] = w; frames.append(d)
        if frames:
            d = pd.concat(frames, ignore_index=True)
            d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
            d = d.sort_values("entry_time").reset_index(drop=True)
            # causal real-loss streak at entry (R <= -0.50 = real loss, x4 law)
            streak, cur = [], 0
            for r in d.R:
                streak.append(cur)
                cur = cur + 1 if r <= -0.50 else 0
            d["streak_at_entry"] = streak
            books[side] = d
    for side, d in books.items():
        f = {}
        f["risk_band"] = {
            "<0.35": _seg(d, d.risk_pct < 0.35),
            "0.35-0.75": _seg(d, (d.risk_pct >= 0.35) & (d.risk_pct <= 0.75)),
            ">0.75": _seg(d, d.risk_pct > 0.75)}
        f["htf_4h"] = {v: _seg(d, d.nar_flow_4h == v) for v in ("BULL", "BEAR")}
        f["htf_1h"] = {v: _seg(d, d.nar_flow_1h == v) for v in ("BULL", "BEAR")}
        f["htf_both_aligned"] = {
            "aligned": _seg(d, (d.nar_flow_4h == "BULL") & (d.nar_flow_1h == "BULL")),
            "mixed": _seg(d, (d.nar_flow_4h == "BULL") != (d.nar_flow_1h == "BULL")),
            "counter": _seg(d, (d.nar_flow_4h == "BEAR") & (d.nar_flow_1h == "BEAR"))}
        f["streak"] = {"0": _seg(d, d.streak_at_entry == 0),
                       "1": _seg(d, d.streak_at_entry == 1),
                       ">=2": _seg(d, d.streak_at_entry >= 2)}
        elite = ["ADAUSDT_5m", "AVAXUSDT_5m", "ETHUSDT_5m", "LINKUSDT_5m",
                 "BNBUSDT_5m", "XRPUSDT_5m", "BTCUSDT_5m"]
        f["coins"] = {"elite7": _seg(d, d.symbol.isin(elite)),
                      "SOL": _seg(d, d.symbol == "SOLUSDT_5m"),
                      "other": _seg(d, ~d.symbol.isin(elite + ["SOLUSDT_5m"]))}
        if "nar_unicorn_exec" in d:
            f["unicorn"] = {"yes": _seg(d, d.nar_unicorn_exec == True),  # noqa: E712
                            "no": _seg(d, d.nar_unicorn_exec != True)}  # noqa: E712
        if "disp_bos" in d:
            # CAUTION: engine sets disp_bos AFTER entry (post-entry BOS,
            # line ~4680) -> NOT a causal entry feature; reported only to
            # warn against using it as an entry filter (lookahead).
            f["disp_bos_POSTENTRY_lookahead"] = {"yes": _seg(d, d.disp_bos == True),  # noqa: E712
                                                 "no": _seg(d, d.disp_bos != True)}  # noqa: E712
        if "entry_target_R" in d:
            f["target_R"] = {"<3": _seg(d, d.entry_target_R < 3),
                             "3-6": _seg(d, (d.entry_target_R >= 3) & (d.entry_target_R < 6)),
                             ">=6": _seg(d, d.entry_target_R >= 6)}
        out[side] = f
        d.to_csv(T.RES / f"_v60_forensic_{side}.csv", index=False)
    (T.RES / "_v60_forensic.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:4000], flush=True)
    return out


# -------------------------------------------------------------------- merges
def _load_raw(mode, win):
    p = RAW / f"{mode}__{win}__0.csv"
    if not p.exists():
        return None
    d = pd.read_csv(p)
    d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
    d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
    return d


def smart_short_ok(tr):
    """Forensic filter (v60 phase 1): a SHORT (inverted-tape long) is only
    taken when the inverted 4H narrative is BULL (= real 4H BEAR) or the
    inverted 1H is BULL with a mid/deep box; counter-4H shorts in bull
    waves are vetoed. Decided from _v60_forensic.json, see report."""
    if tr.nar_flow_4h == "BULL":
        return True
    if tr.nar_flow_1h == "BULL" and tr.risk_pct >= 0.35:
        return True
    return False


def build_arm(arm, win):
    p = ENG / f"{arm}__{win}__0.csv"
    if p.exists():
        return
    L = _load_raw("gL", win)
    if L is None:
        print(f"[wait] {arm} {win}: gL missing", flush=True); return
    L = L.copy(); L["side"] = "LONG"
    if arm == "g1_long_unchoked_1x":
        merged = L.sort_values("entry_time").reset_index(drop=True)
    else:
        Sd = _load_raw("gS", win)
        if Sd is None:
            print(f"[wait] {arm} {win}: gS missing", flush=True); return
        Sd = Sd.copy(); Sd["side"] = "SHORT"
        if arm == "g3_bi_smart_short_1x":
            Sd = Sd[[smart_short_ok(t) for t in Sd.itertuples()]]
        all_ = pd.concat([L, Sd], ignore_index=True).sort_values("entry_time")
        accepted, last_exit = [], None
        for _, tr in all_.iterrows():
            if last_exit is None or tr.entry_time >= last_exit:
                accepted.append(tr); last_exit = tr.exit_time
        merged = pd.DataFrame(accepted).reset_index(drop=True)
    # shared-cash sequential resim at 1x unchoked: notional = cash/(1+cost)
    cash = 100.0; pnls = []; notionals = []
    for tr in merged.itertuples():
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash / (1.0 + FCOST)
        pnl = notional * unit
        pnls.append(round(pnl, 6)); notionals.append(round(notional, 4)); cash += pnl
    merged["net_pnl_book"] = merged["net_pnl"]
    merged["net_pnl"] = pnls
    merged["notional_book"] = merged["notional"]
    merged["notional"] = notionals
    merged.to_csv(p, index=False)
    s = T.summarise(merged.copy(), arm, win, 0)
    (ENG / f"{arm}__{win}__0.json").write_text(json.dumps(s, indent=1, default=str))
    cell = CELLS / f"{arm}__{win}__0.json"
    cell.write_text(json.dumps(s, indent=1, default=str))
    print(f"[{arm}] {win} n={s['n']} net={s['net']:+.2f} "
          f"(L={int((merged.side=='LONG').sum())} S={int((merged.side=='SHORT').sum())})", flush=True)


ARMS = ["g1_long_unchoked_1x", "g2_bi_unchoked_1x", "g3_bi_smart_short_1x"]


def gate1():
    forensic()
    run_pass("gL", ["NOV26"] + list(GATE1_WINS), T.DEFAULT_DATA)
    ensure_inv()
    run_pass("gS", ["NOV26"] + list(GATE1_WINS), str(INV))
    for win in ["NOV26"] + list(GATE1_WINS):
        for arm in ARMS:
            build_arm(arm, win)
    scores = {}
    for arm in ARMS:
        tot = 0.0; ok = True
        for w in GATE1_WINS:
            p = ENG / f"{arm}__{w}__0.json"
            if not p.exists():
                ok = False; break
            tot += json.loads(p.read_text())["net"]
        if ok:
            scores[arm] = round(tot, 2)
    surv = [a for a, _ in sorted(scores.items(), key=lambda x: -x[1])[:2]]
    print("GATE1:", scores, "-> survivors:", surv, flush=True)
    return surv


def gate2(arms):
    run_pass("gL", list(GATE2_WINS), T.DEFAULT_DATA)
    run_pass("gS", list(GATE2_WINS), str(INV))
    for win in GATE2_WINS:
        for arm in arms:
            build_arm(arm, win)
    print("GATE2 done for", arms, flush=True)


def main():
    t0 = time.time()
    what = sys.argv[1] if len(sys.argv) > 1 else "forensic"
    if what == "forensic":
        forensic()
    elif what == "gate1":
        gate1()
    elif what == "gate2":
        gate2(sys.argv[2].split(","))
    print(f"\nv60 {what} total {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
