"""Shared ArcGIS implementation for English water-company feeds.

All field access is by name. ArcGIS object IDs are used only for pagination;
the provider's own Id field forms the stable site identifier.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import logging
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from ..const import STATUS_ACTIVE, STATUS_INACTIVE, STATUS_OFFLINE, STATUS_UNKNOWN
from ..models import OverflowSite
from .base import OverflowProvider

_LOGGER = logging.getLogger(__name__)
PAGE_SIZE = 1000
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)


@dataclass(frozen=True, slots=True)
class ArcGISSource:
    """Configuration for one English ArcGIS feature layer."""

    key: str
    name: str
    layer_url: str
    update_minutes: int


ARCGIS_SOURCES: tuple[ArcGISSource, ...] = (
    ArcGISSource("yorkshire_water", "Yorkshire Water", "https://services-eu1.arcgis.com/1WqkK5cDKUbF0CkH/arcgis/rest/services/Yorkshire_Water_Storm_Overflow_Activity/FeatureServer/0", 60),
    ArcGISSource("severn_trent", "Severn Trent Water", "https://services1.arcgis.com/NO7lTIlnxRMMG9Gw/arcgis/rest/services/Severn_Trent_Water_Storm_Overflow_Activity/FeatureServer/0", 60),
    ArcGISSource("anglian_water", "Anglian Water", "https://services3.arcgis.com/VCOY1atHWVcDlvlJ/arcgis/rest/services/stream_service_outfall_locations_view/FeatureServer/0", 60),
    ArcGISSource("wessex_water", "Wessex Water", "https://services.arcgis.com/3SZ6e0uCvPROr4mS/arcgis/rest/services/Wessex_Water_Storm_Overflow_Activity/FeatureServer/0", 5),
    ArcGISSource("united_utilities", "United Utilities", "https://services5.arcgis.com/5eoLvR0f8HKb7HWP/arcgis/rest/services/United_Utilities_Storm_Overflow_Activity/FeatureServer/0", 60),
    ArcGISSource("thames_water", "Thames Water", "https://services2.arcgis.com/g6o32ZDQ33GpCIu3/arcgis/rest/services/Thames_Water_Storm_Overflow_Activity_(Production)_view/FeatureServer/0", 5),
    ArcGISSource("south_west_water", "South West Water", "https://services-eu1.arcgis.com/OMdMOtfhATJPcHe3/arcgis/rest/services/NEH_outlets_PROD/FeatureServer/0", 10),
    ArcGISSource("southern_water", "Southern Water", "https://services-eu1.arcgis.com/6qJmARkS2dt2IjVA/arcgis/rest/services/SouthernWater_StormOverflowActivity_PROD_view/FeatureServer/0", 2),
    ArcGISSource("northumbrian_water", "Northumbrian Water", "https://services-eu1.arcgis.com/MSNNjkZ51iVh8yBj/arcgis/rest/services/Northumbrian_Water_Storm_Overflow_Activity_2_view/FeatureServer/0", 10),
)


def _field_map(attributes: dict[str, Any]) -> dict[str, Any]:
    """Build case-insensitive field lookup."""
    return {str(key).casefold(): value for key, value in attributes.items()}


def _get(fields: dict[str, Any], *names: str) -> Any:
    """Return the first matching field."""
    for name in names:
        if name.casefold() in fields:
            return fields[name.casefold()]
    return None


def _parse_datetime(value: Any) -> datetime | None:
    """Parse ArcGIS epoch-millisecond dates and ISO timestamps as UTC."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)
    return None


def _parse_coordinate(value: Any) -> float | None:
    """Parse a coordinate value."""
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalise_status(value: Any) -> str:
    """Translate documented English ArcGIS status codes."""
    try:
        code = int(value)
    except (TypeError, ValueError):
        return STATUS_UNKNOWN
    return {1: STATUS_ACTIVE, 0: STATUS_INACTIVE, -1: STATUS_OFFLINE}.get(
        code, STATUS_UNKNOWN
    )


class ArcGISOverflowProvider(OverflowProvider):
    """Fetch and normalise one English water-company ArcGIS layer."""

    def __init__(self, hass: HomeAssistant, source: ArcGISSource) -> None:
        self.hass = hass
        self.source = source
        self.key = source.key
        self.name = source.name

    def get_update_interval(self) -> timedelta:
        """Return the published source refresh cadence."""
        return timedelta(minutes=self.source.update_minutes)

    async def async_fetch_sites(self) -> list[OverflowSite]:
        """Fetch all pages from the public ArcGIS query endpoint."""
        session = async_get_clientsession(self.hass)
        url = f"{self.source.layer_url.rstrip('/')}/query"
        offset = 0
        sites_by_id: dict[str, OverflowSite] = {}

        while True:
            params = {
                "where": "1=1",
                "outFields": "*",
                "returnGeometry": "false",
                "resultOffset": offset,
                "resultRecordCount": PAGE_SIZE,
                "orderByFields": "OBJECTID ASC",
                "f": "json",
            }
            async with session.get(url, params=params, timeout=REQUEST_TIMEOUT) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)

            if "error" in payload:
                raise ValueError(f"{self.name} ArcGIS error: {payload['error']}")

            features = payload.get("features")
            if not isinstance(features, list):
                raise ValueError(f"{self.name} returned an invalid ArcGIS response")

            for feature in features:
                site = self._parse_site(feature.get("attributes") or {})
                if site is None:
                    continue
                existing = sites_by_id.get(site.site_id)
                if existing is None:
                    sites_by_id[site.site_id] = site
                elif existing == site:
                    # Some public layers contain byte-for-byte duplicate site
                    # rows with different internal OBJECTIDs. Count the real
                    # provider site once, but make the source defect visible.
                    _LOGGER.warning(
                        "%s returned an identical duplicate for site %s; "
                        "ignoring the duplicate row",
                        self.name,
                        site.site_id,
                    )
                else:
                    # Never silently choose between conflicting records for
                    # one stable provider ID: retain provider failure handling.
                    raise ValueError(
                        f"{self.name} returned conflicting records for "
                        f"site ID {site.site_id}"
                    )

            # Some ArcGIS layers set exceededTransferLimit even when the
            # returned page is shorter than the requested page size. Honour
            # that flag rather than silently truncating the national dataset.
            if not payload.get("exceededTransferLimit") and len(features) < PAGE_SIZE:
                break
            if not features:
                break
            offset += len(features)

        sites = list(sites_by_id.values())
        _LOGGER.debug("Fetched %s unique sites from %s", len(sites), self.name)
        return sites

    def _parse_site(self, attributes: dict[str, Any]) -> OverflowSite | None:
        """Convert one provider feature into the common model."""
        fields = _field_map(attributes)
        provider_site_id = _get(fields, "Id")
        if provider_site_id in (None, ""):
            # OBJECTID is an internal row ID and must not become the site ID.
            return None

        latitude = _parse_coordinate(_get(fields, "Latitude"))
        longitude = _parse_coordinate(_get(fields, "Longitude"))
        if latitude is not None and not -90 <= latitude <= 90:
            latitude = None
        if longitude is not None and not -180 <= longitude <= 180:
            longitude = None

        raw_status = _get(fields, "Status")
        return OverflowSite(
            site_id=f"{self.key}:{provider_site_id}",
            provider=self.name,
            status=_normalise_status(raw_status),
            status_raw=raw_status,
            latitude=latitude,
            longitude=longitude,
            status_updated_at=_parse_datetime(_get(fields, "StatusStart", "statusStart")),
            last_updated=_parse_datetime(_get(fields, "LastUpdated", "lastUpdated")),
            receiving_water=_get(fields, "ReceivingWaterCourse", "receivingWaterCourse"),
            latest_event_start=_parse_datetime(_get(fields, "LatestEventStart", "latestEventStart")),
            latest_event_end=_parse_datetime(_get(fields, "LatestEventEnd", "latestEventEnd")),
            extra={"company": _get(fields, "Company", "company")},
        )


def create_arcgis_providers(hass: HomeAssistant) -> dict[str, ArcGISOverflowProvider]:
    """Create all nine English ArcGIS provider adapters."""
    return {
        source.key: ArcGISOverflowProvider(hass, source)
        for source in ARCGIS_SOURCES
    }
