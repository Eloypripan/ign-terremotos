# IGN Terremotos (integración propia)

[![Validate](https://github.com/Eloypripan/ign-terremotos/actions/workflows/validate.yml/badge.svg)](https://github.com/Eloypripan/ign-terremotos/actions/workflows/validate.yml)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Eloypripan&repository=ign-terremotos&category=integration)

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ign_terremotos)

Integración personalizada de Home Assistant que consulta el GeoRSS de
sismología del Instituto Geográfico Nacional
(`https://www.ign.es/ign/RssTools/sismologia.xml`) y crea entidades
calculadas respecto a una zona de Home Assistant.

## Entidades

- `sensor.ign_terremotos_ultimo_terremoto`: magnitud del último evento,
  con lugar, coordenadas, fecha, distancia a la zona y enlace en atributos.
- `sensor.ign_terremotos_ultimo_terremoto_en_zona`: magnitud del último
  evento dentro de la zona.
- `sensor.ign_terremotos_distancia_del_ultimo_terremoto`: distancia en km
  al centro de la zona.
- `sensor.ign_terremotos_eventos_en_zona`: número de eventos del feed
  dentro de la zona, con la lista en atributos.
- `sensor.ign_terremotos_fecha_del_ultimo_terremoto`: fecha del último evento.
- `binary_sensor.ign_terremotos_terremoto_en_zona`: encendido si hay
  eventos dentro de la zona.

Los nombres exactos pueden variar según el idioma y el registro de
entidades de cada instalación.

## Tarjeta de mapa

La integración incluye una tarjeta estilo web del IGN (color y tamaño
del círculo según magnitud, etiqueta con la magnitud y leyenda). Tras
instalar y reiniciar, añádela a cualquier vista:

```yaml
type: custom:ign-terremotos-map-card
# entity: sensor.ign_terremotos_ultimo_terremoto  # por defecto
# zoom: 7
# height: 70vh
```

Pinta los eventos del atributo `eventos` del sensor, sin depender del
radio de IGN Sismología ni de tarjetas de terceros.

## Evento

Cuando aparece un evento nuevo dentro de la zona (no en la primera
consulta tras arrancar), se dispara en el bus de eventos:

`ign_terremotos_nuevo_evento`

con magnitud, lugar, coordenadas, fecha, distancia, zona y enlace.

## Instalación

### Marketplace / HACS

Añade este repositorio como repositorio personalizado
(`https://github.com/Eloypripan/ign-terremotos`, categoría Integration),
instala «IGN Terremotos» y reinicia Home Assistant.

### Manual

1. Copia `custom_components/ign_terremotos` dentro de la carpeta
   `custom_components` de tu configuración de Home Assistant.
2. Reinicia Home Assistant.
3. Ajustes → Dispositivos y servicios → Añadir integración →
   «IGN Terremotos».
4. Elige la zona, la magnitud mínima y el intervalo de consulta.

La zona se lee en cada actualización: si cambias su centro o radio en el
mapa, las entidades lo siguen sin reconfigurar.

Las coordenadas van en atributos `latitud`/`longitud` (no
`latitude`/`longitude`) para que el panel Mapa no pinte estas entidades
y duplique cada terremoto junto a las `geo_location` del IGN.

Nota: el feed del IGN publica los terremotos de los últimos diez días y
suele incluir solo eventos de cierta magnitud; la magnitud mínima de la
integración filtra sobre lo que el feed ya publica.
