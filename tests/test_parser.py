import importlib.util
import pathlib
import sys
import types

# api.py importa aiohttp y .const; para probar el parser sin Home Assistant
# cargamos el módulo con dependencias mínimas simuladas.
sys.modules.setdefault("aiohttp", types.ModuleType("aiohttp"))
package = types.ModuleType("terremotos_espana")
package.__path__ = []
sys.modules["terremotos_espana"] = package
const = types.ModuleType("terremotos_espana.const")
const.FEED_URL = "https://example.invalid/feed.xml"
const.EMSC_URL = "https://example.invalid/emsc"
const.USGS_URL = "https://example.invalid/usgs"
const.QUERY_WINDOW_SECONDS = 864000
sys.modules["terremotos_espana.const"] = const

path = pathlib.Path(__file__).parents[1] / "custom_components/terremotos_espana/api.py"
spec = importlib.util.spec_from_file_location("terremotos_espana.api", path)
api = importlib.util.module_from_spec(spec)
sys.modules["terremotos_espana.api"] = api
spec.loader.exec_module(api)

SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<rss xmlns:georss="http://www.georss.org/georss"><channel>
<item>
<title>-Info.terremoto: 22/12/2026 16:32:36</title>
<link>http://www.ign.es/web/ign/portal/sis-catalogo-terremotos/-/catalogo-terremotos/detailTerremoto?evid=es2026yzzyw</link>
<description>Se ha producido un terremoto de magnitud 4.7 en S CACÍN.GR en la fecha 22/12/2026 16:32:36 en la siguiente localización: 37.0122,-3.9233</description>
<georss:point>37.0122 -3.9233</georss:point>
</item>
<item>
<title>-Info.terremoto: 20/12/2026 12:00:42</title>
<link>http://www.ign.es/web/ign/portal/sis-catalogo-terremotos/-/catalogo-terremotos/detailTerremoto?evid=es2026yvzyx</link>
<description>Se ha producido un terremoto de magnitud 2.8 en SW CABO DE SAN VICENTE en la fecha 20/12/2026 12:00:42 en la siguiente localización: 36.381,-9.7656</description>
<georss:point>36.381 -9.7656</georss:point>
</item>
</channel></rss>"""

events = api.parse_feed(SAMPLE)
assert len(events) == 2, events
assert events[0].event_id == "ign:es2026yzzyw"
assert events[0].magnitude == 4.7
assert events[0].place == "S CACÍN.GR"
assert abs(events[0].latitude - 37.0122) < 1e-9
assert api.distance_km(37.18, -3.6, 37.4618, -3.9298) < 79.78
assert api.distance_km(48.85, 2.35, 37.4618, -3.9298) > 79.78
print("parser OK", events[0])
