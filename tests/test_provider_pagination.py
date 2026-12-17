"""Pagination tests for ArcGIS-backed provider adapters."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from custom_components.uk_storm_overflow.providers import arcgis, welsh_water


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None

    def raise_for_status(self):
        return None

    async def json(self, content_type=None):
        return self.payload


class FakeSession:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.params_seen = []

    def get(self, url, params, timeout):
        self.params_seen.append(params)
        return FakeResponse(self.payloads.pop(0))


@pytest.mark.asyncio
async def test_arcgis_fetch_continues_when_short_page_exceeds_transfer_limit(monkeypatch):
    session = FakeSession([
        {
            "features": [
                {"attributes": {"Id": "YOR1", "Status": 1}},
                {"attributes": {"Id": "YOR2", "Status": 0}},
            ],
            "exceededTransferLimit": True,
        },
        {
            "features": [{"attributes": {"Id": "YOR3", "Status": 1}}],
            "exceededTransferLimit": False,
        },
    ])
    monkeypatch.setattr(arcgis, "async_get_clientsession", lambda hass: session)
    provider = arcgis.ArcGISOverflowProvider.__new__(arcgis.ArcGISOverflowProvider)
    provider.hass = MagicMock()
    provider.source = arcgis.ARCGIS_SOURCES[0]
    provider.key = provider.source.key
    provider.name = provider.source.name

    sites = await provider.async_fetch_sites()

    assert [site.site_id for site in sites] == [
        "yorkshire_water:YOR1",
        "yorkshire_water:YOR2",
        "yorkshire_water:YOR3",
    ]
    assert len(session.params_seen) == 2
    assert session.params_seen[0]["resultOffset"] == 0
    assert session.params_seen[1]["resultOffset"] == 2

@pytest.mark.asyncio
async def test_arcgis_fetch_deduplicates_identical_provider_rows(monkeypatch):
    duplicate_attributes = {
        "Id": "AWS00528",
        "Status": 0,
        "Latitude": 53.599135,
        "Longitude": -0.06300362,
        "LastUpdated": 1797493564839,
    }
    session = FakeSession([
        {
            "features": [
                {"attributes": {**duplicate_attributes, "ObjectId": 966}},
                {"attributes": {**duplicate_attributes, "ObjectId": 967}},
            ],
            "exceededTransferLimit": False,
        }
    ])
    monkeypatch.setattr(arcgis, "async_get_clientsession", lambda hass: session)
    provider = arcgis.ArcGISOverflowProvider.__new__(arcgis.ArcGISOverflowProvider)
    provider.hass = MagicMock()
    provider.source = next(
        source for source in arcgis.ARCGIS_SOURCES if source.key == "anglian_water"
    )
    provider.key = provider.source.key
    provider.name = provider.source.name

    sites = await provider.async_fetch_sites()

    assert len(sites) == 1
    assert sites[0].site_id == "anglian_water:AWS00528"


@pytest.mark.asyncio
async def test_arcgis_fetch_rejects_conflicting_duplicate_provider_rows(monkeypatch):
    session = FakeSession([
        {
            "features": [
                {"attributes": {"Id": "DUP1", "Status": 0}},
                {"attributes": {"Id": "DUP1", "Status": 1}},
            ],
            "exceededTransferLimit": False,
        }
    ])
    monkeypatch.setattr(arcgis, "async_get_clientsession", lambda hass: session)
    provider = arcgis.ArcGISOverflowProvider.__new__(arcgis.ArcGISOverflowProvider)
    provider.hass = MagicMock()
    provider.source = arcgis.ARCGIS_SOURCES[0]
    provider.key = provider.source.key
    provider.name = provider.source.name

    with pytest.raises(ValueError, match="conflicting records"):
        await provider.async_fetch_sites()


@pytest.mark.asyncio
async def test_welsh_water_fetch_continues_when_short_page_exceeds_transfer_limit(monkeypatch):
    session = FakeSession([
        {
            "features": [{
                "attributes": {"DCWW_ID": "DCWW1", "status": "Overflow Operating"},
                "geometry": {"x": -4.0, "y": 52.9, "spatialReference": {"wkid": 4326}},
            }],
            "exceededTransferLimit": True,
        },
        {
            "features": [{
                "attributes": {"DCWW_ID": "DCWW2", "status": "Overflow Not Operating"},
                "geometry": {"x": -3.0, "y": 53.0, "spatialReference": {"wkid": 4326}},
            }],
            "exceededTransferLimit": False,
        },
    ])
    monkeypatch.setattr(welsh_water, "async_get_clientsession", lambda hass: session)
    provider = welsh_water.WelshWaterProvider.__new__(welsh_water.WelshWaterProvider)
    provider.hass = MagicMock()

    sites = await provider.async_fetch_sites()

    assert [site.site_id for site in sites] == [
        "welsh_water:DCWW1",
        "welsh_water:DCWW2",
    ]
    assert len(session.params_seen) == 2
    assert session.params_seen[1]["resultOffset"] == 1
    assert session.params_seen[0]["outSR"] == "4326"
