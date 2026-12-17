"""Dŵr Cymru Welsh Water adapter."""
from __future__ import annotations

from datetime import timedelta

from .base import OverflowProvider


class WelshWaterProvider(OverflowProvider):
    """Adapter for Welsh Water's separate schema and status vocabulary."""

    async def async_fetch_sites(self):
        """Implemented in the provider integration stage."""
        raise NotImplementedError

    def get_update_interval(self) -> timedelta:
        return timedelta(minutes=10)
