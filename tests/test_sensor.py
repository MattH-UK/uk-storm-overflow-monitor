"""Tests for national summary and health sensors."""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from custom_components.uk_storm_overflow.const import DOMAIN
from custom_components.uk_storm_overflow.sensor import async_setup_entry


@pytest.mark.asyncio
async def test_sensor_platform_creates_summary_and_health_entities(hass):
    """The platform creates seven summary, four health, and one weather entity."""
    entry = SimpleNamespace(entry_id="test-entry")
    coordinator = MagicMock()
    coordinator.data = {
        "total_sites": 100, "active": 4, "recent": 2, "offline": 3,
        "under_investigation": 1, "no_data": 5, "unknown": 6,
        "last_update": "2026-12-17T10:00:00+00:00",
        "providers": {
            "severn_trent": {"has_data": True, "available": True,
                             "last_success": "2026-12-17T09:50:00+00:00"},
            "welsh_water": {"has_data": True, "available": False,
                            "last_success": "2026-12-17T09:00:00+00:00"},
        },
    }
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entities = []
    await async_setup_entry(hass, entry, entities.extend)

    assert len(entities) == 12
    by_id = {entity.unique_id: entity for entity in entities}
    assert by_id["uk_storm_overflow_total_sites"].native_value == 100
    assert by_id["uk_storm_overflow_active"].native_value == 4
    assert by_id["uk_storm_overflow_recent"].native_value == 2
    assert by_id["uk_storm_overflow_offline"].native_value == 3
    assert by_id["uk_storm_overflow_under_investigation"].native_value == 1
    assert by_id["uk_storm_overflow_no_data"].native_value == 5
    assert by_id["uk_storm_overflow_unknown"].native_value == 6
    assert by_id["uk_storm_overflow_healthy_providers"].native_value == 1
    assert by_id["uk_storm_overflow_unavailable_providers"].native_value == 1
    assert by_id["uk_storm_overflow_oldest_data_age"].native_value > 0
    assert "uk_storm_overflow_regional_weather" in by_id
    assert by_id["uk_storm_overflow_last_national_update"].native_value == datetime(
        2026, 12, 17, 10, 0, tzinfo=timezone.utc
    )


@pytest.mark.asyncio
async def test_all_sensors_unavailable_until_provider_has_data(hass):
    """Health and summary sensors must not imply valid readings before first success."""
    entry = SimpleNamespace(entry_id="test-entry")
    coordinator = MagicMock()
    coordinator.data = {"providers": {"severn_trent": {"has_data": False, "available": False}}}
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entities = []
    await async_setup_entry(hass, entry, entities.extend)
    assert len(entities) == 12
    assert all(entity.available is False for entity in entities)
