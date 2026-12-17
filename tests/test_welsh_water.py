"""Tests for Dŵr Cymru Welsh Water parsing."""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from custom_components.uk_storm_overflow.const import (
    STATUS_ACTIVE, STATUS_INACTIVE, STATUS_RECENT,
    STATUS_UNDER_INVESTIGATION, STATUS_UNKNOWN,
)
from custom_components.uk_storm_overflow.providers.welsh_water import (
    WelshWaterProvider, _normalise_status, _parse_datetime, _web_mercator_to_wgs84,
)


@pytest.fixture
def provider() -> WelshWaterProvider:
    instance = WelshWaterProvider.__new__(WelshWaterProvider)
    instance.hass = MagicMock()
    return instance


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Overflow Operating", STATUS_ACTIVE),
        ("Overflow Not Operating", STATUS_INACTIVE),
        ("Overflow Not Operating (Has in the last 24 hours)", STATUS_RECENT),
        ("Under Investigation", STATUS_UNDER_INVESTIGATION),
        ("unexpected", STATUS_UNKNOWN),
    ],
)
def test_status_mapping(raw, expected):
    assert _normalise_status(raw) == expected


def test_parse_feature_uses_provider_site_id_and_own_schema(provider):
    site = provider._parse_feature({
        "attributes": {
            "DCWW_ID": "DCWW1028",
            "asset_name": "Cambrian View",
            "status": "Overflow Operating",
            "Receiving_Water": "Tributary of Afon Dwyryd",
            "start_date_time_discharge": "2026-12-15T05:15:00",
            "stop_date_time_discharge": None,
            "discharge_duration_hours": "48.1",
        },
        "geometry": {
            "x": -4.0,
            "y": 52.9,
            "spatialReference": {"wkid": 4326},
        },
    })
    assert site is not None
    assert site.site_id == "welsh_water:DCWW1028"
    assert site.status == STATUS_ACTIVE
    assert site.name == "Cambrian View"
    assert site.latitude == pytest.approx(52.9)
    assert site.longitude == pytest.approx(-4.0)
    assert site.latest_event_start == datetime(2026, 12, 15, 5, 15, tzinfo=timezone.utc)
    assert site.latest_event_end is None
    assert site.extra["discharge_duration_hours"] == "48.1"


def test_parse_feature_keeps_recent_and_investigation_distinct(provider):
    recent = provider._parse_feature({
        "attributes": {"DCWW_ID": "RECENT", "status": "Overflow Not Operating (Has in the last 24 hours)"}
    })
    investigation = provider._parse_feature({
        "attributes": {"DCWW_ID": "INV", "status": "Under Investigation"}
    })
    assert recent.status == STATUS_RECENT
    assert investigation.status == STATUS_UNDER_INVESTIGATION


def test_parse_feature_skips_records_without_provider_id(provider):
    assert provider._parse_feature({"attributes": {"objectid": 123, "status": "Overflow Operating"}}) is None


def test_web_mercator_conversion():
    latitude, longitude = _web_mercator_to_wgs84(-445277.96, 6982997.92)
    assert latitude == pytest.approx(52.9, abs=0.01)
    assert longitude == pytest.approx(-4.0, abs=0.01)
    assert _web_mercator_to_wgs84("bad", "bad") == (None, None)


def test_naive_provider_datetime_is_interpreted_as_utc():
    assert _parse_datetime("2026-12-17T04:30:00") == datetime(
        2026, 12, 17, 4, 30, tzinfo=timezone.utc
    )
