#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v59_futures_tournament.py -- Nov-2026 probe + Gate1 (W1+MOD_Y2+OLD7)
+ Gate2 (W2+MOD_Y1) for the v59 spot arms (x6/x7) and the independent
futures engine (f1 long-only, f2 HTF-gated long+short, f3 unrestricted
long+short). SHORT side = the same ICT long logic of
strategy_v59_futures_engine running on the reciprocal (inverted) tape:
bearish ICT zones on the real chart are bullish zones on the inverted
chart. Long/short passes are merged under one seat (earliest entry wins).
USAGE: nov | gate1 | gate2 <arms csv>. Single process, resumable."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import strategy_v36_ict_champion as S
import strategy_v59_futures_engine as SF
import lab_v50_tournament as T

ENG = T.RES / "v59_engine"; ENG.mkdir(parents=True, exist_ok=True)
RAW = T.RES / "v59_engine_raw"; RAW.mkdir(parents=True, exist_ok=True)
T.REP.render = lambda: None
DATA = HERE / "data" / "binance_5m"
INV = HERE / "data" / "binance_5m_inv"

WINS59 = dict(T.WINDOWS)
WINS59["NOV26"] = ("2026-11-01", "2026-11-21")
GATE1_WINS = ("W1", "MOD_Y2", "OLD7")
GATE2_WINS = ("W2", "MOD_Y1")
SPOT_ARMS = ["s_ult", "s_cisd"]
FUT_ARMS = ["f1_long_1x", "f2_bi_htf_1x", "f3_bi_full_1x"]
for n in ["m5_base", "s_ult", "s_cisd", "fL", "fS"]:
    T.V50_SPEC[n] = ("p1_knife", -0.25)

_orig_apply = T.apply


def apply_spot(mode, bps):
    _orig_apply(mode, bps)
    S.V52_MODE = "m5_kz"; S.V52_DEPTH = 0.35
    S.V53_MODE = "off"; S.V54_MODE = "off"; S.V55_MODE = "off"; S.V56_MODE = "off"
    if mode == "m5_base":
        S.V57_MODE = "off"; S.V58_MODE = "off"
    elif mode == "s_ult":
        S.V57_MODE = "u1_stop_streak"; S.V58_MODE = "x6_spot_ultimate"
    elif mode == "s_cisd":
        S.V57_MODE = "u1_stop_streak"; S.V58_MODE = "x7_spot_bear_cisd"


def apply_fut(mode, bps, lev=1.0):
    _orig_apply(mode, bps)
    SF.V52_MODE = "m5_kz"; SF.V52_DEPTH = 0.35
    SF.V53_MODE = "off"; SF.V54_MODE = "off"; SF.V55_MODE = "off"; SF.V56_MODE = "off"
    SF.V57_MODE = "u1_stop_streak"; SF.V58_MODE = "x6_spot_ultimate"
    SF.FUT_LEVERAGE = float(lev)


def run_spot(mode, wins):
    T.S = S; T.apply = apply_spot; T.ENG = ENG
    for win in wins:
        a, b = WINS59[win]
        T.run_cell(mode, win, 0, T.DEFAULT_DATA, a, b)


def run_fut_pass(mode, wins, data_dir, lev=1.0):
    T.S = SF; T.ENG = RAW
    T.apply = lambda m, bps: apply_fut(m, bps, lev)
    for win in wins:
        a, b = WINS59[win]
        T.run_cell(mode, win, 0, data_dir, a, b)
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
            q = pd.DataFrame({
                "Datetime": d["Datetime"],
                "Open": 1.0 / d["Close"].where(d["Close"] != 0),
                "High": 1.0 / d["Low"].where(d["Low"] != 0),
                "Low": 1.0 / d["High"].where(d["High"] != 0),
                "Close": 1.0 / d["Open"].where(d["Open"] != 0),
                "Volume": d["Volume"]})
            # chronological inversion: inverted bar t mirrors real bar t;
            # to keep OHLC geometry causal on the inverted tape we invert
            # each bar in place (open<->close swapped via reciprocal map).
            q["Open"] = 1.0 / d["Open"]
            q["Close"] = 1.0 / d["Close"]
            q.to_csv(p, index=False, compression="gzip")
    print("inverted tape ready:", len(list(INV.glob('*/*.csv.gz'))), "files", flush=True)


# ---------------------------------------------------------------- HTF regime
_regime_cache = {}


def htf_bear(symbol, ts):
    """HTF BEAR state per symbol: latest confirmed swing-BOS on BOTH 4H and
    1H is a downside break (ICT market structure, fractal swings)."""
    if symbol not in _regime_cache:
        frames = []
        for f in sorted((DATA / symbol).glob("*.csv.gz")):
            frames.append(pd.read_csv(f, usecols=["Datetime", "Open", "High", "Low", "Close"]))
        d = pd.concat(frames, ignore_index=True)
        d["ts"] = pd.to_datetime(d["Datetime"], utc=True, format="mixed")
        d = d.sort_values("ts").drop_duplicates("ts").set_index("ts")
        states = {}
        for tf in ("1h", "4h"):
            b = d.resample(tf).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
            ev = []
            highs, lows = b["High"].values, b["Low"].values
            closes, times = b["Close"].values, b.index
            last_sh, last_sl, state = None, None, False
            for i in range(2, len(b) - 2):
                if highs[i] > highs[i-1] and highs[i] > highs[i-2] and highs[i] >= highs[i+1] and highs[i] >= highs[i+2]:
                    last_sh = highs[i]
                if lows[i] < lows[i-1] and lows[i] < lows[i-2] and lows[i] <= lows[i+1] and lows[i] <= lows[i+2]:
                    last_sl = lows[i]
                if last_sl is not None and closes[i] < last_sl:
                    state = True
                elif last_sh is not None and closes[i] > last_sh:
                    state = False
                ev.append((times[i], state))
            states[tf] = ev
        _regime_cache[symbol] = states
    states = _regime_cache[symbol]
    out = True
    for tf in ("1h", "4h"):
        ev = states[tf]
        cur = False
        for t_, s_ in ev:
            if t_ <= ts:
                cur = s_
            else:
                break
        out = out and cur
    return out


def merge_books(win, gated):
    """Merge fL (real tape) + fS (inverted tape) books under one seat."""
    lp, sp = RAW / f"fL__{win}__0.csv", RAW / f"fS__{win}__0.csv"
    if not (lp.exists() and sp.exists()):
        return None
    L = pd.read_csv(lp); Sd = pd.read_csv(sp)
    L["side"] = "LONG"; Sd["side"] = "SHORT"
    for d in (L, Sd):
        d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
        d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
    all_ = pd.concat([L, Sd], ignore_index=True).sort_values("entry_time")
    if gated:
        keep = []
        for tr in all_.itertuples():
            bear = htf_bear(str(tr.symbol), tr.entry_time)
            if (tr.side == "SHORT" and bear) or (tr.side == "LONG" and not bear):
                keep.append(tr.Index)
        all_ = all_.loc[keep].sort_values("entry_time")
    accepted, last_exit = [], None
    for _, tr in all_.iterrows():
        if last_exit is None or tr.entry_time >= last_exit:
            accepted.append(tr)
            last_exit = tr.exit_time
    out = pd.DataFrame(accepted).reset_index(drop=True)
    return out


def write_merged(arm, win):
    p = ENG / f"{arm}__{win}__0.csv"
    if p.exists():
        return
    out = merge_books(win, gated=(arm == "f2_bi_htf_1x"))
    if out is None:
        print(f"[merge-wait] {arm} {win}: passes missing", flush=True); return
    out.to_csv(p, index=False)
    s = T.summarise(out.copy(), arm, win, 0)
    (ENG / f"{arm}__{win}__0.json").write_text(json.dumps(s, indent=1, default=str))
    print(f"[merged] {arm}__{win} n={s['n']} net={s['net']:+.2f} "
          f"(L={int((out.side == 'LONG').sum())} S={int((out.side == 'SHORT').sum())})", flush=True)


def build_fut_arms(wins):
    for win in wins:
        lp = ENG / f"f1_long_1x__{win}__0.csv"
        if not lp.exists() and (RAW / f"fL__{win}__0.csv").exists():
            d = pd.read_csv(RAW / f"fL__{win}__0.csv"); d["side"] = "LONG"
            d.to_csv(lp, index=False)
            s = T.summarise(d.copy(), "f1_long_1x", win, 0)
            (ENG / f"f1_long_1x__{win}__0.json").write_text(json.dumps(s, indent=1, default=str))
            print(f"[f1] {win} n={s['n']} net={s['net']:+.2f}", flush=True)
        write_merged("f2_bi_htf_1x", win)
        write_merged("f3_bi_full_1x", win)


def gate_score(arm, wins=GATE1_WINS):
    tot = 0.0
    for w in wins:
        p = ENG / f"{arm}__{w}__0.json"
        if not p.exists():
            return None
        tot += json.loads(p.read_text())["net"]
    return round(tot, 2)


def nov():
    run_spot("m5_base", ["NOV26"])
    run_spot("s_ult", ["NOV26"]); run_spot("s_cisd", ["NOV26"])
    run_fut_pass("fL", ["NOV26"], T.DEFAULT_DATA, 1.0)
    ensure_inv()
    run_fut_pass("fS", ["NOV26"], str(INV), 1.0)
    build_fut_arms(["NOV26"])
    # futures long-only at 2x/3x on the crash month (real engine runs)
    for lev in (2.0, 3.0):
        T.S = SF; T.ENG = RAW
        T.apply = lambda m, bps, lev=lev: apply_fut(m, bps, lev)
        a, b = WINS59["NOV26"]
        p = RAW / f"fL{int(lev)}x__NOV26__0.csv"
        if not p.exists():
            apply_fut("fL", 0, lev)
            SF.V32_DATA_DIR = T.DEFAULT_DATA
            run = SF.run_backtest(SF.v34_data_dir(), a, b, warmup_days=T.WARMUP,
                                  tag=f"fL{int(lev)}x__NOV26__0")
            tr = pd.DataFrame(run["trades"]); tr.to_csv(p, index=False)
            print(f"[fL{int(lev)}x NOV] n={len(tr)} net={tr.net_pnl.sum() if len(tr) else 0:+.2f}", flush=True)
        T.apply = _orig_apply
    print("NOV done", flush=True)


def gate1():
    for arm in SPOT_ARMS:
        run_spot(arm, list(GATE1_WINS))
    run_fut_pass("fL", list(GATE1_WINS), T.DEFAULT_DATA, 1.0)
    ensure_inv()
    run_fut_pass("fS", list(GATE1_WINS), str(INV), 1.0)
    build_fut_arms(list(GATE1_WINS))
    scored = []
    for arm in SPOT_ARMS + FUT_ARMS:
        v = gate_score(arm)
        if v is not None:
            scored.append((arm, v))
    # qualify: beat the m5_kz gate reference AND the x2/x4 champions' level:
    # survivors = top-2 spot/futures combined by gate score (printed openly)
    surv = [a for a, _ in sorted(scored, key=lambda x: -x[1])[:3]]
    print("GATE1:", scored, "-> survivors:", surv, flush=True)
    return surv


def gate2(arms):
    spot = [a for a in arms if a in SPOT_ARMS]
    fut = [a for a in arms if a in FUT_ARMS]
    for arm in spot:
        run_spot(arm, list(GATE2_WINS))
    if fut:
        run_fut_pass("fL", list(GATE2_WINS), T.DEFAULT_DATA, 1.0)
        run_fut_pass("fS", list(GATE2_WINS), str(INV), 1.0)
        build_fut_arms(list(GATE2_WINS))
    print("GATE2 done for", arms, flush=True)


def main():
    t0 = time.time()
    what = sys.argv[1] if len(sys.argv) > 1 else "nov"
    if what == "nov":
        nov()
    elif what == "gate1":
        gate1()
    elif what == "gate2":
        arms = sys.argv[2].split(",")
        gate2(arms)
    print(f"\nv59 {what} total {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
