"""Tests for the Home Assistant config and options flows."""
from __future__ import annotations

import pytest

from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType

from custom_components.uk_storm_overflow.const import DOMAIN


@pytest.mark.asyncio
async def test_user_flow_shows_provider_selection(hass):
    """The initial flow should offer the configured provider list."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["data_schema"] is not None


@pytest.mark.asyncio
async def test_user_flow_creates_one_national_entry(hass):
    """A user can create a national entry with selected providers."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={"enabled_providers": ["severn_trent", "anglian_water"]},
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "UK Storm Overflow Monitor"
    assert result["data"] == {}
    assert result["options"]["enabled_providers"] == [
        "severn_trent",
        "anglian_water",
    ]


@pytest.mark.asyncio
async def test_user_flow_prevents_duplicate_entries(hass):
    """Only one national config entry is allowed."""
    first = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    await hass.config_entries.flow.async_configure(
        first["flow_id"],
        user_input={"enabled_providers": ["severn_trent"]},
    )

    second = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    assert second["type"] is FlowResultType.ABORT
    assert second["reason"] == "already_configured"
