# Terremotos España (integración propia)

[![Validate](https://github.com/Eloypripan/terremotos-espana/actions/workflows/validate.yml/badge.svg)](https://github.com/Eloypripan/terremotos-espana/actions/workflows/validate.yml)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Eloypripan&repository=terremotos-espana&category=integration)

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ign_terremotos)

Integración personalizada de Home Assistant que consulta varias fuentes
de terremotos en tiempo real y crea entidades calculadas respecto a una
zona de Home Assistant.

## Fuentes

Elegibles en **Configurar** (por defecto las tres activas):

- **IGN**: GeoRSS de sismología del Instituto Geográfico Nacional
  (`https://www.ign.es/ign/RssTools/sismologia.xml`).
- **EMSC SeismicPortal**: FDSN GeoJSON
  (`https://www.seismicportal.eu/fdsnws/event/1/query`), suele publicar
  en minutos.
- **USGS**: FDSN GeoJSON
  (`https://earthquake.usgs.gov/fdsnws/event/1/query`).

EMSC y USGS se consultan alrededor del centro de la zona (radio de la
zona o 300 km, el mayor), con la magnitud mínima para pintar configurada y ventana
de los últimos diez días. Si una fuente falla, las demás siguen.

El mismo terremoto publicado por varias fuentes se deduplica (hora a
120 segundos o menos, distancia a 50 km o menos y magnitud con
diferencia de 0,6 o menos): sensores, mapa y avisos lo ven una sola
vez, conservando la primera llegada (EMSC/USGS antes que IGN). Las
réplicas son eventos distintos y avisan igual, sin pausa entre avisos.
Cada evento lleva su fuente en el atributo `source` (`ign`, `emsc` o
`usgs`) y profundidad `depth_km` cuando la fuente la da.

## Entidades

- `sensor.ign_terremotos_ultimo_terremoto`: magnitud del último evento,
  con lugar, coordenadas, fecha, distancia a la zona y enlace en atributos.
- `sensor.ign_terremotos_ultimo_terremoto_en_zona`: magnitud del último
  evento dentro de la zona.
- `sensor.ign_terremotos_distancia_del_ultimo_terremoto`: distancia en km
  al centro de la zona.
- `sensor.ign_terremotos_eventos_en_zona`: número de eventos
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

con magnitud, lugar, coordenadas, fecha, distancia, zona, fuente
(`source`) y enlace.

## Instalación

### Marketplace / HACS

Añade este repositorio como repositorio personalizado
(`https://github.com/Eloypripan/terremotos-espana`, categoría Integration),
instala «Terremotos España» y reinicia Home Assistant.

### Manual

1. Copia `custom_components/ign_terremotos` dentro de la carpeta
   `custom_components` de tu configuración de Home Assistant.
2. Reinicia Home Assistant.
3. Ajustes → Dispositivos y servicios → Añadir integración →
   «Terremotos España».
4. Elige la zona, la magnitud mínima para pintar y el intervalo de consulta.

El centro de la zona se lee en cada actualización. El radio de aviso
se fija en **Configurar** o en **Controles** (deslizador en km) y
**modifica también el radio real de la zona** elegida.

Las coordenadas van en atributos `latitud`/`longitud` (no
`latitude`/`longitude`) para que el panel Mapa no pinte estas entidades
y duplique cada terremoto junto a las `geo_location` del IGN.

Nota: el feed del IGN publica los terremotos de los últimos diez días y
suele incluir solo eventos de cierta magnitud; la magnitud mínima para pintar de la
integración filtra sobre lo que el feed ya publica.

## Los dos mapas

### 1. Mapa incluido en la integración (recomendado)

No necesita tarjetas de terceros ni la integración oficial IGN
Sismología. Añade a una vista:

```yaml
type: custom:ign-terremotos-map-card
# entity: sensor.ign_terremotos_ultimo_terremoto
# zone_entity: zone.zona_de_aviso_de_terremotos
# zoom: 7
# height: 70vh
```

Pinta cada evento una vez, con círculo de color y tamaño según magnitud
(amarillo ≤2, naranja claro 2–3, naranja oscuro 3–4, rojo >4),
etiqueta con la magnitud, leyenda y, en azul discontinuo, el círculo
de la zona de aviso configurada.

### 2. Mapa con ha-map-card + IGN Sismología oficial

Alternativa con la integración oficial `ign_sismologia` (entidades
`geo_location`) y la tarjeta `ha-map-card` de Marketplace. Ojo: esa
integración filtra por su propio radio (p. ej. 100 km), así que no
pinta eventos lejanos que el mapa incluido sí muestra. Ejemplo de
configuración YAML de la oficial:

```yaml
geo_location:
  - platform: ign_sismologia
    radius: 100
    minimum_magnitude: 1.0
```

y en la vista una `custom:map-card` (ha-map-card) con las entidades
`geo_location` generadas, coloreando por su atributo `magnitude`.

## Zona de aviso y notificaciones

- Qué zona se usa: Ajustes → Dispositivos y servicios → IGN
  Terremotos → **Configurar**. Ahí se eligen la zona, el **radio de
  aviso (km, deslizador)**, la magnitud mínima para pintar, las fuentes, el
  intervalo de consulta en segundos (60 por defecto) y todo el
  sistema de avisos (notificaciones, TTS, luces, silencio).
- El radio de aviso está **vinculado con el radio real de la zona**
  de HA: cambiarlo en Controles o Configurar cambia el radio de la
  zona (solo el radio; centro, nombre e icono quedan intactos), y
  cambiar el radio en Ajustes → Áreas, etiquetas y zonas → Zonas se
  refleja en Controles y Configurar. Ojo: otras automatizaciones que
  usen esa zona verán el radio nuevo. Cambiar de zona no la
  redimensiona: se adopta el radio que ya tenga. Al arrancar no se
  fuerza nada, así que una zona de 79,78 km conserva su radio exacto
  aunque el control diga 80 km, hasta que cambies uno de los dos.
  Por defecto sale el radio actual de tu zona (80 km si la zona aún
  no existe).
- El centro del círculo es el de la zona: Ajustes → Áreas, etiquetas
  y zonas → Zonas → «Zona de aviso de terremotos».
- Si la zona configurada no existe, la integración la crea al arrancar:
  «Zona de aviso de terremotos», pasiva, centrada en la ubicación de
  Home Assistant y con radio de 80 km. Después puedes moverla o
  cambiar su radio desde la interfaz.
- Si la misma zona la usa otra automatización de avisos, agrandar el
  radio amplía también esos avisos.

## Avisos integrados: notificaciones, TTS y luces

Opcional y desactivado por defecto: sin destinos ni luces elegidos no
se avisa a nadie. Está en **varios sitios vinculados**: en
**Configurar**, junto a la zona, y en los **Controles del
dispositivo**: **todos los ajustes están en ambos sitios** (zona de
aviso como selector, radio de aviso, intervalo de consulta en
segundos, magnitud mínima para pintar, magnitud mínima para avisar,
magnitud que ignora el silencio, repeticiones TTS, segundos de
parpadeo de luces, interruptor general de avisos, aviso persistente,
horario de silencio y silencio desde/hasta, y las multiselecciones
como un interruptor por elemento: fuentes IGN/EMSC/USGS, un
«Notificar a …» y un «TTS a …» por cada servicio/grupo notify
existente, y un «Luz de aviso …» por cada luz existente). Ambos leen
y guardan las mismas opciones: cambiar un control se refleja en
Configurar y cambiar en Configurar se refleja en los controles tras
recargar la entrada; cambiar un control se aplica al momento, sin
reiniciar Home Assistant (el intervalo nuevo también). Encender el
TTS de un destino lo añade también a destinos notify, y apagar un
destino lo retira de TTS; la última fuente no se puede apagar. Si un
grupo tiene muchos elementos (más de 8 destinos o luces), sus
interruptores se crean **deshabilitados en el registro** para no
inundar Controles: se habilitan desde la ficha de cada entidad. El
interruptor general apagado bloquea todos los avisos (también la
prueba); encendido sin destinos ni luces sigue sin avisar a nadie.

- **Notificar a**: dispositivos o grupos `notify.*` (p. ej. un grupo
  `notify.todos` vale como un destino más). Reciben título
  «⚠️ Terremoto detectado» y mensaje «Magnitud X en región.
  Distancia: Y km».
- **Con TTS además**: subconjunto de los anteriores que, además de la
  notificación, lo oyen hablado: «Atención. Terremoto de magnitud X en
  región.» (payload TTS de la app companion,
  `media_stream: alarm_stream`). Solo tiene sentido en móviles o en
  grupos formados solo por móviles. Repeticiones configurables
  (2 por defecto, con 5 segundos entre ellas).
- **Dos magnitudes mínimas separadas**, ambas en Controles y en
  Configurar, cada una vinculada consigo misma entre los dos sitios:
  **para pintar** (2,0 por defecto) filtra qué terremotos salen en
  sensores y mapa, y **para avisar** (2,0 por defecto) decide desde
  qué magnitud se avisa. Cambiar una no toca la otra; ojo, si la de
  pintar es mayor que la de avisar, los eventos por debajo de la de
  pintar ni se ven ni avisan.
- **Luces de aviso**: parpadean en segundos configurables (10 por
  defecto) con el color por magnitud del mapa (amarillo ≤2, naranja
  claro 2–3, naranja oscuro 3–4, rojo >4) y al terminar restauran su
  estado anterior.
- **Notificación persistente** en Home Assistant, opcional, con el
  mismo título y mensaje.
- **Sin pausa entre avisos**: cada evento nuevo dentro de la zona
  avisa, réplicas incluidas. No avisa en la primera consulta tras
  arrancar ni repite eventos ya vistos.
- **Horario de silencio**: opcional y desactivado por defecto, con
  interruptor y horas **silencio desde/hasta** en Controles y en
  Configurar (23:00–07:00 por defecto, cruzando medianoche). Si se
  activa, entre esas horas no se avisa… salvo que la magnitud supere
  la **magnitud que ignora el silencio** (5,1 por defecto, también en
  Controles y en Configurar), que siempre avisa.
- Botón **Probar aviso** en el dispositivo de la integración: envía un
  aviso de prueba (magnitud 4,6) a los destinos y luces configurados,
  saltándose magnitud mínima y silencio.

El evento `ign_terremotos_nuevo_evento` sigue disparándose igual, por
si prefieres tu propia automatización.
