"""Tests for the Home Assistant config and options flows."""
from __future__ import annotations

import pytest

from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType

from custom_components.uk_storm_overflow.const import DOMAIN


@pytest.mark.asyncio
async def test_user_flow_shows_provider_and_map_selection(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["data_schema"] is not None


@pytest.mark.asyncio
async def test_user_flow_separates_monitoring_from_map_selection(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            "enabled_providers": ["severn_trent", "anglian_water", "yorkshire_water"],
            "map_providers": ["severn_trent"],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["enabled_providers"] == [
        "severn_trent", "anglian_water", "yorkshire_water"
    ]
    assert result["options"]["map_providers"] == ["severn_trent"]


@pytest.mark.asyncio
async def test_user_can_monitor_without_map_entities(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            "enabled_providers": ["severn_trent", "anglian_water"],
            "map_providers": [],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"]["map_providers"] == []


@pytest.mark.asyncio
async def test_map_providers_must_also_be_monitored(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            "enabled_providers": ["severn_trent"],
            "map_providers": ["anglian_water"],
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"] == "map_providers_must_be_enabled"


@pytest.mark.asyncio
async def test_user_flow_requires_at_least_one_provider(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={"enabled_providers": [], "map_providers": []},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"]["base"] == "select_at_least_one"


@pytest.mark.asyncio
async def test_user_flow_prevents_duplicate_entries(hass):
    first = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    await hass.config_entries.flow.async_configure(
        first["flow_id"],
        user_input={"enabled_providers": ["severn_trent"], "map_providers": []},
    )
    second = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert second["type"] is FlowResultType.ABORT
    assert second["reason"] == "already_configured"
