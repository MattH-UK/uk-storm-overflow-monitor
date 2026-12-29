"""Config flow for UK Storm Overflow Monitor."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_ENABLE_MAP_ENTITIES,
    CONF_ENABLED_PROVIDERS,
    DEFAULT_ENABLE_MAP_ENTITIES,
    DEFAULT_ENABLED_PROVIDERS,
    DOMAIN,
    PROVIDERS,
)


def _provider_schema(default: list[str], enable_map_entities: bool) -> vol.Schema:
    """Build a Home Assistant-serialisable integration options selector."""
    return vol.Schema(
        {
            vol.Required(CONF_ENABLED_PROVIDERS, default=default): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {"value": provider_id, "label": provider_name}
                        for provider_id, provider_name in PROVIDERS.items()
                    ],
                    multiple=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_ENABLE_MAP_ENTITIES, default=enable_map_entities
            ): selector.BooleanSelector(),
        }
    )


class StormOverflowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create one national config entry."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            if not user_input[CONF_ENABLED_PROVIDERS]:
                return self.async_show_form(
                    step_id="user",
                    data_schema=_provider_schema(
                        list(DEFAULT_ENABLED_PROVIDERS),
                        user_input[CONF_ENABLE_MAP_ENTITIES],
                    ),
                    errors={"base": "select_at_least_one"},
                )
            return self.async_create_entry(
                title="UK Storm Overflow Monitor",
                data={},
                options={
                    CONF_ENABLED_PROVIDERS: user_input[CONF_ENABLED_PROVIDERS],
                    CONF_ENABLE_MAP_ENTITIES: user_input[CONF_ENABLE_MAP_ENTITIES],
                },
            )
        return self.async_show_form(
            step_id="user",
            data_schema=_provider_schema(
                list(DEFAULT_ENABLED_PROVIDERS), DEFAULT_ENABLE_MAP_ENTITIES
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return StormOverflowOptionsFlow(config_entry)


class StormOverflowOptionsFlow(config_entries.OptionsFlow):
    """Configure enabled water companies and optional map entities."""

    def __init__(self, config_entry):
        """Store the config entry being configured."""
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            if not user_input[CONF_ENABLED_PROVIDERS]:
                return self.async_show_form(
                    step_id="init",
                    data_schema=_provider_schema(
                        self.config_entry.options.get(
                            CONF_ENABLED_PROVIDERS, list(DEFAULT_ENABLED_PROVIDERS)
                        ),
                        user_input[CONF_ENABLE_MAP_ENTITIES],
                    ),
                    errors={"base": "select_at_least_one"},
                )
            return self.async_create_entry(title="", data=user_input)
        current = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=_provider_schema(
                current.get(CONF_ENABLED_PROVIDERS, list(DEFAULT_ENABLED_PROVIDERS)),
                current.get(CONF_ENABLE_MAP_ENTITIES, DEFAULT_ENABLE_MAP_ENTITIES),
            ),
        )
