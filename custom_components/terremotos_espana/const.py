"""Constantes de la integración Terremotos España."""

DOMAIN = "terremotos_espana"
FEED_URL = "https://www.ign.es/ign/RssTools/sismologia.xml"
EMSC_URL = "https://www.seismicportal.eu/fdsnws/event/1/query"
USGS_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"

# Fuentes en tiempo real, elegibles; por defecto las tres.
SOURCE_IGN = "ign"
SOURCE_EMSC = "emsc"
SOURCE_USGS = "usgs"
ALL_SOURCES = [SOURCE_IGN, SOURCE_EMSC, SOURCE_USGS]
CONF_SOURCES = "sources"
DEFAULT_SOURCES = list(ALL_SOURCES)
# EMSC/USGS se consultan alrededor de la zona (mínimo este radio, en km,
# para que el mapa tenga contexto) y en esta ventana reciente (segundos).
QUERY_MIN_RADIUS_KM = 300
QUERY_WINDOW_SECONDS = 10 * 24 * 3600

CONF_ZONE_ENTITY = "zone_entity"
# Radio de aviso en km: manda sobre el radio de la zona HA (que no se
# toca) para eventos en zona y avisos. Sin configurar, se usa el de la zona.
CONF_ALERT_RADIUS_KM = "alert_radius_km"
CONF_MIN_MAGNITUDE = "min_magnitude"
CONF_SCAN_SECONDS = "scan_seconds"

# Avisos (notificaciones + luces). Todo desactivado por defecto:
# sin destinos ni luces elegidos no se avisa a nadie.
CONF_ALERTS_ENABLED = "alerts_enabled"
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
DEFAULT_ALERT_RADIUS_KM = 80
DEFAULT_MIN_MAGNITUDE = 2.0
DEFAULT_SCAN_SECONDS = 60

DEFAULT_ALERT_MIN_MAGNITUDE = 2.0
DEFAULT_TTS_REPETITIONS = 2
DEFAULT_LIGHT_SECONDS = 10
DEFAULT_QUIET_START = "23:00:00"
DEFAULT_QUIET_END = "07:00:00"
DEFAULT_QUIET_BYPASS_MAGNITUDE = 5.1

EVENT_NEW_EARTHQUAKE = "terremotos_espana_nuevo_evento"
