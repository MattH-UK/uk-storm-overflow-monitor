"""Standalone live validation for the public water-company feeds.

Run outside pytest/Home Assistant's network-restricted test harness:
    python scripts/validate_live_providers.py
"""
from __future__ import annotations

import asyncio
import sys
from collections import Counter
from pathlib import Path
from typing import Any

# Allow direct execution from the repository root and from GitHub Actions.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT))

import aiohttp

from custom_components.uk_storm_overflow.providers import arcgis, scottish_water, welsh_water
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

UK_BOUNDS = (49.0, 61.5, -9.0, 2.5)
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=180)


async def validate_provider(
    name: str, module: Any, provider: Any, session: aiohttp.ClientSession
) -> bool:
    """Run one real provider adapter and report basic data integrity."""
    module.async_get_clientsession = lambda _hass: session
    print(f"\nChecking {name}...", flush=True)
    try:
        sites = await asyncio.wait_for(provider.async_fetch_sites(), timeout=180)
    except Exception as err:  # Keep failures isolated so every provider is attempted.
        print(f"  FAILED: {type(err).__name__}: {err}", flush=True)
        return False

    if not sites:
        print("  FAILED: feed returned no usable sites", flush=True)
        return False

    ids = [site.site_id for site in sites]
    duplicates = sorted(
        site_id for site_id, count in Counter(ids).items() if count > 1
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
    statuses = Counter(site.status for site in sites)
    missing_timestamps = sum(site.last_updated is None for site in sites)

    print(
        f"  Sites: {len(sites)} | coordinates: {len(coordinates)} | "
        f"outside broad UK bounds: {len(outside_uk)} | "
        f"missing last_updated: {missing_timestamps}",
        flush=True,
    )
    print(f"  Statuses: {dict(sorted(statuses.items()))}", flush=True)

    problems = []
    if duplicates:
        problems.append(f"duplicate IDs: {duplicates[:5]}")
        # Fetch the raw source rows for duplicate ArcGIS IDs so we can tell
        # whether the provider reuses an ID or our parser maps rows incorrectly.
        if isinstance(provider, ArcGISOverflowProvider):
            raw_ids = [site_id.split(":", 1)[1] for site_id in duplicates[:5]]
            quoted_ids = ", ".join("'" + value.replace("'", "''") + "'" for value in raw_ids)
            url = f"{provider.source.layer_url.rstrip('/')}/query"
            try:
                async with session.get(
                    url,
                    params={
                        "where": f"Id IN ({quoted_ids})",
                        "outFields": "*",
                        "returnGeometry": "true",
                        "f": "json",
                    },
                    timeout=REQUEST_TIMEOUT,
                ) as response:
                    response.raise_for_status()
                    raw_payload = await response.json(content_type=None)
                raw_features = raw_payload.get("features", [])
                print(
                    f"  Raw source rows for duplicate IDs: {len(raw_features)}",
                    flush=True,
                )
                for feature in raw_features[:20]:
                    print(
                        f"    attributes={feature.get('attributes', {})!r}; "
                        f"geometry={feature.get('geometry', {})!r}",
                        flush=True,
                    )
            except Exception as err:
                print(
                    f"  Could not retrieve raw duplicate rows: "
                    f"{type(err).__name__}: {err}",
                    flush=True,
                )
    if outside_uk:
        problems.append(
            "coordinates outside UK bounds: "
            f"{[(s.site_id, s.latitude, s.longitude) for s in outside_uk[:5]]}"
        )
    if problems:
        print(f"  FAILED: {'; '.join(problems)}", flush=True)
        return False

    print("  PASSED", flush=True)
    return True


async def main() -> int:
    """Validate all eleven providers without pytest's socket restrictions."""
    connector = aiohttp.TCPConnector(
        resolver=aiohttp.resolver.ThreadedResolver(),
        use_dns_cache=False,
    )
    async with aiohttp.ClientSession(
        connector=connector, timeout=REQUEST_TIMEOUT
    ) as session:
        providers = [
            (
                source.name,
                arcgis,
                ArcGISOverflowProvider(object(), source),
            )
            for source in ARCGIS_SOURCES
        ]
        providers.extend(
            [
                (
                    WelshWaterProvider.name,
                    welsh_water,
                    WelshWaterProvider(object()),
                ),
                (
                    ScottishWaterProvider.name,
                    scottish_water,
                    ScottishWaterProvider(object()),
                ),
            ]
        )

        results = []
        for name, module, provider in providers:
            results.append(await validate_provider(name, module, provider, session))

    passed = sum(results)
    failed = len(results) - passed
    print(f"\nSummary: {passed}/{len(results)} providers passed; {failed} failed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
