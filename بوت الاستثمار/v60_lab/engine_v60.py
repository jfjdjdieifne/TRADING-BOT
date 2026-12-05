#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine_v60.py -- phase 1: a PURE run() around the frozen reference
engine (strategy_v36_ict_champion.py, NOT modified, spec 1.0).

Purity contract:
  * every call loads a FRESH module instance of the reference engine
    (unique module name, its own globals dict) -- no state can leak
    between runs, and the caller's process globals are never touched;
  * config carries every knob; the same (config, data, t0, t1) always
    returns the same trades DataFrame (deterministic);
  * data: dict[str, DataFrame] of 5m OHLCV per symbol (Datetime UTC),
    materialised to the engine's monthly-gz layout in a temp dir, or a
    path to an existing engine data dir.

config keys:
  capital (100.0), warmup_days (60, frozen by spec 0.7),
  fee_bps (10 -> engine FEE), slippage_bps (entry+exit stop slip),
  fill_model: "touch" (reference behaviour). "through_1bp" /
  "through_tick" / "next_bar" are DECLARED in the schema but NOT yet
  implemented -- the reference engine fills on touch and may not be
  modified (spec 1.0); passing them raises ValueError. This gap is
  recorded in PHASE_1.md, not hidden.
  engine_globals: dict of reference-engine module globals to override.
"""
from __future__ import annotations
import importlib.util
import sys
import tempfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REF = ROOT / "strategy_v36_ict_champion.py"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_counter = [0]


FILL_MODELS = ("touch", "through_1bp", "through_tick", "next_bar")
_TOUCH_SRC = "        if l <= _v52_lvl:\n            s.touched = True"
_FILL_SRC = {
    "through_1bp": "        if l <= _v52_lvl * (1 - 0.0001):\n            s.touched = True",
    "through_tick": "        if l <= _v52_lvl - FILL_TICK.get(str(self.symbol), 0.0):\n            s.touched = True",
    "next_bar": ("        if l <= _v52_lvl:\n"
                 "            if getattr(s, \"_nb_touch_idx\", None) == idx - 1:\n"
                 "                s.touched = True\n"
                 "            s._nb_touch_idx = idx"),
}


_ARM_TRUESWEEP_OLD = "        return low < self.y_top and close > self.y_bottom"
_ARM_TRUESWEEP_NEW = "        return low < self.y_bottom and close > self.y_bottom"


def _apply_arm(src: str, arm: str) -> str:
    """v61 arms as in-memory source transforms of the loaded instance
    (reference file never touched). fidelity_true = every fidelity-audit
    correction together; truesweep = only the actual-break sweep."""
    if arm in ("truesweep", "fidelity_true"):
        assert src.count(_ARM_TRUESWEEP_OLD) == 1
        src = src.replace(_ARM_TRUESWEEP_OLD, _ARM_TRUESWEEP_NEW)
    if arm == "fidelity_true":
        pairs = [
            ("        if mh > ho and mh > hc and mh > nh and mh > nc:",
             "        if mh > hh and mh > nh:"),
            ("        if ml < min(ho, hc) and ml < min(nh, nc):",
             "        if ml < hl and ml < nl:"),
            ("        base_blue.structural = True   # L4/True-Structural: wave left a gap",
             "        pass  # v61: structural is earned at BOS, not at FVG birth"),
            ('                    self.bos_events.append({"idx": i, "box": r})',
             '                    for _bl in reversed(self.blues):\n'
             '                        if _bl.state == "ACTIVE":\n'
             '                            _bl.structural = True\n'
             '                            break\n'
             '                    self.bos_events.append({"idx": i, "box": r})'),
            ('            if launch.start_idx <= y.start_idx <= e["idx"] + 2:',
             '            if e["idx"] <= y.start_idx <= e["idx"] + 2:'),
        ]
        for old, new in pairs:
            assert src.count(old) == 1, old
            src = src.replace(old, new)
    return src


_USD1_OLD = "                want = (DOLLAR_R_PCT / 100.0) * eq / risk_frac"
_USD1_NEW = "                want = 1.0 / risk_frac  # v63: flat $1 risk"


def _fresh_engine(fill_model="touch", e1_k=0.0, arm="control"):
    """Load a FRESH instance of the reference engine. The reference FILE
    is never modified: for non-touch fill models the single limit-touch
    line of the loaded instance is source-transformed in memory/temp
    (the fill layer, spec 2.2); 'touch' loads the file verbatim. e1_k>0
    additionally moves the resting limit UP by k x stop_dist (E1, phase
    2.4e/section 6): touch and fill price both use the shifted limit,
    the absolute stop never moves."""
    _counter[0] += 1
    name = f"_ref_engine_v60_{_counter[0]}"
    src_path = REF
    if fill_model != "touch" or e1_k or arm != "control":
        if e1_k and fill_model not in ("touch", "through_1bp"):
            raise ValueError("E1 is only defined under touch/through_1bp")
        src = REF.read_text(encoding="utf-8")
        if arm == "usd1":
            # v63: flat $1 risk. SIZING=dollarR + FULL_100_DEPLOY=False are
            # set via engine_globals by the caller; here the dollarR want
            # line is pinned to exactly $1 of risk (capped at cash inside
            # the engine). Reference file never touched.
            assert src.count(_USD1_OLD) == 1
            src = src.replace(_USD1_OLD, _USD1_NEW)
        elif arm != "control":
            src = _apply_arm(src, arm)
        assert src.count(_TOUCH_SRC) == 1, "limit-touch line not unique in reference"
        if e1_k:
            thr = " * (1 - 0.0001)" if fill_model == "through_1bp" else ""
            new_touch = (f"        _e1_limit = s.entry + {e1_k} * (s.entry - s.stop)\n"
                         f"        if l <= _e1_limit{thr}:\n"
                         f"            s.touched = True")
            head, tail = src.split(_TOUCH_SRC)
            # only the fill lines AFTER the touch line belong to this path
            assert tail.count("fill_px = s.entry if o >= s.entry else o") == 2
            tail = tail.replace("fill_px = s.entry if o >= s.entry else o",
                                "fill_px = _e1_limit if o >= _e1_limit else o")
            src = head + new_touch + tail
        elif fill_model != "touch":
            src = src.replace(_TOUCH_SRC, _FILL_SRC[fill_model])
        tmp = Path(tempfile.mkdtemp()) / f"ref_engine_{fill_model}_e1{e1_k}.py"
        tmp.write_text(src, encoding="utf-8")
        src_path = tmp
    spec = importlib.util.spec_from_file_location(name, src_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    sys.path.insert(0, str(ROOT))          # for `engine.causal_primitives`
    spec.loader.exec_module(mod)
    return mod


def _install_c1a(eng, trigger_R: float, floor_R: float):
    """C1a as an ENGINE rule on this fresh instance only (phase 2.4b):
    a 5m CLOSE >= +trigger_R arms a +floor_R floor (live from the next
    bar); a later 5m CLOSE <= floor exits at that close. Implemented by
    wrapping ICTBoxEngine._manage on the loaded instance; the reference
    file and every other rule stay untouched. 5m bars are the ones fed
    with tf5=True, plus exec bars of the 5min engine itself."""
    cls = eng.ICTBoxEngine
    orig = cls._manage
    fee = eng.FEE

    def patched(self, o, h, l, c, idx, time, tf5=False):
        is5m = tf5 or getattr(self, "exec_tf", "") == "5min"
        if is5m and getattr(self, "_c1a_floor", None) is not None \
                and getattr(self, "qty", 0) > 0 and c <= self._c1a_floor:
            self._exit(c, "C1A_FLOOR", idx, time)
            self._c1a_floor = None
            return
        orig(self, o, h, l, c, idx, time, tf5=tf5)
        if is5m and getattr(self, "qty", 0) > 0 \
                and getattr(self, "_c1a_floor", None) is None \
                and getattr(self, "risk", 0) > 0 \
                and (c - self.entry_px) / self.risk >= trigger_R:
            self._c1a_floor = ((self.entry_px * (1 + fee) + floor_R * self.risk)
                               / (1 - fee))

    cls._manage = patched

    # HTF engines only see 5m bars through manage_5m, which the champion
    # keeps OFF (MANAGE_5M=False). For C1a we feed those bars to a
    # C1a-ONLY wrapper (the original manage_5m management is NOT run, so
    # no other exit can change) and open the feed gate on this instance.
    def patched_manage_5m(self, o, h, l, c, time):
        if getattr(self, "qty", 0) <= 0:
            return
        if getattr(self, "_c1a_floor", None) is not None and c <= self._c1a_floor:
            self._exit(c, "C1A_FLOOR",
                       max(0, len(self.exec_canvas.bars) - 1), time)
            self._c1a_floor = None
            return
        if getattr(self, "_c1a_floor", None) is None \
                and getattr(self, "risk", 0) > 0 \
                and (c - self.entry_px) / self.risk >= trigger_R:
            self._c1a_floor = ((self.entry_px * (1 + fee) + floor_R * self.risk)
                               / (1 - fee))

    cls.manage_5m = patched_manage_5m
    eng.MANAGE_5M = True
    # a fresh position must not inherit a previous trade's floor
    orig_enter = cls._enter

    def patched_enter(self, s, fill_px, idx, time, cisd=False):
        self._c1a_floor = None
        return orig_enter(self, s, fill_px, idx, time, cisd=cisd)

    cls._enter = patched_enter


def _materialise(data: dict, tmp: Path) -> Path:
    for sym, df in data.items():
        d = tmp / f"{sym}_5m"
        d.mkdir(parents=True, exist_ok=True)
        df = df.sort_values("Datetime")
        for mon, g in df.groupby(df.Datetime.dt.strftime("%Y-%m")):
            g.to_csv(d / f"{mon}.csv.gz", index=False, compression="gzip")
    return tmp


def run(config: dict, data, t0: str, t1: str) -> pd.DataFrame:
    from guard import check_window
    check_window(config, t0, t1)          # phase 2.0: B_sealed guard
    fill = config.get("fill_model", "touch")
    if fill not in FILL_MODELS:
        raise ValueError(f"unknown fill_model {fill!r}")
    eng = _fresh_engine(fill, float(config.get("e1_k", 0) or 0),
                        arm=str(config.get("arm", "control")))
    if fill == "through_tick":
        eng.FILL_TICK = dict(config.get("fill_tick") or {})
    skipped = []
    for k, v in (config.get("engine_globals") or {}).items():
        if not hasattr(eng, k):
            skipped.append(k)          # tournament apply() guards the same way
            continue
        setattr(eng, k, v)
    run.last_skipped_knobs = skipped
    # config-level execution costs WIN over preset globals (a preset may
    # carry SLIPPAGE_BPS=0.0; the caller's slippage must not be silenced)
    eng.CAPITAL = float(config.get("capital", 100.0))
    eng.FEE = float(config.get("fee_bps", 10)) / 10000.0
    slip = float(config.get("slippage_bps", 0))
    eng.SLIPPAGE_BPS = slip
    eng.EXIT_SLIPPAGE_BPS = slip
    if config.get("c1a"):
        _install_c1a(eng, float(config["c1a"].get("trigger", 3.0)),
                     float(config["c1a"].get("floor", 0.5)))
    if isinstance(data, (str, Path)):
        data_dir = Path(data)
        ctx = None
    else:
        ctx = tempfile.TemporaryDirectory()
        data_dir = _materialise(data, Path(ctx.name))
    try:
        out = eng.run_backtest(data_dir, str(t0), str(t1),
                               warmup_days=int(config.get("warmup_days", 60)),
                               tag="v60")
        trades = pd.DataFrame(out["trades"])
        if len(trades):
            # v61 Phase 3 (book-safety, recording ONLY -- no decision reads
            # these): the actual entry fill, and STOP_BLUE split into the
            # initial structural stop vs a stop trailed above it (exit
            # fill above the entry stop proves the stop had moved).
            trades["fill_px_actual"] = trades["entry_price"]
            def _ek(r):
                if r["exit_reason"] == "STOP_BLUE":
                    return ("TRAIL_STOP" if r["exit_price"] > r["stop_price"]
                            else "STOP_INITIAL")
                return r["exit_reason"]
            trades["exit_kind"] = trades.apply(_ek, axis=1)
    finally:
        if ctx:
            ctx.cleanup()
    return trades


# ---- frozen preset: x2_s3fast24 EXACTLY as the preserved v58 books
# were generated: lab_v50_tournament.apply (SHIPPED + arm knobs) with
# lab_v58_tournament.apply58 on top. Replicated knob for knob. --------
def _x2_globals():
    import lab_v37_anti_fragile as L37
    g = dict(L37.SHIPPED)
    g.update({
        "CAPITAL": 100.0, "FULL_100_DEPLOY": True, "MAX_OPEN_POSITIONS": 1,
        "V43_POST3R_MODE": "off", "V44_PARTIAL_3R_FRAC": 0.0,
        "V44_RUNNER_POST3R_MODE": "off", "V44_EXIT_BRAIN_MODE": "off",
        "V45_BRAIN_MODE": "off", "V46_BRAIN_MODE": "off",
        "V47_MODE": "off", "V48_MODE": "off", "V49_MODE": "off",
        "V50_MODE": "p1_knife", "V50_X": -0.25,
        "V50_SHIELD_X": -0.30, "V50_KNIFE_X": -0.65,
        "V49_CAP": 4.0, "V49_BOX_HOURS": 24.0, "V49_BOX_TOL": 0.0025,
        "V48_X": -0.20, "V47_X1": 1.0, "V47_X2": 1.5,
        "V47_RAISE_AT": 4.0, "V47_COOLDOWN_H": 8.0,
        "SLIPPAGE_BPS": 0.0, "EXIT_SLIPPAGE_BPS": 0.0,
        "V52_MODE": "m5_kz", "V52_DEPTH": 0.35,
        "V53_MODE": "off", "V54_MODE": "off", "V55_MODE": "off", "V56_MODE": "off",
        "V57_MODE": "u1_stop_streak", "V58_MODE": "x2_s3_fast24",
    })
    return g


CONFIG_X2_S3FAST24 = {
    "capital": 100.0, "warmup_days": 60, "fee_bps": 10,
    "slippage_bps": 0, "fill_model": "touch",
    "engine_globals": _x2_globals(),
}

WINDOWS_REF = {"W1": ("2023-10-01", "2024-03-31"), "W2": ("2024-05-01", "2024-10-31"),
               "OLD7": ("2023-01-01", "2023-07-31"), "MOD_Y1": ("2024-11-01", "2025-10-31"),
               "MOD_Y2": ("2025-11-01", "2026-10-31")}
