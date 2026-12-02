#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard.py -- phase 2.0 sealed-window guard. Any run whose [t0, t1]
intersects B_sealed (2022-01-01..2022-12-31) raises SealedWindowError
unless config['unseal_B'] is exactly True (owner phase-5 order only)."""
from __future__ import annotations
import pandas as pd

B_SEALED = (pd.Timestamp("2022-01-01", tz="UTC"), pd.Timestamp("2022-12-31 23:59:59", tz="UTC"))


class SealedWindowError(RuntimeError):
    pass


def check_window(config: dict, t0, t1):
    a = pd.Timestamp(t0)
    b = pd.Timestamp(t1)
    a = a.tz_localize("UTC") if a.tzinfo is None else a
    b = b.tz_localize("UTC") if b.tzinfo is None else b
    if a <= B_SEALED[1] and b >= B_SEALED[0] and (config or {}).get("unseal_B") is not True:
        raise SealedWindowError(f"run [{t0} .. {t1}] touches B_sealed 2022; forbidden until owner phase-5 unseal order")
