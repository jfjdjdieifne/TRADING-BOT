"""Strictly Zero-Lookahead Causal Primitives for Multi-Timeframe XAUUSD SMC Research.

Every primitive enforces strict causal information-time availability:
1. Bar resampling uses left-closed/left-labeled bins indexed by `end_time = bin_start + period`.
   An incomplete bar is never merged into future bars before `end_time`.
2. Swing High/Low pivots with parameter `k` at bar index `c` become visible ONLY at
   bar `c + k` (after `k` subsequent bars have closed).
3. Wilder ATR(14) at bar `i` uses only True Range values from bars `<= i`.
4. Higher-timeframe (4H / 1H / 15m) BOS/CHoCH trend updates only when `htf_end_time <= ltf_end_time`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SwingPoint:
    candle_idx: int
    confirm_idx: int
    confirm_time: pd.Timestamp
    price: float
    kind: str  # "high" or "low"


def load_xauusd_1m(data_dir: Path, months: list[str] | None = None) -> pd.DataFrame:
    """Load sorted UTC 1m OHLC CSV.GZ archives with strict monotonicity & sanity checks."""
    return load_asset_ohlcv(data_dir, include_stems=months)


def load_asset_ohlcv(
    data_dir: Path,
    include_stems: list[str] | None = None,
    strict_integrity: bool = False,
) -> pd.DataFrame:
    """Load UTC OHLC CSV.GZ archives.

    The legacy default sorts and keeps the first duplicate timestamp for
    compatibility. With strict_integrity=True, original concatenated order is
    preserved and duplicate or out-of-order timestamps raise instead.
    """
    files = sorted(data_dir.glob("*.csv.gz"))
    if include_stems is not None:
        wanted = {f"{s}.csv.gz" for s in include_stems}
        files = [f for f in files if f.name in wanted]
    if not files:
        raise FileNotFoundError(f"No .csv.gz files found in {data_dir}")

    parts = []
    for f in files:
        df = pd.read_csv(f)
        df["Datetime"] = pd.to_datetime(df["Datetime"], utc=True)
        parts.append(df)

    out = pd.concat(parts, ignore_index=True)
    if strict_integrity:
        if not out["Datetime"].is_monotonic_increasing:
            raise ValueError(f"out-of-order source timestamps in {data_dir}")
        if out["Datetime"].duplicated().any():
            raise ValueError(f"duplicate source timestamps in {data_dir}")
    else:
        out = out.sort_values("Datetime").drop_duplicates(subset=["Datetime"], keep="first")
    out = out.set_index("Datetime")
    for col in ("Open", "High", "Low", "Close"):
        out[col] = out[col].astype(np.float64)
    if "Volume" in out.columns:
        out["Volume"] = out["Volume"].astype(np.float64)
    else:
        out["Volume"] = 0.0
    return out


def resample_causal_tf(df_1m: pd.DataFrame, freq: str) -> pd.DataFrame:
    """Resample source OHLC bars into `freq` bins indexed by exact bar `end_time`.

    Example: `freq='15min'`, source bars 08:00..08:10 at 5m -> `start_time=08:00`,
    `index=08:15`. The legacy output columns `first_1m_pos` and `last_1m_pos`
    are positional indexes into the supplied input, regardless of its interval.
    This function does not enforce complete source coverage; use
    `resample_causal_tf_complete` when every expected source bar is required.
    """
    norm_map = {"5m": "5min", "15m": "15min", "30m": "30min", "1h": "1h", "4h": "4h"}
    rule = norm_map.get(freq, freq)
    delta = pd.Timedelta(rule)

    tmp = df_1m[["Open", "High", "Low", "Close"]].copy()
    tmp["_pos"] = np.arange(len(tmp), dtype=np.int64)
    agg = (
        tmp.resample(rule, label="left", closed="left")
        .agg(
            Open=("Open", "first"),
            High=("High", "max"),
            Low=("Low", "min"),
            Close=("Close", "last"),
            first_1m_pos=("_pos", "min"),
            last_1m_pos=("_pos", "max"),
        )
        .dropna()
    )
    agg["start_time"] = agg.index
    agg.index = agg.index + delta
    agg.index.name = "end_time"
    agg["first_1m_pos"] = agg["first_1m_pos"].astype(np.int64)
    agg["last_1m_pos"] = agg["last_1m_pos"].astype(np.int64)
    return agg


def zero_volume_flat_bar_mask(df: pd.DataFrame) -> pd.Series:
    """Identify exact zero-volume flat OHLC observations without changing source rows."""
    required = {"Open", "High", "Low", "Close", "Volume"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"zero-volume flat classification requires columns: {sorted(missing)}")
    return (
        df["Volume"].eq(0)
        & df["Open"].eq(df["High"])
        & df["High"].eq(df["Low"])
        & df["Low"].eq(df["Close"])
    )


def resample_causal_tf_complete(
    df: pd.DataFrame,
    freq: str,
    source_interval: str,
    *,
    exclude_zero_volume_flat: bool = False,
) -> pd.DataFrame:
    """Return only HTF bars containing every expected source bar.

    This is an opt-in completeness guard; the legacy resampler remains unchanged.
    Input timestamps are source-bar OPEN times. A bin is retained only when its
    source timestamps form the full, unique, aligned source grid.
    """
    if not isinstance(df.index, pd.DatetimeIndex):
        raise TypeError("df must use a DatetimeIndex")
    if not df.index.is_monotonic_increasing:
        raise ValueError("source timestamps must be monotonic increasing")
    if df.index.has_duplicates:
        raise ValueError("source timestamps must be unique")

    norm_map = {"5m": "5min", "15m": "15min", "30m": "30min", "1h": "1h", "4h": "4h"}
    rule = norm_map.get(freq, freq)
    target_delta = pd.Timedelta(rule)
    source_delta = pd.Timedelta(source_interval)
    if source_delta <= pd.Timedelta(0) or target_delta <= pd.Timedelta(0):
        raise ValueError("time intervals must be positive")
    ratio = target_delta / source_delta
    if not float(ratio).is_integer():
        raise ValueError("target timeframe must be an integer multiple of source_interval")
    expected_constituents = int(ratio)
    if expected_constituents < 1:
        raise ValueError("source_interval cannot exceed target timeframe")
    if len(df.index):
        # Normalize aware timestamps to UTC before checking the epoch-anchored
        # source grid. Floor equality is resolution-independent across pandas
        # ns/us/ms datetime storage (unlike comparing asi8 with Timedelta.value).
        source_index = df.index.tz_convert("UTC") if df.index.tz is not None else df.index
        if not (source_index == source_index.floor(source_delta)).all():
            raise ValueError("source timestamps are not aligned to source_interval")
    else:
        source_index = df.index

    # Resample on UTC boundaries, not local wall-clock boundaries. This matters
    # for valid source offsets that are aligned to 5m but not to the target TF.
    source_frame = df.copy(deep=False)
    source_frame.index = source_index
    source_positions = np.arange(len(df), dtype=np.int64)
    excluded_zero_volume_flat_rows = 0
    if exclude_zero_volume_flat:
        zero_volume_flat = zero_volume_flat_bar_mask(df).to_numpy(dtype=bool)
        excluded_zero_volume_flat_rows = int(zero_volume_flat.sum())
        source_frame = source_frame.loc[~zero_volume_flat].copy(deep=False)
        source_positions = source_positions[~zero_volume_flat]

    eligible_index = source_frame.index
    complete = resample_causal_tf(source_frame, rule)
    counts = pd.Series(1, index=eligible_index).resample(
        rule, label="left", closed="left"
    ).sum()
    complete_starts = counts[counts == expected_constituents].index
    complete_ends = complete_starts + target_delta
    complete = complete.loc[complete.index.isin(complete_ends)].copy()

    if exclude_zero_volume_flat:
        # Keep execution-position provenance pointing into the original source
        # frame, even though the derived price-discovery stream omits flat rows.
        positions = pd.Series(source_positions, index=eligible_index)
        first_positions = positions.resample(rule, label="left", closed="left").first()
        last_positions = positions.resample(rule, label="left", closed="left").last()
        complete_starts = complete.index - target_delta
        complete["first_1m_pos"] = first_positions.reindex(complete_starts).to_numpy(dtype=np.int64)
        complete["last_1m_pos"] = last_positions.reindex(complete_starts).to_numpy(dtype=np.int64)

    complete.attrs["excluded_zero_volume_flat_rows"] = excluded_zero_volume_flat_rows
    return complete


def detect_swings_causal(
    highs: np.ndarray,
    lows: np.ndarray,
    end_times: pd.DatetimeIndex,
    k: int,
) -> dict[int, list[SwingPoint]]:
    """Map `confirm_idx -> list[SwingPoint]` where `confirm_idx = pivot_idx + k`.

    Zero-lookahead guarantee: a pivot at `c` is strictly confirmed only at `c + k`
    using bars `[c - k, c + k]`.
    """
    n = len(highs)
    out: dict[int, list[SwingPoint]] = {}
    if k < 1 or n < 2 * k + 1:
        return out

    for c in range(k, n - k):
        confirm_idx = c + k
        hi_c = float(highs[c])
        lo_c = float(lows[c])
        left_hi = highs[c - k : c]
        right_hi = highs[c + 1 : c + k + 1]
        left_lo = lows[c - k : c]
        right_lo = lows[c + 1 : c + k + 1]

        if hi_c > float(np.max(left_hi)) and hi_c >= float(np.max(right_hi)):
            out.setdefault(confirm_idx, []).append(
                SwingPoint(
                    candle_idx=c,
                    confirm_idx=confirm_idx,
                    confirm_time=end_times[confirm_idx],
                    price=hi_c,
                    kind="high",
                )
            )
        if lo_c < float(np.min(left_lo)) and lo_c <= float(np.min(right_lo)):
            out.setdefault(confirm_idx, []).append(
                SwingPoint(
                    candle_idx=c,
                    confirm_idx=confirm_idx,
                    confirm_time=end_times[confirm_idx],
                    price=lo_c,
                    kind="low",
                )
            )
    return out


def in_killzone_utc(ts: pd.Timestamp) -> bool:
    """London (07:00-11:00 UTC) and New York (12:00-17:00 UTC) killzones."""
    h = ts.hour
    return (7 <= h < 11) or (12 <= h < 17)


def causal_atr14(highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> np.ndarray:
    """Causal Wilder ATR(14) computed sequentially without any future dependence."""
    n = len(highs)
    atr = np.full(n, np.nan, dtype=np.float64)
    if n < period + 1:
        return atr
    tr = np.empty(n, dtype=np.float64)
    tr[0] = float(highs[0] - lows[0])
    for i in range(1, n):
        tr[i] = max(
            float(highs[i] - lows[i]),
            abs(float(highs[i] - closes[i - 1])),
            abs(float(lows[i] - closes[i - 1])),
        )
    atr[period - 1] = float(np.mean(tr[:period]))
    alpha = 1.0 / period
    for i in range(period, n):
        atr[i] = (1.0 - alpha) * atr[i - 1] + alpha * tr[i]
    return atr


def build_causal_htf_structure(
    df_1m: pd.DataFrame,
    freq: str,
    swing_k: int = 2,
) -> tuple[pd.DatetimeIndex, np.ndarray]:
    """Causal BOS/CHoCH market structure state (+1 bullish, -1 bearish, 0 neutral)
    computed on completed `freq` bars (`end_time = bin_start + freq`)."""
    tf = resample_causal_tf(df_1m, freq)
    h = tf["High"].to_numpy()
    l = tf["Low"].to_numpy()
    c = tf["Close"].to_numpy()
    sw = detect_swings_causal(h, l, tf.index, swing_k)

    trend = np.zeros(len(tf), dtype=np.int8)
    last_sh: float | None = None
    last_sl: float | None = None
    cur = 0
    for i in range(len(tf)):
        for sp in sw.get(i, []):
            if sp.kind == "high":
                last_sh = sp.price
            else:
                last_sl = sp.price
        if last_sh is not None and c[i] > last_sh:
            cur = 1
        elif last_sl is not None and c[i] < last_sl:
            cur = -1
        trend[i] = cur
    return tf.index, trend


def build_causal_swing_events(
    df_1m: pd.DataFrame,
    freq: str = "1h",
    k: int = 2,
) -> tuple[pd.DatetimeIndex, list[str], np.ndarray]:
    """Return chronologically ordered confirmed swing events `(confirm_times, kinds, prices)`.

    Every event at `confirm_times[idx]` is strictly confirmed after `k` completed `freq` bars
    following the pivot bar, guaranteeing zero future leakage for live trailing stops.
    """
    tf = resample_causal_tf(df_1m, freq)
    sw = detect_swings_causal(tf["High"].to_numpy(), tf["Low"].to_numpy(), tf.index, k)
    ev_t: list[pd.Timestamp] = []
    ev_k: list[str] = []
    ev_p: list[float] = []
    for i in range(len(tf)):
        for sp in sw.get(i, []):
            ev_t.append(tf.index[i])
            ev_k.append(sp.kind)
            ev_p.append(sp.price)
    return pd.DatetimeIndex(ev_t), ev_k, np.array(ev_p, dtype=np.float64)

