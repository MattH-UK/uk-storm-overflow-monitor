"""Opt-in live checks against the public water-company feeds.

Run with:
    python -m pytest -m live tests/test_live_providers.py -v -s

These checks contact public endpoints and are excluded from deterministic tests.
"""
from __future__ import annotations

import asyncio
from collections import Counter

import aiohttp
import pytest

from custom_components.uk_storm_overflow.providers import arcgis, scottish_water, welsh_water
from custom_components.uk_storm_overflow.providers.arcgis import ARCGIS_SOURCES, ArcGISOverflowProvider
from custom_components.uk_storm_overflow.providers.scottish_water import ScottishWaterProvider
from custom_components.uk_storm_overflow.providers.welsh_water import WelshWaterProvider

UK_BOUNDS = (49.0, 61.5, -9.0, 2.5)


@pytest.mark.live
@pytest.mark.enable_socket
@pytest.mark.parametrize("source", ARCGIS_SOURCES, ids=lambda source: source.key)
async def test_live_english_arcgis_provider(source, monkeypatch):
    """Exercise the real English adapter, including all result pages."""
    sites = await _fetch_with_real_session(
        monkeypatch, arcgis, ArcGISOverflowProvider(object(), source)
    )
    _check_sites(source.name, sites)


@pytest.mark.live
@pytest.mark.enable_socket
async def test_live_welsh_water_provider(monkeypatch):
    """Exercise the real Welsh Water adapter and pagination."""
    provider = WelshWaterProvider(object())
    sites = await _fetch_with_real_session(monkeypatch, welsh_water, provider)
    _check_sites(provider.name, sites)


@pytest.mark.live
@pytest.mark.enable_socket
async def test_live_scottish_water_provider(monkeypatch):
    """Exercise the real Scottish Water API adapter."""
    provider = ScottishWaterProvider(object())
    sites = await _fetch_with_real_session(monkeypatch, scottish_water, provider)
    _check_sites(provider.name, sites)


async def _fetch_with_real_session(monkeypatch, provider_module, provider):
    """Give the production adapter a fresh, loop-local real HTTP session."""
    connector = aiohttp.TCPConnector(
        resolver=aiohttp.resolver.ThreadedResolver(),
        use_dns_cache=False,
    )
    async with aiohttp.ClientSession(connector=connector) as session:
        monkeypatch.setattr(
            provider_module, "async_get_clientsession", lambda _hass: session
        )
        return await asyncio.wait_for(provider.async_fetch_sites(), timeout=180)


def _check_sites(provider_name, sites):
    """Print compact data-quality results and enforce core integrity."""
    assert sites, f"{provider_name}: feed returned no usable sites"
    site_ids = [site.site_id for site in sites]
    duplicates = sorted(
        site_id for site_id, count in Counter(site_ids).items() if count > 1
    )
    assert not duplicates, f"{provider_name}: duplicate site IDs: {duplicates[:5]}"

    coordinates = [
        site for site in sites
        if site.latitude is not None and site.longitude is not None
    ]
    outside_uk = [
        site for site in coordinates
        if not (
            UK_BOUNDS[0] <= site.latitude <= UK_BOUNDS[1]
            and UK_BOUNDS[2] <= site.longitude <= UK_BOUNDS[3]
        )
    ]
    statuses = Counter(site.status for site in sites)
    missing_timestamps = sum(site.last_updated is None for site in sites)

    print(
        f"\\n{provider_name}: {len(sites)} sites; "
        f"{len(coordinates)} with coordinates; "
        f"{len(outside_uk)} outside broad UK bounds; "
        f"{missing_timestamps} without last_updated"
    )
    print(f"  Statuses: {dict(sorted(statuses.items()))}")
    assert not outside_uk, (
        f"{provider_name}: coordinates outside broad UK bounds: "
        f"{[(s.site_id, s.latitude, s.longitude) for s in outside_uk[:5]]}"
    )
