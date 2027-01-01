"""Coordinator for national and provider-level data."""
from __future__ import annotations

import asyncio
import aiohttp
from datetime import datetime, timedelta, timezone
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import (
    DOMAIN,
    STATUS_ACTIVE,
    STATUS_OFFLINE,
    STATUS_RECENT,
    STATUS_UNDER_INVESTIGATION,
    STATUS_NO_DATA,
)
from .models import OverflowSite
from .providers.arcgis import create_arcgis_providers
from .providers.welsh_water import WelshWaterProvider
from .providers.scottish_water import ScottishWaterProvider
from .weather import async_fetch_regional_weather

_LOGGER = logging.getLogger(__name__)
MIN_UPDATE_INTERVAL = timedelta(minutes=2)


class StormOverflowCoordinator(DataUpdateCoordinator[dict]):
    """Refresh providers independently and retain last successful data."""

    def __init__(
        self, hass: HomeAssistant, enabled_providers: list[str] | tuple[str, ...]
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=MIN_UPDATE_INTERVAL,
            # Cached provider data is rebuilt into an equivalent summary on
            # coordinator ticks when no provider or weather data has changed.
            # Avoid waking every entity and dashboard for those identical results.
            always_update=False,
        )
        all_providers = create_arcgis_providers(hass)
        all_providers[WelshWaterProvider.key] = WelshWaterProvider(hass)
        all_providers[ScottishWaterProvider.key] = ScottishWaterProvider(hass)
        self.providers = {
            key: provider
            for key, provider in all_providers.items()
            if key in enabled_providers
        }
        self._sites_by_provider: dict[str, list[OverflowSite]] = {}
        self._weather_data: dict = {"supplier": None, "error": None}
        self._weather_supplier: str | None = None
        self._weather_updated_at: datetime | None = None
        self._weather_retry_at: datetime | None = None
        self._next_update: dict[str, datetime] = {}
        self._provider_state: dict[str, dict] = {
            key: {
                "available": False,
                "has_data": False,
                "last_success": None,
                "last_attempt": None,
                "error": None,
                "site_count": 0,
            }
            for key in self.providers
        }

    async def _async_update_data(self) -> dict:
        """Refresh due providers concurrently without coupling their failures."""
        now = datetime.now(timezone.utc)
        due_providers = {
            key: provider
            for key, provider in self.providers.items()
            if self._next_update.get(key) is None
            or now >= self._next_update[key]
        }

        for key in due_providers:
            self._provider_state[key]["last_attempt"] = now

        results = await asyncio.gather(
            *(provider.async_fetch_sites() for provider in due_providers.values()),
            return_exceptions=True,
        )

        for (key, provider), result in zip(due_providers.items(), results):
            state = self._provider_state[key]
            if isinstance(result, asyncio.CancelledError):
                raise result
            if isinstance(result, Exception):
                state["available"] = False
                state["has_data"] = key in self._sites_by_provider
                state["error"] = str(result)
                # Retry failed providers at the next coordinator tick.
                self._next_update[key] = now + MIN_UPDATE_INTERVAL
                _LOGGER.warning("Unable to refresh %s: %s", provider.name, result)
                continue

            completed_at = datetime.now(timezone.utc)
            self._sites_by_provider[key] = result
            state["available"] = True
            state["has_data"] = True
            state["last_success"] = completed_at
            state["error"] = None
            state["site_count"] = len(result)
            self._next_update[key] = completed_at + provider.get_update_interval()

        await self._async_update_weather()

        all_sites = [
            site
            for provider_sites in self._sites_by_provider.values()
            for site in provider_sites
        ]
        successful_updates = [
            state["last_success"]
            for state in self._provider_state.values()
            if state["last_success"] is not None
        ]
        last_update = max(successful_updates).isoformat() if successful_updates else None

        return self._build_summary(all_sites, last_update)

    async def _async_update_weather(self) -> None:
        """Refresh weather only for the currently selected supplier, at most every 30 minutes."""
        selector = self.hass.states.get("input_select.water_company")
        supplier = selector.state if selector else None
        if not supplier or supplier in {"unknown", "unavailable", "Select Supplier", "Select a supplier"}:
            self._weather_data = {"supplier": supplier, "error": None}
            self._weather_supplier = supplier
            self._weather_updated_at = None
            self._weather_retry_at = None
            return

        now = datetime.now(timezone.utc)
        supplier_changed = supplier != self._weather_supplier
        weather_expired = (
            self._weather_updated_at is None
            or now - self._weather_updated_at >= timedelta(minutes=30)
        )
        if not supplier_changed and not weather_expired:
            return
        if not supplier_changed and self._weather_retry_at and now < self._weather_retry_at:
            return

        if supplier_changed:
            self._weather_data = {"supplier": supplier, "error": None}
        try:
            self._weather_data = await async_fetch_regional_weather(self.hass, supplier)
            self._weather_supplier = supplier
            self._weather_updated_at = now
            self._weather_retry_at = None
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, KeyError) as err:
            self._weather_data = {
                **self._weather_data,
                "supplier": supplier,
                "error": str(err),
            }
            self._weather_supplier = supplier
            # Weather is independent of overflow data. Back off on errors so
            # an unavailable weather endpoint is not called every two minutes.
            self._weather_updated_at = None
            self._weather_retry_at = now + timedelta(minutes=15)
            _LOGGER.warning("Unable to refresh regional weather for %s: %s", supplier, err)

    def _build_summary(self, sites: list[OverflowSite], last_update: str | None) -> dict:
        """Build national totals and provider diagnostics from cached site data."""
        counts = {
            "total_sites": len(sites),
            "active": sum(site.status == STATUS_ACTIVE for site in sites),
            "recent": sum(site.status == STATUS_RECENT for site in sites),
            "offline": sum(site.status == STATUS_OFFLINE for site in sites),
            "under_investigation": sum(
                site.status == STATUS_UNDER_INVESTIGATION for site in sites
            ),
            "no_data": sum(site.status == STATUS_NO_DATA for site in sites),
            "unknown": sum(site.status not in {
                STATUS_ACTIVE,
                STATUS_RECENT,
                STATUS_OFFLINE,
                STATUS_UNDER_INVESTIGATION,
                STATUS_NO_DATA,
                "inactive",
            } for site in sites),
        }
        return {
            **counts,
            "providers": {
                key: {
                    **state,
                    "last_success": (
                        state["last_success"].isoformat()
                        if state["last_success"] else None
                    ),
                    "last_attempt": (
                        state["last_attempt"].isoformat()
                        if state["last_attempt"] else None
                    ),
                }
                for key, state in self._provider_state.items()
            },
            "last_update": last_update,
            "weather": self._weather_data,
            "sites": sites,
        }
