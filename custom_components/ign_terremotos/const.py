"""Constantes de la integración IGN Terremotos."""

DOMAIN = "ign_terremotos"
FEED_URL = "https://www.ign.es/ign/RssTools/sismologia.xml"

CONF_ZONE_ENTITY = "zone_entity"
CONF_MIN_MAGNITUDE = "min_magnitude"
CONF_SCAN_SECONDS = "scan_seconds"

# Avisos (notificaciones + luces). Todo desactivado por defecto:
# sin destinos ni luces elegidos no se avisa a nadie.
CONF_ALERT_MIN_MAGNITUDE = "alert_min_magnitude"
CONF_NOTIFY_TARGETS = "notify_targets"
CONF_TTS_TARGETS = "tts_targets"
CONF_TTS_REPETITIONS = "tts_repetitions"
CONF_PERSISTENT_NOTIFICATION = "persistent_notification"
CONF_LIGHTS = "lights"
CONF_LIGHT_SECONDS = "light_seconds"
CONF_QUIET_ENABLED = "quiet_enabled"
CONF_QUIET_START = "quiet_start"
CONF_QUIET_END = "quiet_end"
CONF_QUIET_BYPASS_MAGNITUDE = "quiet_bypass_magnitude"

DEFAULT_ZONE_ENTITY = "zone.zona_de_aviso_de_terremotos"
DEFAULT_MIN_MAGNITUDE = 2.0
DEFAULT_SCAN_SECONDS = 60

DEFAULT_ALERT_MIN_MAGNITUDE = 2.0
DEFAULT_TTS_REPETITIONS = 2
DEFAULT_LIGHT_SECONDS = 10
DEFAULT_QUIET_START = "23:00:00"
DEFAULT_QUIET_END = "07:00:00"
DEFAULT_QUIET_BYPASS_MAGNITUDE = 5.1

EVENT_NEW_EARTHQUAKE = "ign_terremotos_nuevo_evento"
