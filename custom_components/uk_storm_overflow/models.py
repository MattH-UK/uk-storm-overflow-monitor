"""Provider-neutral data models."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class OverflowSite:
    """Normalised site record; provider-specific values remain in extra."""

    site_id: str
    provider: str
    status: str
    status_raw: str | int | None = None
    name: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    status_updated_at: datetime | None = None
    last_updated: datetime | None = None
    receiving_water: str | None = None
    current_event_start: datetime | None = None
    current_event_end: datetime | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ProviderUpdate:
    """Result from one provider refresh."""

    provider_key: str
    sites: list[OverflowSite]
    fetched_at: datetime
