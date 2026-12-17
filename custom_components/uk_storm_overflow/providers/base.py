"""Common provider contract."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import timedelta

from ..models import OverflowSite


class OverflowProvider(ABC):
    """Interface implemented by every source adapter."""

    key: str
    name: str

    @abstractmethod
    async def async_fetch_sites(self) -> list[OverflowSite]:
        """Fetch and normalise this provider's site records."""

    @abstractmethod
    def get_update_interval(self) -> timedelta:
        """Return a refresh interval grounded in source cadence."""
