"""Tests for the shared English ArcGIS parser."""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from custom_components.uk_storm_overflow.const import (
    STATUS_ACTIVE,
    STATUS_INACTIVE,
    STATUS_OFFLINE,
    STATUS_UNKNOWN,
)
from custom_components.uk_storm_overflow.providers.arcgis import (
    ARCGIS_SOURCES,
    ArcGISOverflowProvider,
    _normalise_status,
    _parse_datetime,
    _parse_coordinate,
)


@pytest.fixture
def provider() -> ArcGISOverflowProvider:
    """Create a Yorkshire Water parser without needing a HA runtime."""
    instance = ArcGISOverflowProvider.__new__(ArcGISOverflowProvider)
    instance.hass = MagicMock()
    instance.source = ARCGIS_SOURCES[0]
    instance.key = instance.source.key
    instance.name = instance.source.name
    return instance


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (1, STATUS_ACTIVE),
        ("1", STATUS_ACTIVE),
        (0, STATUS_INACTIVE),
        ("0", STATUS_INACTIVE),
        (-1, STATUS_OFFLINE),
        ("-1", STATUS_OFFLINE),
        (None, STATUS_UNKNOWN),
        (99, STATUS_UNKNOWN),
        ("unexpected", STATUS_UNKNOWN),
    ],
)
def test_normalise_status(raw, expected):
    """Only documented numeric status codes are mapped."""
    assert _normalise_status(raw) == expected


def test_parse_site_uses_provider_id_not_objectid(provider):
    """Provider Id is used for stable identity, never ArcGIS OBJECTID."""
    site = provider._parse_site(
        {
            "OBJECTID": 98765,
            "Id": "YOR123",
            "Company": "Yorkshire Water",
            "Status": 1,
            "Latitude": 53.8,
            "Longitude": -1.5,
        }
    )

    assert site is not None
    assert site.site_id == "yorkshire_water:YOR123"
    assert site.status == STATUS_ACTIVE
    assert site.status_raw == 1
    assert site.latitude == 53.8
    assert site.longitude == -1.5


def test_parse_site_handles_case_variations(provider):
    """Field lookup is case-insensitive."""
    site = provider._parse_site(
        {
            "objectid": 10,
            "id": "SW001",
            "status": 0,
            "latitude": 50.7,
            "longitude": -2.4,
            "statusStart": 1797485143000,
            "lastUpdated": 1797485144000,
            "receivingWaterCourse": "River Test",
            "latestEventStart": 1797485000000,
            "latestEventEnd": 1797485100000,
        }
    )

    assert site is not None
    assert site.status == STATUS_INACTIVE
    assert site.receiving_water == "River Test"
    assert site.status_updated_at == datetime.fromtimestamp(
        1797485143, tz=timezone.utc
    )
    assert site.latest_event_start == datetime.fromtimestamp(
        1797485000, tz=timezone.utc
    )
    assert site.latest_event_end == datetime.fromtimestamp(
        1797485100, tz=timezone.utc
    )


def test_parse_site_does_not_use_objectid_as_site_id(provider):
    """Rows without provider Id are skipped rather than assigned OID."""
    assert provider._parse_site({"OBJECTID": 42, "Status": 1}) is None


def test_parse_site_rejects_out_of_range_coordinates(provider):
    """Out-of-range coordinates are represented as missing."""
    site = provider._parse_site(
        {"Id": "BAD1", "Status": 0, "Latitude": 3850000, "Longitude": -200}
    )

    assert site is not None
    assert site.latitude is None
    assert site.longitude is None


def test_parse_site_keeps_missing_values_as_none(provider):
    """Null source values remain null rather than being inferred."""
    site = provider._parse_site({"Id": "NULL1", "Status": 0})

    assert site is not None
    assert site.latitude is None
    assert site.longitude is None
    assert site.last_updated is None
    assert site.latest_event_start is None
    assert site.latest_event_end is None


def test_parse_datetime_epoch_milliseconds():
    """ArcGIS date numbers are epoch milliseconds in UTC."""
    assert _parse_datetime(1797485143000) == datetime.fromtimestamp(
        1797485143, tz=timezone.utc
    )


def test_parse_datetime_iso_z():
    """ISO timestamps with Z are parsed as UTC."""
    assert _parse_datetime("2026-12-17T04:30:00Z") == datetime(
        2026, 12, 17, 4, 30, tzinfo=timezone.utc
    )


def test_parse_datetime_naive_is_treated_as_utc():
    """Naive timestamps from these feeds are interpreted as UTC."""
    assert _parse_datetime("2026-12-17T04:30:00") == datetime(
        2026, 12, 17, 4, 30, tzinfo=timezone.utc
    )


@pytest.mark.parametrize("value", [None, "", "not-a-date", object()])
def test_parse_datetime_invalid_values(value):
    """Invalid or absent timestamps return None."""
    assert _parse_datetime(value) is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [(53.5, 53.5), ("-1.2", -1.2), (None, None), ("", None), ("bad", None)],
)
def test_parse_coordinate(value, expected):
    """Coordinate values are safely converted."""
    assert _parse_coordinate(value) == expected


def test_all_nine_english_sources_are_configured():
    """The ArcGIS adapter covers exactly the nine validated English feeds."""
    assert len(ARCGIS_SOURCES) == 9
    assert len({source.key for source in ARCGIS_SOURCES}) == 9
