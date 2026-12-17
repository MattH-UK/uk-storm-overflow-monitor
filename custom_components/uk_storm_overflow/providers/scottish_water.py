"""Scottish Water adapter."""
from __future__ import annotations

from datetime import timedelta

from .base import OverflowProvider


class ScottishWaterProvider(OverflowProvider):
    """Adapter for Scottish Water's near-real-time JSON API."""

    async def async_fetch_sites(self):
        """Implemented in the provider integration stage."""
        raise NotImplementedError

    def get_update_interval(self) -> timedelta:
        return timedelta(minutes=15)
