"""Shared implementation base for English ArcGIS sources."""
from __future__ import annotations

from datetime import timedelta

from .base import OverflowProvider


class ArcGISOverflowProvider(OverflowProvider):
    """Base for the nine English water-company ArcGIS feeds."""

    async def async_fetch_sites(self):
        """Implemented when validated endpoint configuration is added."""
        raise NotImplementedError

    def get_update_interval(self) -> timedelta:
        return timedelta(minutes=15)
