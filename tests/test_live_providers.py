"""Opt-in live checks against the public water-company feeds.

Run with:
    python -m pytest -m live tests/test_live_providers.py -v -s

These checks intentionally contact public endpoints and are excluded from the
normal deterministic unit-test workflow.
"""
from __future__ import annotations

import asyncio
from collections import Counter

import pytest

from custom_components.uk_storm_overflow.providers.arcgis import (
    ARCGIS_SOURCES,
    ArcGISOverflowProvider,
)
from custom_components.uk_storm_overflow.providers.scottish_water import (
    ScottishWaterProvider,
)
from custom_components.uk_storm_overflow.providers.welsh_water import (
    WelshWaterProvider,
)

UK_BOUNDS = (49.0, 61.5, -9.0, 2.5)  # min lat, max lat, min lon, max lon


@pytest.mark.live
@pytest.mark.enable_socket
@pytest.mark.parametrize("source", ARCGIS_SOURCES, ids=lambda source: source.key)
async def test_live_english_arcgis_provider(hass, source):
    """Exercise the real adapter, including all ArcGIS result pages."""
    provider = ArcGISOverflowProvider(hass, source)
    sites = await asyncio.wait_for(provider.async_fetch_sites(), timeout=120)
    _check_sites(source.name, sites)


@pytest.mark.live
@pytest.mark.enable_socket
async def test_live_welsh_water_provider(hass):
    """Exercise the real Welsh Water adapter and its pagination."""
    provider = WelshWaterProvider(hass)
    sites = await asyncio.wait_for(provider.async_fetch_sites(), timeout=120)
    _check_sites(provider.name, sites)


@pytest.mark.live
@pytest.mark.enable_socket
async def test_live_scottish_water_provider(hass):
    """Exercise the real Scottish Water national API adapter."""
    provider = ScottishWaterProvider(hass)
    sites = await asyncio.wait_for(provider.async_fetch_sites(), timeout=120)
    _check_sites(provider.name, sites)


def _check_sites(provider_name, sites):
    """Print a compact validation report and enforce core data integrity."""
    assert sites, f"{provider_name}: feed returned no usable sites"

    site_ids = [site.site_id for site in sites]
    duplicates = sorted(
        site_id for site_id, count in Counter(site_ids).items() if count > 1
    )
    assert not duplicates, (
        f"{provider_name}: {len(duplicates)} duplicate site IDs; "
        f"examples: {duplicates[:5]}"
    )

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
    status_counts = Counter(site.status for site in sites)
    missing_ids = sum(not site.site_id for site in sites)
    missing_timestamps = sum(site.last_updated is None for site in sites)

    print(
        f"\\n{provider_name}: {len(sites)} sites | "
        f"{len(coordinates)} with coordinates | "
        f"{len(outside_uk)} outside broad UK bounds | "
        f"{missing_timestamps} without last_updated"
    )
    print(f"  Statuses: {dict(sorted(status_counts.items()))}")
    if outside_uk:
        examples = [
            (site.site_id, site.latitude, site.longitude)
            for site in outside_uk[:5]
        ]
        print(f"  Coordinate examples outside broad UK bounds: {examples}")

    assert not missing_ids, f"{provider_name}: site with missing ID"
    assert not outside_uk, (
        f"{provider_name}: coordinates outside broad UK bounds: "
        f"{[(s.site_id, s.latitude, s.longitude) for s in outside_uk[:5]]}"
    )
