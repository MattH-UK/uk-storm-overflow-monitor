"""Provider-neutral data models."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class OverflowSite:
    """Normalised site record; provider-specific values remain in extra.

    Event timestamps describe the latest event reported by the provider. They
    are not assumed to represent an active discharge unless the source status
    independently indicates that.
    """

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
    latest_event_start: datetime | None = None
    latest_event_end: datetime | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ProviderUpdate:
    """Result from one provider refresh."""

    provider_key: str
    sites: list[OverflowSite]
    fetched_at: datetime
