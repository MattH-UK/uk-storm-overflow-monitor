"""Tests for provider scheduling and failure isolation in the coordinator."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from custom_components.uk_storm_overflow.const import STATUS_ACTIVE
from custom_components.uk_storm_overflow.coordinator import StormOverflowCoordinator
from custom_components.uk_storm_overflow.models import OverflowSite


class FakeProvider:
    """Small provider stub for coordinator tests."""

    def __init__(self, sites=None, error=None, interval=timedelta(minutes=10)):
        self.sites = sites or []
        self.error = error
        self.interval = interval
        self.name = "Test provider"
        self.calls = 0

    async def async_fetch_sites(self):
        self.calls += 1
        if self.error:
            raise self.error
        return self.sites

    def get_update_interval(self):
        return self.interval


def make_site(site_id="test:1"):
    return OverflowSite(
        site_id=site_id,
        provider="Test provider",
        status=STATUS_ACTIVE,
    )


@pytest.mark.asyncio
async def test_successful_provider_refresh_updates_summary(hass):
    coordinator = StormOverflowCoordinator(hass, ())
    provider = FakeProvider([make_site()])
    coordinator.providers = {"test": provider}
    coordinator._provider_state = {
        "test": {
            "available": False,
            "has_data": False,
            "last_success": None,
            "last_attempt": None,
            "error": None,
            "site_count": 0,
        }
    }

    result = await coordinator._async_update_data()

    assert provider.calls == 1
    assert result["total_sites"] == 1
    assert result["active"] == 1
    assert result["providers"]["test"]["available"] is True
    assert result["providers"]["test"]["has_data"] is True
    assert result["providers"]["test"]["site_count"] == 1
    assert result["providers"]["test"]["last_success"] is not None


@pytest.mark.asyncio
async def test_provider_failure_does_not_remove_last_successful_data(hass):
    coordinator = StormOverflowCoordinator(hass, ())
    cached_site = make_site()
    provider = FakeProvider(error=RuntimeError("temporary API failure"))
    coordinator.providers = {"test": provider}
    coordinator._sites_by_provider = {"test": [cached_site]}
    coordinator._provider_state = {
        "test": {
            "available": True,
            "has_data": True,
            "last_success": datetime.now(timezone.utc) - timedelta(minutes=5),
            "last_attempt": None,
            "error": None,
            "site_count": 1,
        }
    }

    result = await coordinator._async_update_data()

    assert result["total_sites"] == 1
    assert result["active"] == 1
    assert result["providers"]["test"]["available"] is False
    assert result["providers"]["test"]["has_data"] is True
    assert result["providers"]["test"]["site_count"] == 1
    assert result["providers"]["test"]["error"] == "temporary API failure"


@pytest.mark.asyncio
async def test_one_provider_failure_does_not_block_another(hass):
    coordinator = StormOverflowCoordinator(hass, ())
    good = FakeProvider([make_site("good:1")])
    bad = FakeProvider(error=RuntimeError("provider unavailable"))
    coordinator.providers = {"good": good, "bad": bad}
    coordinator._provider_state = {
        key: {
            "available": False,
            "has_data": False,
            "last_success": None,
            "last_attempt": None,
            "error": None,
            "site_count": 0,
        }
        for key in coordinator.providers
    }

    result = await coordinator._async_update_data()

    assert result["total_sites"] == 1
    assert result["providers"]["good"]["available"] is True
    assert result["providers"]["bad"]["available"] is False
    assert result["providers"]["bad"]["error"] == "provider unavailable"


@pytest.mark.asyncio
async def test_provider_is_not_refetched_before_its_interval(hass):
    coordinator = StormOverflowCoordinator(hass, ())
    provider = FakeProvider([make_site()])
    coordinator.providers = {"test": provider}
    coordinator._provider_state = {
        "test": {
            "available": True,
            "has_data": True,
            "last_success": datetime.now(timezone.utc),
            "last_attempt": None,
            "error": None,
            "site_count": 1,
        }
    }
    coordinator._sites_by_provider = {"test": [make_site()]}
    coordinator._next_update = {
        "test": datetime.now(timezone.utc) + timedelta(minutes=10)
    }

    result = await coordinator._async_update_data()

    assert provider.calls == 0
    assert result["total_sites"] == 1


@pytest.mark.asyncio
async def test_all_provider_failures_do_not_report_available_zero_counts(hass):
    coordinator = StormOverflowCoordinator(hass, ())
    coordinator.providers = {"test": FakeProvider(error=RuntimeError("offline"))}
    coordinator._provider_state = {
        "test": {
            "available": False,
            "has_data": False,
            "last_success": None,
            "last_attempt": None,
            "error": None,
            "site_count": 0,
        }
    }

    result = await coordinator._async_update_data()

    assert result["total_sites"] == 0
    assert result["providers"]["test"]["has_data"] is False
    assert result["providers"]["test"]["available"] is False


@pytest.mark.asyncio
async def test_unknown_statuses_are_counted(hass):
    coordinator = StormOverflowCoordinator(hass, ())
    known = make_site("test:known")
    unknown = make_site("test:unknown")
    unknown.status = "unknown"
    coordinator.providers = {"test": FakeProvider([known, unknown])}
    coordinator._provider_state = {
        "test": {
            "available": False,
            "has_data": False,
            "last_success": None,
            "last_attempt": None,
            "error": None,
            "site_count": 0,
        }
    }

    result = await coordinator._async_update_data()

    assert result["total_sites"] == 2
    assert result["unknown"] == 1
