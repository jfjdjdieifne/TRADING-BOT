from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from market_perception.contracts import ClaimClass, EvidenceRecord, OHLCVBar, PerceptionError

UTC = timezone.utc
T0 = datetime(2026, 1, 1, tzinfo=UTC)


def bar(offset=0, **changes):
    values = dict(
        instrument="BTCUSDT", timeframe="5m", source="binance_spot_klines",
        start_at=T0 + timedelta(minutes=5 * offset),
        end_at=T0 + timedelta(minutes=5 * (offset + 1)),
        available_at=T0 + timedelta(minutes=5 * (offset + 1)),
        open=Decimal("100"), high=Decimal("105"), low=Decimal("95"),
        close=Decimal("102"), volume=Decimal("12"),
    )
    values.update(changes)
    return OHLCVBar(**values)


def test_valid_bar_normalizes_numeric_values_to_decimal():
    item = bar(open=100, high=105, low=95, close=102, volume=12)
    assert item.open == Decimal("100")
    assert item.volume == Decimal("12")


def test_rejects_incomplete_or_future_unavailable_bar():
    with pytest.raises(PerceptionError):
        bar(available_at=T0 + timedelta(minutes=4))


def test_rejects_impossible_ohlc_geometry():
    with pytest.raises(PerceptionError):
        bar(low=Decimal("101"))


def test_observed_fact_requires_source_provenance():
    with pytest.raises(PerceptionError):
        EvidenceRecord("e1", "BTCUSDT", "close", "102", ClaimClass.OBSERVED_FACT,
                       T0, T0, source_ids=())


def test_confidence_is_not_allowed_on_raw_facts():
    with pytest.raises(PerceptionError):
        EvidenceRecord("e1", "BTCUSDT", "close", "102", ClaimClass.OBSERVED_FACT,
                       T0, T0, source_ids=("src1",), confidence=Decimal("0.9"))


def test_confidence_is_allowed_on_interpretation_only():
    item = EvidenceRecord("e2", "BTCUSDT", "bias", "bullish", ClaimClass.INTERPRETATION,
                         T0, T0, confidence=Decimal("0.7"))
    assert item.confidence == Decimal("0.7")


def test_evidence_collections_are_frozen_as_tuples():
    item = EvidenceRecord("e3", "BTCUSDT", "bias", "bullish", ClaimClass.INTERPRETATION,
                         T0, T0, source_ids=["src1"], limitations=["OHLC-only"])
    assert item.source_ids == ("src1",)
    assert item.limitations == ("OHLC-only",)


def test_unavailable_evidence_requires_an_explicit_reason():
    with pytest.raises(PerceptionError):
        EvidenceRecord("e4", "BTCUSDT", "intrabar_order", "unknown",
                       ClaimClass.UNAVAILABLE, T0, T0)


def test_confidence_must_be_bounded():
    with pytest.raises(PerceptionError):
        EvidenceRecord("e5", "BTCUSDT", "bias", "bullish", ClaimClass.HYPOTHESIS,
                       T0, T0, confidence=Decimal("1.1"))
