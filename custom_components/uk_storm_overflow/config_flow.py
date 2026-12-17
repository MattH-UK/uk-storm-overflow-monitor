"""Config flow for UK Storm Overflow Monitor."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback

from .const import CONF_ENABLED_PROVIDERS, DEFAULT_ENABLED_PROVIDERS, DOMAIN, PROVIDERS


class StormOverflowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create one national config entry."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            return self.async_create_entry(
                title="UK Storm Overflow Monitor",
                data={},
                options={CONF_ENABLED_PROVIDERS: user_input[CONF_ENABLED_PROVIDERS]},
            )
        schema = vol.Schema({
            vol.Optional(
                CONF_ENABLED_PROVIDERS, default=list(DEFAULT_ENABLED_PROVIDERS)
            ): vol.All([vol.In(list(PROVIDERS))], vol.Length(min=1))
        })
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return StormOverflowOptionsFlow()


class StormOverflowOptionsFlow(config_entries.OptionsFlow):
    """Configure enabled water companies."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(
                title="", data={CONF_ENABLED_PROVIDERS: user_input[CONF_ENABLED_PROVIDERS]}
            )
        current = self.config_entry.options.get(
            CONF_ENABLED_PROVIDERS, list(DEFAULT_ENABLED_PROVIDERS)
        )
        schema = vol.Schema({
            vol.Optional(CONF_ENABLED_PROVIDERS, default=current): vol.All(
                [vol.In(list(PROVIDERS))], vol.Length(min=1)
            )
        })
        return self.async_show_form(step_id="init", data_schema=schema)
