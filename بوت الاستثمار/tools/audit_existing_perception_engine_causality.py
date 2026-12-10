"""Adversarial future-mutation audit of the legacy SMC V5 perception module.

This is read-only. It compares every field of swings already confirmed by a
cutoff against a run in which only bars strictly after that cutoff are changed.
The audit does not assume the legacy module is safe because its method names
contain the word 'causal'.
"""
from __future__ import annotations
import importlib.util
import json
import sys
from pathlib import Path
import numpy as np

PKG = Path(__file__).resolve().parents[2] / "smc_v4_multisleeve_package"
SOURCE = PKG / "engine" / "perception_engine.py"
SPEC = importlib.util.spec_from_file_location("legacy_perception_engine_audit", SOURCE)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load legacy perception source: {SOURCE}")
LEGACY = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = LEGACY
SPEC.loader.exec_module(LEGACY)
VisualPerceptionEngine = LEGACY.VisualPerceptionEngine
compute_atr_series = LEGACY.compute_atr_series

def snapshot(swings):
    return {(s.idx,s.side):{
        "confirm_idx":int(s.confirm_idx),
        "price":float(s.price),
        "prominence_atr":float(s.prominence_atr),
        "clean_air_bars":int(s.clean_air_bars),
        "structural_weight":float(s.structural_weight),
        "mitigated":bool(s.mitigated),
    } for s in swings}

def main():
    rng=np.random.default_rng(20261210)
    n=600;cutoff=360
    close=100+np.cumsum(rng.normal(0,1.4,n))
    high=close+np.abs(rng.normal(0.9,0.55,n))
    low=close-np.abs(rng.normal(0.9,0.55,n))
    open_=close+rng.normal(0,0.45,n)
    ts=np.arange(n,dtype=np.int64)*14_400_000_000_000
    atr=compute_atr_series(high,low,close,14)
    future_high=high.copy();future_low=low.copy();future_close=close.copy()
    # Adversarially change only future bars. Prefix OHLCV remains byte-identical.
    future_high[cutoff+1:]+=45.0
    future_low[cutoff+1:]-=45.0
    future_close[cutoff+1:]+=20.0
    atr_future=compute_atr_series(future_high,future_low,future_close,14)
    engine=VisualPerceptionEngine()
    prefix=engine.detect_causal_swings(
        ts[:cutoff+1],high[:cutoff+1],low[:cutoff+1],close[:cutoff+1],
        atr[:cutoff+1],max_swings=1000)
    full=engine.detect_causal_swings(
        ts,future_high,future_low,future_close,atr_future,max_swings=1000)
    prefix_map=snapshot(prefix)
    full_map=snapshot([s for s in full if s.confirm_idx<=cutoff])
    keys=set(prefix_map)|set(full_map)
    changed_fields={}
    changed_keys=[]
    for key in sorted(keys):
        a,b=prefix_map.get(key),full_map.get(key)
        if a is None or b is None:
            changed_keys.append({"idx":key[0],"side":key[1],
                                 "prefix_present":a is not None,
                                 "future_mutated_present":b is not None})
            continue
        fields=[]
        for field in a:
            av,bv=a[field],b[field]
            same=(av==bv) if isinstance(av,bool) or isinstance(bv,bool) else bool(np.isclose(av,bv,rtol=1e-10,atol=1e-10))
            if not same:
                fields.append(field)
                changed_fields[field]=changed_fields.get(field,0)+1
        if fields:
            changed_keys.append({"idx":key[0],"side":key[1],"changed_fields":fields,
                                 "prefix":a,"future_mutated":b})
    # Demonstrate the max_swings tail cap as a separate truncation sensitivity.
    prefix_default=engine.detect_causal_swings(
        ts[:cutoff+1],high[:cutoff+1],low[:cutoff+1],close[:cutoff+1],
        atr[:cutoff+1],max_swings=60)
    full_default=engine.detect_causal_swings(
        ts,future_high,future_low,future_close,atr_future,max_swings=60)
    default_prefix_keys={(s.idx,s.side) for s in prefix_default}
    default_full_confirmed={(s.idx,s.side) for s in full_default if s.confirm_idx<=cutoff}
    summary={
        "study":"LEGACY_SMC_V5_PERCEPTION_FUTURE_MUTATION_AUDIT",
        "cutoff_index":cutoff,
        "future_bars_mutated":n-cutoff-1,
        "prefix_confirmed_swings":len(prefix_map),
        "future_run_confirmed_swings":len(full_map),
        "changed_or_missing_swings":len(changed_keys),
        "changed_field_counts":changed_fields,
        "examples":changed_keys[:20],
        "default_max_swings_prefix_count":len(default_prefix_keys),
        "default_max_swings_full_confirmed_count":len(default_full_confirmed),
        "default_max_swings_prefix_only":len(default_prefix_keys-default_full_confirmed),
        "default_max_swings_future_only":len(default_full_confirmed-default_prefix_keys),
        "prefix_ohlc_unchanged":bool(
            np.array_equal(high[:cutoff+1],future_high[:cutoff+1]) and
            np.array_equal(low[:cutoff+1],future_low[:cutoff+1]) and
            np.array_equal(close[:cutoff+1],future_close[:cutoff+1])),
        "future_invariance_pass":len(changed_keys)==0,
        "interpretation":[
            "A causal perception function must preserve every output field for events confirmed by the cutoff when only later bars change.",
            "The legacy implementation computes peak prominence from the full input series and computes mitigation/clean-air against all future bars.",
            "The test is adversarial and synthetic; it diagnoses algorithmic lookahead, not trading performance.",
        ],
    }
    out=Path("spot-forensic-reconciliation")
    out.mkdir(parents=True,exist_ok=True)
    (out/"legacy_perception_causality_audit.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,indent=2),flush=True)

if __name__=="__main__":
    main()
