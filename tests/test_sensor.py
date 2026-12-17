"""Tests for national summary sensors."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from homeassistant.config_entries import ConfigEntry

from custom_components.uk_storm_overflow.const import DOMAIN
from custom_components.uk_storm_overflow.sensor import async_setup_entry


@pytest.mark.asyncio
async def test_sensor_platform_creates_all_summary_entities(hass):
    """The platform creates the seven national summary sensors."""
    entry = ConfigEntry(
        version=1,
        domain=DOMAIN,
        title="UK Storm Overflow Monitor",
        data={},
        options={},
        entry_id="test-entry",
        source="user",
        unique_id=None,
    )
    coordinator = MagicMock()
    coordinator.data = {
        "total_sites": 100,
        "active": 4,
        "recent": 2,
        "offline": 3,
        "under_investigation": 1,
        "no_data": 5,
        "unknown": 6,
        "last_update": "2026-12-17T10:00:00+00:00",
        "providers": {"severn_trent": {"has_data": True, "available": True}},
    }
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entities = []

    await async_setup_entry(hass, entry, entities.extend)

    assert len(entities) == 7
    by_unique_id = {entity.unique_id: entity for entity in entities}
    assert by_unique_id["uk_storm_overflow_total_sites"].native_value == 100
    assert by_unique_id["uk_storm_overflow_active"].native_value == 4
    assert by_unique_id["uk_storm_overflow_recent"].native_value == 2
    assert by_unique_id["uk_storm_overflow_offline"].native_value == 3
    assert (
        by_unique_id["uk_storm_overflow_under_investigation"].native_value == 1
    )
    assert by_unique_id["uk_storm_overflow_no_data"].native_value == 5
    assert by_unique_id["uk_storm_overflow_unknown"].native_value == 6


@pytest.mark.asyncio
async def test_summary_sensors_unavailable_until_provider_has_data(hass):
    """Zero counts must not look like confirmed data before a first success."""
    entry = ConfigEntry(
        version=1,
        domain=DOMAIN,
        title="UK Storm Overflow Monitor",
        data={},
        options={},
        entry_id="test-entry",
        source="user",
        unique_id=None,
    )
    coordinator = MagicMock()
    coordinator.data = {
        "providers": {"severn_trent": {"has_data": False, "available": False}}
    }
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entities = []

    await async_setup_entry(hass, entry, entities.extend)

    assert entities
    assert all(entity.available is False for entity in entities)
