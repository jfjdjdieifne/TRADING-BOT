from datetime import datetime, timedelta, timezone

import pytest

from market_perception.causality import CausalityError, validate_bar_sequence, visible_bars_as_of
from market_perception.contracts import OHLCVBar

UTC = timezone.utc
T0 = datetime(2026, 1, 1, tzinfo=UTC)


def bar(i, instrument="BTCUSDT"):
    start = T0 + timedelta(minutes=5 * i)
    end = start + timedelta(minutes=5)
    return OHLCVBar(instrument, "5m", "test", start, end, end,
                    100, 105, 95, 102, 10)


def test_as_of_projection_excludes_not_yet_available_bars():
    bars = [bar(0), bar(1), bar(2)]
    result = visible_bars_as_of(bars, T0 + timedelta(minutes=10))
    assert [x.end_at for x in result] == [T0 + timedelta(minutes=5), T0 + timedelta(minutes=10)]


def test_rejects_duplicate_or_out_of_order_bars_instead_of_sorting():
    with pytest.raises(CausalityError):
        validate_bar_sequence([bar(1), bar(0)])
    with pytest.raises(CausalityError):
        validate_bar_sequence([bar(0), bar(0)])


def test_rejects_mixed_instrument_sequence():
    with pytest.raises(CausalityError):
        validate_bar_sequence([bar(0), bar(1, "ETHUSDT")])


def test_rejects_naive_as_of_timestamp():
    with pytest.raises(CausalityError):
        visible_bars_as_of([bar(0)], datetime(2026, 1, 1, 0, 5))
