"""Coordinator for national and provider-level data."""
from __future__ import annotations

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
        self._next_update: dict[str, datetime] = {}
        self._provider_state: dict[str, dict] = {
            key: {
                "available": False,
                "last_success": None,
                "last_attempt": None,
                "error": None,
                "site_count": 0,
            }
            for key in self.providers
        }

    async def _async_update_data(self) -> dict:
        """Refresh only providers whose source-specific interval has elapsed."""
        now = datetime.now(timezone.utc)

        for key, provider in self.providers.items():
            due = self._next_update.get(key)
            if due is not None and now < due:
                continue

            state = self._provider_state[key]
            state["last_attempt"] = now
            try:
                sites = await provider.async_fetch_sites()
            except Exception as err:  # One source must never stop the others.
                state["available"] = False
                state["error"] = str(err)
                _LOGGER.warning("Unable to refresh %s: %s", provider.name, err)
                # Retry on the next coordinator tick, while retaining last data.
                self._next_update[key] = now + MIN_UPDATE_INTERVAL
                continue

            self._sites_by_provider[key] = sites
            state["available"] = True
            state["last_success"] = now
            state["error"] = None
            state["site_count"] = len(sites)
            self._next_update[key] = now + provider.get_update_interval()

        all_sites = [
            site
            for provider_sites in self._sites_by_provider.values()
            for site in provider_sites
        ]
        return self._build_summary(all_sites, now)

    def _build_summary(self, sites: list[OverflowSite], now: datetime) -> dict:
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
            "last_update": now.isoformat(),
        }
