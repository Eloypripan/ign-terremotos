# Terremotos España

[![Validate](https://github.com/Eloypripan/terremotos-espana/actions/workflows/validate.yml/badge.svg)](https://github.com/Eloypripan/terremotos-espana/actions/workflows/validate.yml)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Eloypripan&repository=terremotos-espana&category=integration)

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=terremotos_espana)

Integración personalizada de Home Assistant que consulta terremotos en
tiempo real de varias fuentes (IGN, EMSC y USGS), los deduplica entre
fuentes y crea entidades respecto a una zona de Home Assistant: último
terremoto, eventos dentro de la zona, mapa propio y avisos opcionales
por notificación, TTS y luces.

El nombre visible es **Terremotos España**, las entidades se llaman
«Terremotos …» y el dominio es `terremotos_espana`.

> **Migración desde `ign_terremotos`**: al cambiar el dominio, Home
> Assistant trata la integración como nueva. Hay que borrar la entrada
> antigua de «IGN Terremotos», reiniciar, añadir «Terremotos España» y
> volver a elegir zona y ajustes; los `entity_id` pasan de
> `sensor.ign_terremotos_…` a `sensor.terremotos_…`, el evento pasa a
> `terremotos_espana_nuevo_evento` y la tarjeta a
> `custom:terremotos-espana-map-card`.

## Instalación

### Marketplace / HACS

Añade este repositorio como repositorio personalizado
(`https://github.com/Eloypripan/terremotos-espana`, categoría
Integration), instala «Terremotos España» y reinicia Home Assistant.
Las releases llevan adjunto `terremotos_espana.zip` (`zip_release` en
`hacs.json`), que es el archivo que se instala y el que cuenta las
descargas.

### Manual

1. Copia `custom_components/terremotos_espana` dentro de la carpeta
   `custom_components` de tu configuración de Home Assistant.
2. Reinicia Home Assistant.
3. Ajustes → Dispositivos y servicios → Añadir integración →
   «Terremotos España».
4. En el alta eliges la zona, el radio de aviso, la magnitud mínima
   para pintar, las fuentes y el intervalo de consulta. El resto de
   ajustes (avisos) se completa después en **Configurar** o en los
   **Controles** del dispositivo.

Solo se puede añadir una entrada de la integración.

## Fuentes

Elegibles en Configurar y en Controles (interruptores «Fuente IGN»,
«Fuente EMSC», «Fuente USGS»); por defecto las tres activas, y la
última que quede no se puede apagar:

- **IGN**: GeoRSS de sismología del Instituto Geográfico Nacional
  (`https://www.ign.es/ign/RssTools/sismologia.xml`).
- **EMSC SeismicPortal**: FDSN GeoJSON
  (`https://www.seismicportal.eu/fdsnws/event/1/query`).
- **USGS**: FDSN GeoJSON
  (`https://earthquake.usgs.gov/fdsnws/event/1/query`).

EMSC y USGS se consultan alrededor del centro de la zona, con radio
igual al radio de aviso o 300 km, el mayor, con la magnitud mínima
para pintar y ventana de los últimos diez días (máximo 200 eventos
por consulta). El IGN se filtra localmente por esa misma magnitud. Si
una fuente falla, las demás siguen; la actualización solo falla si no
responde ninguna. Sin geometría de zona (zona inexistente o sin
centro/radio), EMSC y USGS no se consultan y queda solo el IGN.

### Deduplicación entre fuentes

El mismo terremoto publicado por varias fuentes se muestra y avisa
una sola vez: se considera el mismo si la hora difiere 120 segundos o
menos, la distancia entre epicentros es de 50 km o menos y la
magnitud difiere 0,6 o menos. Se conserva la versión de la fuente en
tiempo real (EMSC primero, después USGS y por último IGN). Además se
recuerdan los eventos ya vistos en zona (dos días), para que si otra
fuente publica el mismo terremoto más tarde no vuelva a avisar. Las
réplicas son eventos distintos y avisan igual: **sin pausa entre
avisos**.

Cada evento lleva su fuente en el atributo `source` (`ign`, `emsc` o
`usgs`) y la profundidad en `depth_km` cuando la fuente la da (el
IGN no la da: `null`).

## Entidades

Sensores y botón, con nombre visible «Terremotos …» (en inglés,
«Earthquakes …»):

| Nombre | `entity_id` típico | Qué es |
|---|---|---|
| Terremotos Último terremoto | `sensor.terremotos_ultimo_terremoto` | Magnitud (M) del último evento que supera la magnitud para pintar |
| Terremotos Último terremoto en zona | `sensor.terremotos_ultimo_terremoto_en_zona` | Magnitud del último evento dentro de la zona |
| Terremotos Distancia del último terremoto | `sensor.terremotos_distancia_del_ultimo_terremoto` | Distancia en km del último evento al centro de la zona |
| Terremotos Eventos en zona | `sensor.terremotos_eventos_en_zona` | Número de eventos dentro de la zona |
| Terremotos Fecha del último terremoto | `sensor.terremotos_fecha_del_ultimo_terremoto` | Fecha y hora del último evento |
| Terremotos Terremoto en zona | `binary_sensor.terremotos_terremoto_en_zona` | Encendido si hay eventos dentro de la zona |
| Terremotos Probar aviso | botón del dispositivo | Envía un aviso de prueba (ver Avisos) |

Los `entity_id` exactos dependen del registro de cada instalación.

Atributos de evento (en los sensores de último terremoto, último en
zona y el binario): `event_id` (con prefijo de fuente, p. ej.
`emsc:…`), `magnitude`, `place`, `latitud`, `longitud`, `occurred_at`,
`url`, `source`, `depth_km` y `distance_km` cuando hay zona. Además
`zone_entity` y `zone_radius_km` (radio de aviso efectivo). El sensor
de último terremoto lleva también `eventos` con hasta 50 eventos
para la tarjeta de mapa, y el de eventos en zona lleva `eventos` con
hasta 10 eventos en zona.

Las coordenadas van en `latitud`/`longitud`, no en
`latitude`/`longitude`, a propósito: así el panel Mapa de Home
Assistant no pinta estas entidades y no duplica cada terremoto junto
a las `geo_location` de IGN Sismología.

## Ajustes: Controles y Configurar, vinculados

**Todos los ajustes están en dos sitios vinculados**: en los
**Controles del dispositivo** «Terremotos España» y en Ajustes →
Dispositivos y servicios → Terremotos España → **Configurar**. Ambos
leen y guardan las mismas opciones: cambiar un control se refleja en
Configurar y se aplica al momento, sin reiniciar Home Assistant ni
recargar la entrada (el intervalo nuevo también); cambiar en
Configurar se refleja en los controles tras recargar la entrada.

| Ajuste | Controles | Configurar | Por defecto | Rango |
|---|---|---|---|---|
| Zona de aviso | Selector «Zona de aviso» | «Zona de aviso» | `zone.zona_de_aviso_de_terremotos` | zonas `zone.*` existentes |
| Radio de aviso | «Radio de aviso» (deslizador, km) | «Radio de aviso» | radio actual de la zona (80 km si no existe) | 5–500 km |
| Magnitud mínima para pintar | «Magnitud mínima para pintar» | igual | 2,0 | 0–10, paso 0,1 |
| Magnitud mínima para avisar | «Magnitud mínima para avisar» | igual | 2,0 | 0–10, paso 0,1 |
| Intervalo de consulta | «Intervalo de consulta» (s) | «Intervalo de consulta (segundos)» | 60 s | 30–3600 s |
| Fuentes | «Fuente IGN/EMSC/USGS» | «Fuentes (tiempo real)» | las tres | al menos una |
| Avisos (general) | «Avisos» | «Avisos activados» | activado | — |
| Destinos de notificación | «Notificar a …» por destino | «Notificar a (dispositivos o grupos notify)» | ninguno | servicios `notify.*` existentes o escritos a mano en Configurar |
| TTS por destino | «TTS a …» por destino | «Con TTS además (subconjunto de los anteriores)» | ninguno | subconjunto de los destinos |
| Repeticiones TTS | «Repeticiones TTS» | «Repeticiones del TTS» | 2 | 1–5 |
| Aviso persistente | «Aviso persistente» | «Notificación persistente en Home Assistant» | desactivado | — |
| Luces de aviso | «Luz de aviso …» por luz | «Luces de aviso» | ninguna | luces `light.*` existentes |
| Parpadeo de luces | «Segundos parpadeo luces» | «Parpadeo de luces (segundos)» | 10 s | 1–120 s |
| Horario de silencio | «Horario de silencio» | igual | desactivado | — |
| Silencio desde / hasta | «Silencio desde», «Silencio hasta» | igual | 23:00 / 07:00 | horas |
| Magnitud que ignora el silencio | «Magnitud que ignora el silencio» | igual | 5,1 | 0–10, paso 0,1 |

Detalles de la vinculación:

- **Dos magnitudes separadas**: la de **pintar** filtra qué
  terremotos salen en sensores y mapa (y qué se consulta a EMSC/USGS);
  la de **avisar** decide desde qué magnitud se avisa. Cada una está
  vinculada consigo misma entre Controles y Configurar, pero no entre
  sí. Ojo: si la de pintar es mayor que la de avisar, los eventos por
  debajo de la de pintar ni se ven ni avisan.
- Las multiselecciones (fuentes, destinos, TTS, luces) van en
  Controles como un interruptor por elemento existente, sincronizado
  con la lista de Configurar. Encender el TTS de un destino lo añade
  también a destinos de notificación; apagar un destino lo retira
  también de TTS. Si hay más de 8 destinos o más de 8 luces, esos
  interruptores se crean **deshabilitados en el registro** para no
  inundar Controles: se habilitan desde la ficha de cada entidad.
- El intervalo es siempre en **segundos**, sin minutos.

### Zona y radio de aviso

- El centro del círculo es el de la zona elegida; se lee en cada
  actualización. El centro se cambia en Ajustes → Áreas, etiquetas y
  zonas → Zonas.
- El **radio de aviso modifica el radio real de la zona** elegida, en
  ambos sentidos: cambiarlo en Controles o en Configurar cambia el
  radio de la zona (solo el radio; centro, nombre, icono y pasiva
  quedan intactos), y cambiar el radio de la zona en Ajustes → Zonas
  se refleja en Controles y Configurar. Ojo: otras automatizaciones
  que usen esa misma zona verán el radio nuevo.
- Cambiar de zona no la redimensiona: se adopta el radio que ya
  tenga la nueva.
- Al arrancar no se fuerza nada: si el control dice 80 km y la zona
  tiene 79,78 km, la zona conserva su radio exacto hasta que cambies
  uno de los dos.
- Si la zona configurada no existe, la integración la crea al
  arrancar: «Zona de aviso de terremotos», pasiva, centrada en la
  ubicación de Home Assistant, radio 80 km e icono `mdi:earth`.
  Después puedes moverla o cambiar su radio desde la interfaz.

## Avisos integrados

Opcionales. Sin destinos, sin luces y sin aviso persistente no se
avisa a nadie, aunque el interruptor general «Avisos» esté activado.
Si «Avisos» está apagado, no avisa nadie, ni siquiera la prueba.

Cuando aparece un evento nuevo dentro de la zona con magnitud igual
o superior a la de avisar:

- **Notificación** a cada destino `notify.*` elegido (dispositivos o
  grupos, p. ej. `notify.todos` vale como un destino más): título
  «⚠️ Terremoto detectado» y mensaje «Magnitud X en región.
  Distancia: Y km».
- **TTS** en los destinos marcados además con TTS: tras la
  notificación, payload TTS de la app companion
  (`message: TTS`, `media_stream: alarm_stream`) con el texto
  «Atención. Terremoto de magnitud X en región.», repetido las veces
  configuradas (2 por defecto) con 5 segundos entre repeticiones.
  Solo tiene sentido en móviles o en grupos formados solo por
  móviles.
- **Luces**: parpadean durante los segundos configurados (10 por
  defecto, ciclos de 0,7 s encendidas y 0,3 s apagadas, brillo al
  máximo) con el color por magnitud del mapa — amarillo ≤2, naranja
  claro 2–3, naranja oscuro 3–4, rojo >4; si la luz no soporta
  color, solo brillo — y al terminar **restauran su estado anterior**
  (foto de escena). Las secuencias de luces se serializan entre sí
  para que una restauración no pise otro parpadeo.
- **Aviso persistente** en Home Assistant, si está activado, con el
  mismo título y mensaje.

Reglas:

- **Sin pausa entre avisos**: cada evento nuevo dentro de la zona
  avisa, réplicas incluidas. No avisa en la primera consulta tras
  arrancar ni repite eventos ya vistos (también entre fuentes).
- **Horario de silencio** opcional y desactivado por defecto
  (23:00–07:00 por defecto, puede cruzar medianoche): entre esas
  horas no se avisa, salvo que la magnitud **supere** la magnitud
  que ignora el silencio (5,1 por defecto; con 5,1 exacto sí se
  silencia), que siempre avisa.
- Botón **«Terremotos Probar aviso»** en el dispositivo: envía un
  aviso de prueba de magnitud 4,6 en «PRUEBA» a 25 km, con prefijo
  «Prueba: » en título y TTS, a los destinos, TTS, persistente y
  luces configurados, saltándose la magnitud mínima para avisar y el
  horario de silencio. Sin destinos ni luces ni persistente no hace
  nada y queda un aviso en el registro.

## Evento para automatizaciones

Cuando aparece un evento nuevo dentro de la zona (no en la primera
consulta tras arrancar, y una sola vez aunque lo publiquen varias
fuentes), se dispara en el bus de eventos:

`terremotos_espana_nuevo_evento`

con los atributos del evento (`event_id`, `magnitude`, `place`,
`latitud`, `longitud`, `occurred_at`, `url`, `source`, `depth_km`)
más `distance_km` y `zone_entity`. El evento se dispara
independientemente de los avisos integrados y de la magnitud para
avisar (solo manda la de pintar), por si prefieres tu propia
automatización.

## Mapas

### 1. Mapa incluido en la integración

Tarjeta propia estilo web del IGN, sin tarjetas de terceros ni la
integración oficial IGN Sismología. Tras instalar y reiniciar,
añádela a cualquier vista:

```yaml
type: custom:terremotos-espana-map-card
# entity: sensor.terremotos_ultimo_terremoto  # por defecto
# zone_entity: zone.zona_de_aviso_de_terremotos  # por defecto
# zoom: 7
# height: 70vh
```

Pinta los eventos del atributo `eventos` del sensor (hasta 50), cada
uno una vez, con círculo de color y tamaño según magnitud (amarillo
≤2, naranja claro 2–3, naranja oscuro 3–4, rojo >4), etiqueta con la
magnitud, leyenda y, en azul discontinuo, el círculo de la zona de
aviso con el radio efectivo. Al pulsar un evento se ve magnitud,
lugar, fecha, fuente y enlace a su ficha. La tarjeta carga Leaflet
desde CDN y teselas de Esri World Street Map, así que necesita
internet en el navegador.

### 2. Mapa con ha-map-card + IGN Sismología oficial

Alternativa con la integración oficial `ign_sismologia` (entidades
`geo_location`) y la tarjeta `ha-map-card` de Marketplace. Ojo: esa
integración filtra por su propio radio, así que no pinta eventos
lejanos que el mapa incluido sí muestra. Ejemplo de configuración
YAML de la oficial:

```yaml
geo_location:
  - platform: ign_sismologia
    radius: 100
    minimum_magnitude: 1.0
```

y en la vista una `custom:map-card` (ha-map-card) con las entidades
`geo_location` generadas, coloreando por su atributo `magnitude`.

## Notas

- El feed del IGN publica los terremotos de los últimos diez días y
  suele incluir solo eventos de cierta magnitud; la magnitud mínima
  para pintar filtra sobre lo que cada fuente ya publica.
- El dispositivo de la integración es «Terremotos España», fabricante
  Eloypripan, modelo Seismology. Si se instala desde
  Marketplace/HACS puede aparecer además el dispositivo de la tienda
  con la entidad de actualización, vinculado al de la integración.
- Licencia MIT.
