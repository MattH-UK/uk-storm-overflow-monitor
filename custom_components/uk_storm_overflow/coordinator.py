"""Coordinator for national and provider-level data."""
from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class StormOverflowCoordinator(DataUpdateCoordinator[dict]):
    """Coordinate refreshes; API clients are added in the next stage."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(minutes=15),
        )

    async def _async_update_data(self) -> dict:
        """Return an empty aggregate until providers are wired in."""
        return {
            "providers": {},
            "total_sites": 0,
            "active": 0,
            "recent": 0,
            "offline": 0,
            "under_investigation": 0,
            "no_data": 0,
            "last_update": None,
        }
