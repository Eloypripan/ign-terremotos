"""Constantes de la integración IGN Terremotos."""

DOMAIN = "ign_terremotos"
FEED_URL = "https://www.ign.es/ign/RssTools/sismologia.xml"

CONF_ZONE_ENTITY = "zone_entity"
CONF_MIN_MAGNITUDE = "min_magnitude"
CONF_SCAN_SECONDS = "scan_seconds"

DEFAULT_ZONE_ENTITY = "zone.zona_de_aviso_de_terremotos"
DEFAULT_MIN_MAGNITUDE = 2.0
DEFAULT_SCAN_SECONDS = 120

EVENT_NEW_EARTHQUAKE = "ign_terremotos_nuevo_evento"
