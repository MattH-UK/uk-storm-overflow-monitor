"""Scottish Water near-real-time API adapter."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from ..const import STATUS_ACTIVE, STATUS_INACTIVE, STATUS_RECENT, STATUS_NO_DATA, STATUS_UNKNOWN
from ..models import OverflowSite
from .base import OverflowProvider

_LOGGER = logging.getLogger(__name__)
API_URL = "https://api.scottishwater.co.uk/overflow-event-monitoring/v1/near-real-time"
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=60)


def _value(record: dict[str, Any], key: str) -> Any:
    """Return a non-empty value, preserving meaningful zero and false."""
    value = record.get(key)
    return None if value == "" else value


def _number(value: Any) -> float | None:
    """Parse numeric values represented as strings."""
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _datetime(value: Any) -> datetime | None:
    """Parse ISO timestamps supplied in UTC."""
    if value in (None, "") or not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def _datetime_from_epoch_ms(value: Any) -> datetime | None:
    """Convert the feed-level millisecond timestamp to UTC."""
    if value in (None, ""):
        return None
    try:
        return datetime.fromtimestamp(float(value) / 1000, tz=timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _status(value: Any) -> str:
    """Map Scottish Water's documented status identifiers."""
    try:
        status_id = int(value)
    except (TypeError, ValueError):
        return STATUS_UNKNOWN
    return {
        13: STATUS_ACTIVE,
        14: STATUS_RECENT,
        15: STATUS_INACTIVE,
        16: STATUS_NO_DATA,
    }.get(status_id, STATUS_UNKNOWN)


class ScottishWaterProvider(OverflowProvider):
    """Fetch and normalise Scottish Water's national feed."""

    key = "scottish_water"
    name = "Scottish Water"

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    def get_update_interval(self) -> timedelta:
        """Use a conservative interval for the full national response."""
        return timedelta(minutes=15)

    async def async_fetch_sites(self) -> list[OverflowSite]:
        """Download the complete response; filter/limit parameters are ignored."""
        session = async_get_clientsession(self.hass)
        async with session.get(API_URL, timeout=REQUEST_TIMEOUT) as response:
            response.raise_for_status()
            payload = await response.json(content_type=None)

        if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
            raise ValueError(f"{self.name} returned an invalid API response")

        feed_updated = _datetime_from_epoch_ms(payload.get("last_updated"))
        sites: list[OverflowSite] = []
        for record in payload["results"]:
            site = self._parse_site(record, feed_updated)
            if site is not None:
                sites.append(site)

        _LOGGER.debug("Fetched %s sites from %s", len(sites), self.name)
        return sites

    def _parse_site(
        self, record: dict[str, Any], feed_updated: datetime | None = None
    ) -> OverflowSite | None:
        """Convert one Scottish Water record into the common model."""
        asset_id = _value(record, "ASSET_ID")
        if asset_id is None:
            return None

        raw_status = _value(record, "OVERFLOW_STATUS_ID")
        latitude = _number(_value(record, "DISCHARGE_OVERFLOW_LOCATION_LATITUDE"))
        longitude = _number(_value(record, "DISCHARGE_OVERFLOW_LOCATION_LONGITUDE"))
        if latitude is not None and not -90 <= latitude <= 90:
            latitude = None
        if longitude is not None and not -180 <= longitude <= 180:
            longitude = None

        last_transmitted = _datetime(_value(record, "LAST_TRANSMITTED_DATETIME"))
        device_transmitted = _datetime(_value(record, "DEVICE_LAST_TRANSMITTED_DATETIME"))
        return OverflowSite(
            site_id=f"{self.key}:{asset_id}",
            provider=self.name,
            status=_status(raw_status),
            status_raw=raw_status,
            name=_value(record, "ASSET_NAME"),
            latitude=latitude,
            longitude=longitude,
            last_updated=device_transmitted or last_transmitted or feed_updated,
            receiving_water=_value(record, "RECEIVING_WATER"),
            latest_event_start=_datetime(_value(record, "OVERFLOW_START_DATETIME")),
            latest_event_end=_datetime(_value(record, "OVERFLOW_END_DATETIME")),
            extra={
                "status_description": _value(record, "OVERFLOW_STATUS_DESCRIPTION"),
                "internal_overflow_status_id": _value(record, "INTERNAL_OVERFLOW_STATUS_ID"),
                "overflow_type": _value(record, "OVERFLOW_TYPE"),
                "licence_number": _value(record, "LICENCE_NUMBER"),
                "measurement_point_description": _value(record, "SW_UNIQUE_MEASUREMENT_POINT_DESCRIPTION"),
                "postcode": _value(record, "DISCHARGE_OVERFLOW_LOCATION_POSTCODE"),
                "grid_reference": _value(record, "DISCHARGE_OVERFLOW_LOCATION_GRID_REFERENCE"),
                "local_authority": _value(record, "LOCAL_AUTHORITY_NAME"),
                "investment_priority": _value(record, "INVESTMENT_PRIORITY"),
                "investment_driver_aesthetic": _value(record, "IS_INVESTMENT_DRIVER_AESTHETIC"),
                "investment_driver_water_quality": _value(record, "IS_INVESTMENT_DRIVER_WATER_QUALITY"),
                "investment_driver_dry_weather": _value(record, "IS_INVESTMENT_DRIVER_OPERATING_IN_DRY_WEATHER"),
                "investment_driver_emergency_storage": _value(record, "IS_INVESTMENT_DRIVER_EMERGENCY_STORAGE"),
                "current_event_duration_minutes": _number(_value(record, "OVERFLOW_DURATION_MIN")),
                "previous_event_start": _datetime(_value(record, "OVERFLOW_START_DATETIME_PREVIOUS")),
                "previous_event_end": _datetime(_value(record, "OVERFLOW_END_DATETIME_PREVIOUS")),
                "previous_event_duration_minutes": _number(_value(record, "OVERFLOW_DURATION_MIN_PREVIOUS")),
                "total_overflows_duration_minutes_past_48_hours": _number(_value(record, "TOTAL_OVERFLOWS_DURATION_MIN_PAST_48_HRS")),
                "rainfall_history": _number(_value(record, "RAINFALL_HISTORY")),
                "last_transmitted_at": last_transmitted,
                "device_last_transmitted_at": device_transmitted,
                "overflow_discharge_id": _value(record, "OVERFLOW_DISCHARGEID"),
                "previous_overflow_discharge_id": _value(record, "OVERFLOW_DISCHARGEID_PREVIOUS"),
                "feed_updated_at": feed_updated,
            },
        )
