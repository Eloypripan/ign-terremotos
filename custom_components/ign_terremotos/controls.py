"""Controles del dispositivo sincronizados con las opciones.

Los ajustes de un solo valor (números e interruptores) viven como
entidades en la sección Controles del dispositivo, además de en
Configurar: cambiarlos guarda en las opciones de la entrada y se
aplica al momento, sin reiniciar Home Assistant. Los destinos
notify/TTS y las luces son multiselección y siguen solo en
Configurar.
"""

from __future__ import annotations

from dataclasses import dataclass

from .const import (
    CONF_ALERT_MIN_MAGNITUDE,
    CONF_ALERT_RADIUS_KM,
    CONF_ALERTS_ENABLED,
    CONF_LIGHT_SECONDS,
    CONF_PERSISTENT_NOTIFICATION,
    CONF_QUIET_ENABLED,
    CONF_TTS_REPETITIONS,
    DEFAULT_ALERT_MIN_MAGNITUDE,
    DEFAULT_ALERT_RADIUS_KM,
    DEFAULT_LIGHT_SECONDS,
    DEFAULT_TTS_REPETITIONS,
    DOMAIN,
)

# Marca en hass.data para que el listener de opciones sepa que el
# cambio viene de un control y no recargue la entrada: el coordinador
# y los avisos leen las opciones en cada uso, así que basta refrescar.
CONTROL_UPDATE_MARKER = "_control_option_updates"


@dataclass(frozen=True)
class NumberControl:
    """Un número de Controles ligado a una opción."""

    key: str  # clave en options
    translation_key: str
    icon: str
    minimum: float
    maximum: float
    step: float
    default: float
    unit: str | None = None
    slider: bool = False
    integer: bool = False


@dataclass(frozen=True)
class SwitchControl:
    """Un interruptor de Controles ligado a una opción."""

    key: str
    translation_key: str
    icon: str
    default: bool = False


NUMBER_CONTROLS = [
    NumberControl(
        key=CONF_ALERT_RADIUS_KM,
        translation_key="radio_aviso",
        icon="mdi:map-marker-radius",
        minimum=5,
        maximum=500,
        step=1,
        default=DEFAULT_ALERT_RADIUS_KM,
        unit="km",
        slider=True,
        integer=True,
    ),
    NumberControl(
        key=CONF_ALERT_MIN_MAGNITUDE,
        translation_key="magnitud_minima_aviso",
        icon="mdi:waveform",
        minimum=0,
        maximum=10,
        step=0.1,
        default=DEFAULT_ALERT_MIN_MAGNITUDE,
    ),
    NumberControl(
        key=CONF_TTS_REPETITIONS,
        translation_key="repeticiones_tts",
        icon="mdi:repeat",
        minimum=1,
        maximum=5,
        step=1,
        default=DEFAULT_TTS_REPETITIONS,
        integer=True,
    ),
    NumberControl(
        key=CONF_LIGHT_SECONDS,
        translation_key="segundos_parpadeo_luces",
        icon="mdi:lightbulb-flash",
        minimum=1,
        maximum=120,
        step=1,
        default=DEFAULT_LIGHT_SECONDS,
        unit="s",
        integer=True,
    ),
]

SWITCH_CONTROLS = [
    # Interruptor general: apagado no avisa nadie, ni la prueba.
    # Encendido sin destinos ni luces sigue sin avisar.
    SwitchControl(
        key=CONF_ALERTS_ENABLED,
        translation_key="avisos",
        icon="mdi:bell-ring",
        default=True,
    ),
    SwitchControl(
        key=CONF_PERSISTENT_NOTIFICATION,
        translation_key="aviso_persistente",
        icon="mdi:bell-badge",
    ),
    SwitchControl(
        key=CONF_QUIET_ENABLED,
        translation_key="horario_silencio",
        icon="mdi:bell-sleep",
    ),
]


def option_value(entry, key, default):
    """Valor actual de una opción (options manda sobre data)."""
    return entry.options.get(key, entry.data.get(key, default))


def updated_options(entry, key, value) -> dict:
    """Opciones completas con un valor cambiado, sin tocar el resto."""
    return {**entry.options, key: value}


def save_option(hass, entry, key, value) -> None:
    """Guarda una opción desde un control, sin recargar la entrada."""
    data = hass.data.setdefault(DOMAIN, {})
    data.setdefault(CONTROL_UPDATE_MARKER, set()).add(entry.entry_id)
    hass.config_entries.async_update_entry(
        entry, options=updated_options(entry, key, value)
    )


def consume_control_update(hass, entry_id: str) -> bool:
    """True si el cambio de opciones venía de un control."""
    data = hass.data.get(DOMAIN, {})
    marker = data.get(CONTROL_UPDATE_MARKER)
    if marker and entry_id in marker:
        marker.discard(entry_id)
        return True
    return False
