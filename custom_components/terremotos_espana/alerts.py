"""Envío de avisos: notificaciones, TTS por dispositivo y luces.

Sin pausa entre avisos: cada evento nuevo en zona avisa (réplicas
incluidas). Solo las secuencias de luces se serializan entre sí para
que la restauración de estado de una no pise el parpadeo de otra.
"""

from __future__ import annotations

import asyncio
import logging
import uuid

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .alert_logic import (
    build_texts,
    color_for_magnitude,
    normalize_targets,
    parse_time,
    should_alert,
)
from .api import Earthquake
from .const import (
    CONF_ALERT_MIN_MAGNITUDE,
    CONF_ALERTS_ENABLED,
    CONF_LIGHT_SECONDS,
    CONF_LIGHTS,
    CONF_NOTIFY_TARGETS,
    CONF_PERSISTENT_NOTIFICATION,
    CONF_QUIET_BYPASS_MAGNITUDE,
    CONF_QUIET_ENABLED,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_TTS_REPETITIONS,
    CONF_TTS_TARGETS,
    DEFAULT_ALERT_MIN_MAGNITUDE,
    DEFAULT_LIGHT_SECONDS,
    DEFAULT_QUIET_BYPASS_MAGNITUDE,
    DEFAULT_TTS_REPETITIONS,
)

_LOGGER = logging.getLogger(__name__)

# Segundos entre repeticiones del TTS, para que no se solapen al hablar.
TTS_REPEAT_SECONDS = 5


class AlertManager:
    """Lee las opciones de aviso y ejecuta notificaciones y luces."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._light_lock = asyncio.Lock()

    def _opt(self, key, default):
        return self.entry.options.get(key, self.entry.data.get(key, default))

    @property
    def notify_targets(self) -> list[str]:
        return normalize_targets(self._opt(CONF_NOTIFY_TARGETS, []))

    @property
    def tts_targets(self) -> list[str]:
        # Solo subconjunto de los destinos de notificación.
        targets = self.notify_targets
        return [t for t in normalize_targets(self._opt(CONF_TTS_TARGETS, [])) if t in targets]

    @property
    def lights(self) -> list[str]:
        return list(self._opt(CONF_LIGHTS, []) or [])

    @property
    def enabled(self) -> bool:
        """Interruptor general de avisos (Controles)."""
        return bool(self._opt(CONF_ALERTS_ENABLED, True))

    @property
    def configured(self) -> bool:
        # Sin destinos ni luces sigue sin avisar, aunque esté encendido.
        return self.enabled and bool(
            self.notify_targets
            or self.lights
            or self._opt(CONF_PERSISTENT_NOTIFICATION, False)
        )

    async def async_alert(
        self, event: Earthquake, distance_km: float | None, *, test: bool = False
    ) -> None:
        """Avisa de un evento nuevo. La prueba salta silencio y magnitud."""
        if not self.configured:
            if test:
                _LOGGER.warning(
                    "Prueba de aviso sin destinos: elige dispositivos/grupos "
                    "notify o luces en Configurar"
                )
            return
        if not test and not should_alert(
            event.magnitude,
            # Magnitud mínima PARA AVISAR, separada de la de pintar.
            alert_min_magnitude=float(
                self._opt(CONF_ALERT_MIN_MAGNITUDE, DEFAULT_ALERT_MIN_MAGNITUDE)
            ),
            now=dt_util.now().time(),
            quiet_enabled=bool(self._opt(CONF_QUIET_ENABLED, False)),
            quiet_start=parse_time(self._opt(CONF_QUIET_START, None)),
            quiet_end=parse_time(self._opt(CONF_QUIET_END, None)),
            quiet_bypass_magnitude=float(
                self._opt(CONF_QUIET_BYPASS_MAGNITUDE, DEFAULT_QUIET_BYPASS_MAGNITUDE)
            ),
        ):
            _LOGGER.debug("Evento %s sin aviso (magnitud/silencio)", event.event_id)
            return

        texts = build_texts(event.magnitude, event.place, distance_km, test=test)
        tasks = []
        if self.notify_targets:
            tasks.append(self._async_notify(texts))
        if self._opt(CONF_PERSISTENT_NOTIFICATION, False):
            tasks.append(
                self.hass.services.async_call(
                    "persistent_notification",
                    "create",
                    {
                        "title": texts["title"],
                        "message": texts["message"],
                        "notification_id": f"terremotos_espana_{event.event_id}",
                    },
                )
            )
        if self.lights:
            tasks.append(self._async_flash_lights(event.magnitude))
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _async_notify(self, texts: dict[str, str]) -> None:
        tts = set(self.tts_targets)
        repetitions = max(1, int(self._opt(CONF_TTS_REPETITIONS, DEFAULT_TTS_REPETITIONS)))
        for target in self.notify_targets:
            try:
                await self.hass.services.async_call(
                    "notify",
                    target,
                    {
                        "title": texts["title"],
                        "message": texts["message"],
                    },
                )
            except Exception:  # noqa: BLE001 - un destino mal no frena al resto
                _LOGGER.exception("No se pudo notificar a notify.%s", target)
                continue
            if target not in tts:
                continue
            # Notificación + TTS: payload de la app companion. En un grupo
            # notify se reenvía a sus miembros; úsalo solo si son móviles.
            for index in range(repetitions):
                if index:
                    await asyncio.sleep(TTS_REPEAT_SECONDS)
                try:
                    await self.hass.services.async_call(
                        "notify",
                        target,
                        {
                            "message": "TTS",
                            "data": {
                                "tts_text": texts["tts_text"],
                                "media_stream": "alarm_stream",
                            },
                        },
                    )
                except Exception:  # noqa: BLE001
                    _LOGGER.exception("No se pudo enviar TTS a notify.%s", target)
                    break

    async def _async_flash_lights(self, magnitude: float) -> None:
        lights = [
            entity_id
            for entity_id in self.lights
            if self.hass.states.get(entity_id) is not None
        ]
        if not lights:
            return
        seconds = max(1, int(self._opt(CONF_LIGHT_SECONDS, DEFAULT_LIGHT_SECONDS)))
        color = color_for_magnitude(magnitude)
        async with self._light_lock:
            scene_id = f"terremotos_espana_{uuid.uuid4().hex[:8]}"
            try:
                await self.hass.services.async_call(
                    "scene",
                    "create",
                    {"scene_id": scene_id, "snapshot_entities": lights},
                )
            except Exception:  # noqa: BLE001
                _LOGGER.exception("No se pudo guardar el estado de las luces")
                scene_id = None
            try:
                elapsed = 0.0
                while elapsed < seconds:
                    await self._async_lights_on(lights, color)
                    await asyncio.sleep(0.7)
                    await self.hass.services.async_call(
                        "light", "turn_off", {"entity_id": lights}
                    )
                    await asyncio.sleep(0.3)
                    elapsed += 1.0
            finally:
                if scene_id:
                    await self.hass.services.async_call(
                        "scene", "turn_on", {"entity_id": f"scene.{scene_id}"}
                    )
                    await self.hass.services.async_call(
                        "scene", "delete", {"entity_id": f"scene.{scene_id}"}
                    )

    async def _async_lights_on(self, lights: list[str], color) -> None:
        for entity_id in lights:
            state = self.hass.states.get(entity_id)
            modes = (state.attributes.get("supported_color_modes") or []) if state else []
            data: dict = {"entity_id": entity_id, "brightness": 255}
            if {"rgb", "rgbw", "rgbww", "hs", "xy"} & set(modes):
                data["rgb_color"] = list(color)
            await self.hass.services.async_call("light", "turn_on", data)
