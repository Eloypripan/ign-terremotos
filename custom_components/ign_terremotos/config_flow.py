"""Flujo de configuración de IGN Terremotos."""

from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_MIN_MAGNITUDE,
    CONF_SCAN_MINUTES,
    CONF_SCAN_SECONDS,
    CONF_ZONE_ENTITY,
    DEFAULT_MIN_MAGNITUDE,
    DEFAULT_SCAN_SECONDS,
    DEFAULT_ZONE_ENTITY,
    DOMAIN,
)


def _schema(defaults: dict) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_ZONE_ENTITY,
                default=defaults.get(CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="zone")
            ),
            vol.Required(
                CONF_MIN_MAGNITUDE,
                default=defaults.get(CONF_MIN_MAGNITUDE, DEFAULT_MIN_MAGNITUDE),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=10, step=0.1, mode=selector.NumberSelectorMode.BOX
                )
            ),
            vol.Required(
                CONF_SCAN_MINUTES,
    CONF_SCAN_SECONDS,
                default=defaults.get(CONF_SCAN_MINUTES,
    CONF_SCAN_SECONDS, DEFAULT_SCAN_MINUTES),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1, max=60, step=1, mode=selector.NumberSelectorMode.BOX
                )
            ),
        }
    )


class IgnTerremotosConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configuración desde la interfaz."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            return self.async_create_entry(title="IGN Terremotos", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return IgnTerremotosOptionsFlow(config_entry)


class IgnTerremotosOptionsFlow(config_entries.OptionsFlow):
    """Opciones: zona, magnitud mínima e intervalo."""

    def __init__(self, config_entry) -> None:
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        defaults = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(defaults))
