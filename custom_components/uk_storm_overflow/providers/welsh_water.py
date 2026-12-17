"""Dŵr Cymru Welsh Water ArcGIS adapter."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
import math
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from ..const import STATUS_ACTIVE, STATUS_INACTIVE, STATUS_RECENT, STATUS_UNDER_INVESTIGATION, STATUS_UNKNOWN
from ..models import OverflowSite
from .base import OverflowProvider

_LOGGER = logging.getLogger(__name__)
LAYER_URL = "https://services3.arcgis.com/KLNF7YxtENPLYVey/arcgis/rest/services/Spill_Prod__External/FeatureServer/0"
PAGE_SIZE = 1000
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=45)


def _parse_datetime(value: Any) -> datetime | None:
    """Parse provider ISO timestamps; naive service timestamps are UTC."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def _web_mercator_to_wgs84(x: Any, y: Any) -> tuple[float | None, float | None]:
    """Convert Web Mercator x/y to latitude/longitude."""
    try:
        x_value, y_value = float(x), float(y)
    except (TypeError, ValueError):
        return None, None
    longitude = x_value / 20037508.342789244 * 180
    latitude = y_value / 20037508.342789244 * 180
    latitude = 180 / math.pi * (2 * math.atan(math.exp(latitude * math.pi / 180)) - math.pi / 2)
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        return None, None
    return latitude, longitude


def _normalise_status(value: Any) -> str:
    """Keep recent and investigation states distinct from active/inactive."""
    return {
        "Overflow Operating": STATUS_ACTIVE,
        "Overflow Not Operating": STATUS_INACTIVE,
        "Overflow Not Operating (Has in the last 24 hours)": STATUS_RECENT,
        "Under Investigation": STATUS_UNDER_INVESTIGATION,
    }.get(str(value or "").strip(), STATUS_UNKNOWN)


class WelshWaterProvider(OverflowProvider):
    """Fetch and normalise Dŵr Cymru's live overflow-site layer."""

    key = "welsh_water"
    name = "Dŵr Cymru Welsh Water"

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    def get_update_interval(self) -> timedelta:
        return timedelta(minutes=10)

    async def async_fetch_sites(self) -> list[OverflowSite]:
        """Fetch all pages, requesting feature geometry in WGS84."""
        session = async_get_clientsession(self.hass)
        url = f"{LAYER_URL}/query"
        offset = 0
        sites: list[OverflowSite] = []
        while True:
            params = {
                "where": "1=1", "outFields": "*", "returnGeometry": "true",
                "outSR": "4326", "resultOffset": offset,
                "resultRecordCount": PAGE_SIZE, "orderByFields": "objectid ASC",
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
                site = self._parse_feature(feature)
                if site is not None:
                    sites.append(site)
            if not payload.get("exceededTransferLimit") and len(features) < PAGE_SIZE:
                break
            if not features:
                break
            offset += len(features)
        _LOGGER.debug("Fetched %s sites from %s", len(sites), self.name)
        return sites

    def _parse_feature(self, feature: dict[str, Any]) -> OverflowSite | None:
        """Convert a feature using the Welsh provider's own schema."""
        attributes = feature.get("attributes") or {}
        fields = {str(key).casefold(): value for key, value in attributes.items()}
        def get(name: str) -> Any:
            return fields.get(name.casefold())

        provider_id = get("DCWW_ID")
        if provider_id in (None, ""):
            return None

        geometry = feature.get("geometry") or {}
        x, y = geometry.get("x"), geometry.get("y")
        spatial_reference = geometry.get("spatialReference") or {}
        # The request explicitly asks ArcGIS to return WGS84 coordinates;
        # some responses omit the spatial reference from individual geometry.
        wkid = spatial_reference.get("latestWkid", spatial_reference.get("wkid", 4326))
        latitude = longitude = None
        if x is not None and y is not None:
            if wkid in (4326, 4283):
                try:
                    longitude, latitude = float(x), float(y)
                except (TypeError, ValueError):
                    pass
            else:
                latitude, longitude = _web_mercator_to_wgs84(x, y)

        raw_status = get("status")
        return OverflowSite(
            site_id=f"{self.key}:{provider_id}",
            provider=self.name,
            status=_normalise_status(raw_status),
            status_raw=raw_status,
            name=get("asset_name"),
            latitude=latitude,
            longitude=longitude,
            last_updated=_parse_datetime(get("EditDate")),
            receiving_water=get("Receiving_Water"),
            latest_event_start=_parse_datetime(get("start_date_time_discharge")),
            latest_event_end=_parse_datetime(get("stop_date_time_discharge")),
            extra={
                "asset_location": get("asset_location"),
                "context_of_asset": get("context_of_asset"),
                "overflow": get("Overflow"),
                "discharge_duration_hours": get("discharge_duration_hours"),
                "discharge_duration_last_7_days_hours": get("discharge_duration_last_7_daysH"),
                "linked_bathing_water": get("Linked_Bathing_Water"),
                "water_quality_url": get("WaterQualityURL"),
                "batch": get("Batch"),
            },
        )
