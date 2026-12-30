"""Config flow for UK Storm Overflow Monitor."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_ENABLED_PROVIDERS,
    CONF_MAP_PROVIDERS,
    DEFAULT_ENABLED_PROVIDERS,
    DOMAIN,
    PROVIDERS,
)


def _provider_selector(default: list[str]) -> selector.SelectSelector:
    """Build a multi-select water company selector."""
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                {"value": provider_id, "label": provider_name}
                for provider_id, provider_name in PROVIDERS.items()
            ],
            multiple=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _provider_schema(enabled: list[str], map_providers: list[str]) -> vol.Schema:
    """Build the provider and map selection schema."""
    return vol.Schema(
        {
            vol.Required(CONF_ENABLED_PROVIDERS, default=enabled): _provider_selector(enabled),
            vol.Required(CONF_MAP_PROVIDERS, default=map_providers): _provider_selector(map_providers),
        }
    )


def _valid_input(user_input: dict) -> str | None:
    """Return a validation error, if any."""
    if not user_input[CONF_ENABLED_PROVIDERS]:
        return "select_at_least_one"
    if not set(user_input[CONF_MAP_PROVIDERS]).issubset(
        set(user_input[CONF_ENABLED_PROVIDERS])
    ):
        return "map_providers_must_be_enabled"
    return None


class StormOverflowConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create one national config entry."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            error = _valid_input(user_input)
            if error:
                return self.async_show_form(
                    step_id="user",
                    data_schema=_provider_schema(
                        list(user_input[CONF_ENABLED_PROVIDERS]),
                        list(user_input[CONF_MAP_PROVIDERS]),
                    ),
                    errors={"base": error},
                )
            return self.async_create_entry(
                title="UK Storm Overflow Monitor",
                data={},
                options=user_input,
            )
        return self.async_show_form(
            step_id="user",
            data_schema=_provider_schema(list(DEFAULT_ENABLED_PROVIDERS), []),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return StormOverflowOptionsFlow(config_entry)


class StormOverflowOptionsFlow(config_entries.OptionsFlow):
    """Configure monitored and map-displayed water companies."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            error = _valid_input(user_input)
            if error:
                return self.async_show_form(
                    step_id="init",
                    data_schema=_provider_schema(
                        list(user_input[CONF_ENABLED_PROVIDERS]),
                        list(user_input[CONF_MAP_PROVIDERS]),
                    ),
                    errors={"base": error},
                )
            return self.async_create_entry(title="", data=user_input)

        current = self.config_entry.options
        enabled = list(current.get(CONF_ENABLED_PROVIDERS, DEFAULT_ENABLED_PROVIDERS))
        map_providers = list(current.get(CONF_MAP_PROVIDERS, []))
        # Migrate the previous all-or-nothing map option conservatively: off
        # remains off; on maps all currently monitored providers.
        if current.get("enable_map_entities", False) and not map_providers:
            map_providers = enabled
        return self.async_show_form(
            step_id="init",
            data_schema=_provider_schema(enabled, map_providers),
        )
