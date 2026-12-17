"""Tests for Scottish Water's JSON response parser."""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from custom_components.uk_storm_overflow.const import (
    STATUS_ACTIVE, STATUS_INACTIVE, STATUS_RECENT, STATUS_NO_DATA, STATUS_UNKNOWN,
)
from custom_components.uk_storm_overflow.providers.scottish_water import (
    ScottishWaterProvider, _datetime, _number, _status,
)


@pytest.fixture
def provider() -> ScottishWaterProvider:
    instance = ScottishWaterProvider.__new__(ScottishWaterProvider)
    instance.hass = MagicMock()
    return instance


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("13", STATUS_ACTIVE),
        ("14", STATUS_RECENT),
        ("15", STATUS_INACTIVE),
        ("16", STATUS_NO_DATA),
        ("99", STATUS_UNKNOWN),
        ("", STATUS_UNKNOWN),
        (None, STATUS_UNKNOWN),
    ],
)
def test_status_mapping(raw, expected):
    assert _status(raw) == expected


def test_parse_site_maps_identity_status_and_location(provider):
    site = provider._parse_site({
        "ASSET_ID": "CSO000008",
        "ASSET_NAME": "CROSSHOUSE CSO",
        "OVERFLOW_STATUS_ID": "13",
        "OVERFLOW_STATUS_DESCRIPTION": "OF - Overflowing",
        "DISCHARGE_OVERFLOW_LOCATION_LATITUDE": "55.61128",
        "DISCHARGE_OVERFLOW_LOCATION_LONGITUDE": "-4.554958",
        "RECEIVING_WATER": "Carmel Water",
        "OVERFLOW_START_DATETIME": "2026-12-17T04:00:00.000Z",
        "OVERFLOW_END_DATETIME": "",
        "DEVICE_LAST_TRANSMITTED_DATETIME": "2026-12-17T04:08:33.040Z",
        "OVERFLOW_DURATION_MIN": "12.5",
        "OVERFLOW_TYPE": "CSO",
    })

    assert site is not None
    assert site.site_id == "scottish_water:CSO000008"
    assert site.status == STATUS_ACTIVE
    assert site.name == "CROSSHOUSE CSO"
    assert site.latitude == pytest.approx(55.61128)
    assert site.longitude == pytest.approx(-4.554958)
    assert site.receiving_water == "Carmel Water"
    assert site.latest_event_start == datetime(2026, 12, 17, 4, 0, tzinfo=timezone.utc)
    assert site.latest_event_end is None
    assert site.extra["current_event_duration_minutes"] == 12.5
    assert site.extra["overflow_type"] == "CSO"


def test_parse_site_keeps_previous_event_separate(provider):
    site = provider._parse_site({
        "ASSET_ID": "CSO000022",
        "OVERFLOW_STATUS_ID": "14",
        "OVERFLOW_START_DATETIME": "2026-12-15T16:50:00Z",
        "OVERFLOW_END_DATETIME": "2026-12-15T22:10:00Z",
        "OVERFLOW_START_DATETIME_PREVIOUS": "2026-12-15T09:15:00Z",
        "OVERFLOW_END_DATETIME_PREVIOUS": "2026-12-15T10:45:00Z",
    })
    assert site.status == STATUS_RECENT
    assert site.latest_event_start == datetime(2026, 12, 15, 16, 50, tzinfo=timezone.utc)
    assert site.extra["previous_event_start"] == datetime(2026, 12, 15, 9, 15, tzinfo=timezone.utc)


def test_parse_site_preserves_missing_values(provider):
    site = provider._parse_site({
        "ASSET_ID": "SPS002095",
        "OVERFLOW_STATUS_ID": "16",
        "DISCHARGE_OVERFLOW_LOCATION_LATITUDE": "",
        "DISCHARGE_OVERFLOW_LOCATION_LONGITUDE": "",
        "OVERFLOW_START_DATETIME": "",
        "OVERFLOW_END_DATETIME": "",
    })
    assert site.status == STATUS_NO_DATA
    assert site.latitude is None
    assert site.longitude is None
    assert site.latest_event_start is None
    assert site.latest_event_end is None


def test_parse_site_rejects_invalid_coordinates(provider):
    site = provider._parse_site({
        "ASSET_ID": "BAD",
        "OVERFLOW_STATUS_ID": "15",
        "DISCHARGE_OVERFLOW_LOCATION_LATITUDE": "999",
        "DISCHARGE_OVERFLOW_LOCATION_LONGITUDE": "-999",
    })
    assert site.latitude is None
    assert site.longitude is None


def test_datetime_and_numeric_helpers():
    assert _datetime("2026-12-17T04:08:33.040Z") == datetime(
        2026, 12, 17, 4, 8, 33, 40000, tzinfo=timezone.utc
    )
    assert _datetime("") is None
    assert _datetime("invalid") is None
    assert _number("410") == 410.0
    assert _number("") is None
    assert _number("invalid") is None


def test_feed_level_timestamp_is_used_as_fallback(provider):
    feed_updated = datetime(2026, 12, 17, 4, 0, tzinfo=timezone.utc)
    site = provider._parse_site({"ASSET_ID": "NO-TX", "OVERFLOW_STATUS_ID": "15"}, feed_updated)
    assert site.last_updated == feed_updated
