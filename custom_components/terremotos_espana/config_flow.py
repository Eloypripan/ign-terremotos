"""Flujo de configuración de Terremotos España."""

from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import (
    CONF_ALERT_MIN_MAGNITUDE,
    CONF_ALERTS_ENABLED,
    CONF_ALERT_RADIUS_KM,
    CONF_LIGHT_SECONDS,
    CONF_LIGHTS,
    CONF_MIN_MAGNITUDE,
    CONF_NOTIFY_TARGETS,
    CONF_PERSISTENT_NOTIFICATION,
    CONF_QUIET_BYPASS_MAGNITUDE,
    CONF_QUIET_ENABLED,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_SCAN_SECONDS,
    CONF_SOURCES,
    DEFAULT_SOURCES,
    CONF_TTS_REPETITIONS,
    CONF_TTS_TARGETS,
    CONF_ZONE_ENTITY,
    DEFAULT_ALERT_MIN_MAGNITUDE,
    DEFAULT_ALERT_RADIUS_KM,
    DEFAULT_LIGHT_SECONDS,
    DEFAULT_MIN_MAGNITUDE,
    DEFAULT_QUIET_BYPASS_MAGNITUDE,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DEFAULT_SCAN_SECONDS,
    DEFAULT_TTS_REPETITIONS,
    DEFAULT_ZONE_ENTITY,
    DOMAIN,
)
from .zone_radius import async_set_zone_radius, zone_radius_km


def _as_list(value) -> list:
    """Defaults de multiselección siempre list (JSON), nunca set/tuple."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (set, frozenset)):
        return sorted(value)
    return list(value)


def _number(minimum, maximum, step, slider=False, unit=None):
    config = selector.NumberSelectorConfig(
        min=minimum,
        max=maximum,
        step=step,
        mode=(
            selector.NumberSelectorMode.SLIDER
            if slider
            else selector.NumberSelectorMode.BOX
        ),
    )
    # Sin unidad hay que omitir la clave: unit_of_measurement=None no
    # pasa el CONFIG_SCHEMA del selector (espera str) y HA responde
    # 400 Bad Request al serializar el formulario de Configurar.
    if unit is not None:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


def _zone_radius_km(hass, defaults) -> float:
    """Radio actual de la zona elegida, para el valor por defecto."""
    if hass is not None:
        zone = defaults.get(CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY)
        state = hass.states.get(zone)
        if state is not None:
            try:
                return round(float(state.attributes["radius"]) / 1000)
            except (KeyError, TypeError, ValueError):
                pass
    return DEFAULT_ALERT_RADIUS_KM


def _base_schema(defaults: dict, hass=None) -> dict:
    return {
        vol.Required(
            CONF_ZONE_ENTITY,
            default=defaults.get(CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY),
        ): selector.EntitySelector(selector.EntitySelectorConfig(domain="zone")),
        vol.Required(
            CONF_ALERT_RADIUS_KM,
            default=defaults.get(
                CONF_ALERT_RADIUS_KM, _zone_radius_km(hass, defaults)
            ),
        ): _number(5, 500, 1, slider=True, unit="km"),
        vol.Required(
            CONF_MIN_MAGNITUDE,
            default=defaults.get(CONF_MIN_MAGNITUDE, DEFAULT_MIN_MAGNITUDE),
        ): _number(0, 10, 0.1),
        vol.Required(
            CONF_SOURCES,
            default=_as_list(defaults.get(CONF_SOURCES, DEFAULT_SOURCES)),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value="ign", label="IGN (España)"),
                    selector.SelectOptionDict(
                        value="emsc", label="EMSC SeismicPortal (tiempo real)"
                    ),
                    selector.SelectOptionDict(value="usgs", label="USGS (tiempo real)"),
                ],
                multiple=True,
                mode=selector.SelectSelectorMode.LIST,
            )
        ),
        vol.Required(
            CONF_SCAN_SECONDS,
            default=defaults.get(CONF_SCAN_SECONDS, DEFAULT_SCAN_SECONDS),
        ): _number(30, 3600, 1),
    }


def _notify_selector(hass: HomeAssistant | None):
    """Servicios notify.* existentes (dispositivos y grupos), multiselección."""
    options = []
    if hass is not None:
        options = sorted(hass.services.async_services().get("notify", {}))
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=options,
            multiple=True,
            custom_value=True,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _options_schema(hass: HomeAssistant | None, defaults: dict) -> vol.Schema:
    schema = _base_schema(defaults, hass)
    schema.update(
        {
            # Avisos: sin destinos ni luces, desactivado.
            vol.Required(
                CONF_ALERTS_ENABLED,
                default=defaults.get(CONF_ALERTS_ENABLED, True),
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_NOTIFY_TARGETS, default=_as_list(defaults.get(CONF_NOTIFY_TARGETS, []))
            ): _notify_selector(hass),
            vol.Optional(
                CONF_TTS_TARGETS, default=_as_list(defaults.get(CONF_TTS_TARGETS, []))
            ): _notify_selector(hass),
            vol.Required(
                CONF_TTS_REPETITIONS,
                default=defaults.get(CONF_TTS_REPETITIONS, DEFAULT_TTS_REPETITIONS),
            ): _number(1, 5, 1),
            vol.Required(
                CONF_ALERT_MIN_MAGNITUDE,
                default=defaults.get(
                    CONF_ALERT_MIN_MAGNITUDE, DEFAULT_ALERT_MIN_MAGNITUDE
                ),
            ): _number(0, 10, 0.1),
            vol.Required(
                CONF_PERSISTENT_NOTIFICATION,
                default=defaults.get(CONF_PERSISTENT_NOTIFICATION, False),
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_LIGHTS, default=_as_list(defaults.get(CONF_LIGHTS, []))
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="light", multiple=True)
            ),
            vol.Required(
                CONF_LIGHT_SECONDS,
                default=defaults.get(CONF_LIGHT_SECONDS, DEFAULT_LIGHT_SECONDS),
            ): _number(1, 120, 1),
            # Silencio opcional, desactivado por defecto.
            vol.Required(
                CONF_QUIET_ENABLED, default=defaults.get(CONF_QUIET_ENABLED, False)
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_QUIET_START, default=defaults.get(CONF_QUIET_START, DEFAULT_QUIET_START)
            ): selector.TimeSelector(),
            vol.Required(
                CONF_QUIET_END, default=defaults.get(CONF_QUIET_END, DEFAULT_QUIET_END)
            ): selector.TimeSelector(),
            vol.Required(
                CONF_QUIET_BYPASS_MAGNITUDE,
                default=defaults.get(
                    CONF_QUIET_BYPASS_MAGNITUDE, DEFAULT_QUIET_BYPASS_MAGNITUDE
                ),
            ): _number(0, 10, 0.1),
        }
    )
    return vol.Schema(schema)


class TerremotosEspanaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configuración desde la interfaz."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            await _async_apply_zone_radius(self.hass, None, user_input)
            return self.async_create_entry(
                title="Terremotos España", data=user_input
            )
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema(_base_schema({}, self.hass))
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TerremotosEspanaOptionsFlow()


class TerremotosEspanaOptionsFlow(config_entries.OptionsFlow):
    """Opciones: zona, magnitud, intervalo y avisos (notify/TTS/luces)."""

    async def async_step_init(self, user_input=None):
        defaults = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            # Las dos magnitudes van separadas, tal cual se enviaron.
            await _async_apply_zone_radius(
                self.hass, self.config_entry, user_input, defaults
            )
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init", data_schema=_options_schema(self.hass, defaults)
        )


async def _async_apply_zone_radius(hass, entry, user_input, defaults=None):
    """Radio de Configurar -> radio real de la zona elegida.

    Si se cambió de zona, no se redimensiona la nueva: se adopta
    su radio en el formulario guardado.
    """
    zone = user_input.get(CONF_ZONE_ENTITY, DEFAULT_ZONE_ENTITY)
    old_zone = (defaults or {}).get(CONF_ZONE_ENTITY)
    if old_zone and zone != old_zone:
        radius = zone_radius_km(hass, zone)
        if radius is not None:
            user_input[CONF_ALERT_RADIUS_KM] = int(round(radius))
        return
    radius = user_input.get(CONF_ALERT_RADIUS_KM)
    if radius is None:
        return
    # En el alta aún no hay entrada: objeto mínimo para la guarda
    # anti-eco (sin entrada no hay listener que reciba el eco).
    if entry is None:
        import types

        entry = types.SimpleNamespace(entry_id="config_flow")
    await async_set_zone_radius(hass, entry, zone, radius)
