"""Tests multi-fuente: parsers EMSC/USGS y deduplicación entre fuentes."""

import importlib.util
import pathlib
import sys
import types
from datetime import datetime, timedelta, timezone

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

EMSC = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [-3.9233, 37.0122, -8.0]},
            "id": "20261222_0000001",
            "properties": {
                "time": "2026-12-22T16:32:40.0Z",
                "flynn_region": "SPAIN",
                "depth": 8.0,
                "mag": 4.5,
                "unid": "20261222_0000001",
            },
        },
        # Réplica 10 minutos después, mismo sitio: evento distinto.
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [-3.93, 37.02, -5.0]},
            "id": "20261222_0000002",
            "properties": {
                "time": "2026-12-22T16:42:40.0Z",
                "flynn_region": "SPAIN",
                "depth": 5.0,
                "mag": 3.1,
                "unid": "20261222_0000002",
            },
        },
        # Sin magnitud: se descarta.
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [0.0, 0.0, 0.0]},
            "id": "bad",
            "properties": {"time": "2026-12-22T16:00:00.0Z", "mag": None},
        },
    ],
}

USGS = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "properties": {
                "mag": 4.8,
                "place": "2 km WNW of Agrón, Spain",
                # 2026-12-22T16:32:36Z en epoch ms (mismo terremoto que EMSC/IGN)
                "time": int(
                    datetime(2026, 12, 22, 16, 32, 36, tzinfo=timezone.utc).timestamp()
                    * 1000
                ),
                "url": "https://earthquake.usgs.gov/earthquakes/eventpage/us1",
                "title": "M 4.8 - 2 km WNW of Agrón, Spain",
            },
            "geometry": {"type": "Point", "coordinates": [-3.95, 37.03, 10.0]},
            "id": "us1",
        }
    ],
}

IGN_XML = """<?xml version="1.0" encoding="UTF-8"?>
<rss xmlns:georss="http://www.georss.org/georss"><channel>
<item>
<title>-Info.terremoto: 22/12/2026 16:32:36</title>
<link>http://www.ign.es/detail?evid=es2026yzzyw</link>
<description>Se ha producido un terremoto de magnitud 4.7 en S CACÍN.GR en la fecha 22/12/2026 16:32:36 en la siguiente localización: 37.0122,-3.9233</description>
<georss:point>37.0122 -3.9233</georss:point>
</item>
</channel></rss>"""

emsc = api.parse_geojson(EMSC, "emsc")
assert len(emsc) == 2, emsc
assert emsc[0].event_id == "emsc:20261222_0000002"  # orden fecha desc
main_emsc = emsc[1]
assert main_emsc.source == "emsc" and main_emsc.magnitude == 4.5
assert main_emsc.place == "SPAIN" and main_emsc.depth_km == 8.0
assert main_emsc.latitude == 37.0122 and main_emsc.longitude == -3.9233
assert "seismicportal" in main_emsc.url

usgs = api.parse_geojson(USGS, "usgs")
assert len(usgs) == 1 and usgs[0].event_id == "usgs:us1"
assert usgs[0].magnitude == 4.8 and usgs[0].depth_km == 10.0
assert usgs[0].occurred_at == datetime(2026, 12, 22, 16, 32, 36, tzinfo=timezone.utc)

ign = api.parse_feed(IGN_XML)
assert ign[0].event_id == "ign:es2026yzzyw" and ign[0].source == "ign"

# Mismo terremoto en las tres fuentes (<=120 s, <=50 km, dif. mag <=0.6).
assert api.same_event(main_emsc, usgs[0])
assert api.same_event(main_emsc, ign[0])
assert api.same_event(usgs[0], ign[0])
# La réplica de 10 min después no es el mismo evento.
assert not api.same_event(emsc[0], main_emsc)

# Dedupe conserva la primera llegada (EMSC) y deja la réplica.
merged = api.dedupe_events(emsc + usgs + ign)
assert [e.event_id for e in merged] == [
    "emsc:20261222_0000002",
    "emsc:20261222_0000001",
], merged
assert merged[1].as_dict()["source"] == "emsc"

# Límites de dedupe: lejos, tarde o magnitud muy distinta => distinto.
base = main_emsc
far = api.Earthquake("x:1", 4.5, "LEJOS", 40.0, -3.9, base.occurred_at, source="usgs")
late = api.Earthquake(
    "x:2", 4.5, "TARDE", 37.01, -3.92,
    base.occurred_at + timedelta(seconds=121), source="usgs",
)
diff_mag = api.Earthquake(
    "x:3", 5.2, "OTRO", 37.01, -3.92, base.occurred_at, source="usgs"
)
assert not api.same_event(base, far)
assert not api.same_event(base, late)
assert not api.same_event(base, diff_mag)

print("sources OK", [e.event_id for e in merged])
