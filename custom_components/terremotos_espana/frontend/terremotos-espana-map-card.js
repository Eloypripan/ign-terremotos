// Tarjeta de mapa estilo IGN incluida en la integración Terremotos España.
// Lee los eventos del atributo `eventos` del sensor de último terremoto.
const LEAFLET_CSS = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
const LEAFLET_JS = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";

function colorFor(m) {
  if (m > 4) return "#e53935";
  if (m > 3) return "#fb8c00";
  if (m > 2) return "#ffb74d";
  return "#ffeb3b";
}

let leafletPromise = null;
function loadLeaflet() {
  if (window.L) return Promise.resolve(window.L);
  if (!leafletPromise) {
    leafletPromise = new Promise((resolve, reject) => {
      const css = document.createElement("link");
      css.rel = "stylesheet";
      css.href = LEAFLET_CSS;
      document.head.appendChild(css);
      const js = document.createElement("script");
      js.src = LEAFLET_JS;
      js.onload = () => resolve(window.L);
      js.onerror = reject;
      document.head.appendChild(js);
    });
  }
  return leafletPromise;
}

class TerremotosEspanaMapCard extends HTMLElement {
  setConfig(config) {
    this._config = {
      entity: "sensor.terremotos_ultimo_terremoto",
      zone_entity: "zone.zona_de_aviso_de_terremotos",
      zoom: 7,
      height: "70vh",
      ...config,
    };
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `
      <link rel="stylesheet" href="${LEAFLET_CSS}">
      <style>
        ha-card { overflow: hidden; }
        #map { height: ${this._config.height}; min-height: 480px; width: 100%; z-index: 0; position: relative; }
        .legend { display:flex; gap:12px; flex-wrap:wrap; padding:8px 12px;
          font-size:12px; color: var(--primary-text-color); }
        .dot { display:inline-block; width:10px; height:10px; border-radius:50%;
          margin-right:4px; border:1px solid rgba(0,0,0,.35); vertical-align:-1px; }
        .mag { background:transparent; border:none; box-shadow:none;
          font-weight:700; color:#111; text-shadow:0 0 3px #fff,0 0 3px #fff; }
      </style>
      <ha-card>
        <div id="map"></div>
        <div class="legend">
          <span><span class="dot" style="background:#ffeb3b"></span>≤2</span>
          <span><span class="dot" style="background:#ffb74d"></span>2–3</span>
          <span><span class="dot" style="background:#fb8c00"></span>3–4</span>
          <span><span class="dot" style="background:#e53935"></span>&gt;4</span>
        </div>
      </ha-card>`;
    this._map = null;
    this._layer = null;
    this._lastKey = null;
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  async _render() {
    if (!this._hass || !this._config) return;
    const state = this._hass.states[this._config.entity];
    const eventos = state?.attributes?.eventos || [];
    const zone = this._hass.states[this._config.zone_entity];
    const key = JSON.stringify([eventos.map((e) => [e.event_id, e.magnitude]), zone?.attributes, state?.attributes?.zone_radius_km]);
    if (key === this._lastKey && this._map) return;
    this._lastKey = key;
    const L = await loadLeaflet();
    const el = this.shadowRoot.getElementById("map");
    if (!el) return;
    if (!this._map) {
      this._map = L.map(el).setView([37.46, -3.93], this._config.zoom);
      L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
        {
          attribution: "Tiles &copy; Esri &mdash; Source: Esri, OpenStreetMap contributors",
          maxZoom: 19,
        }
      ).addTo(this._map);
      this._layer = L.layerGroup().addTo(this._map);
      setTimeout(() => this._map.invalidateSize(), 100);
    }
    this._layer.clearLayers();
    const bounds = [];
    const za = zone?.attributes;
    // Radio de aviso efectivo: el configurado en la integración
    // (atributo zone_radius_km del sensor) manda sobre el de la zona.
    const alertRadiusM = state?.attributes?.zone_radius_km
      ? state.attributes.zone_radius_km * 1000
      : za?.radius;
    if (za?.latitude != null && za?.longitude != null && alertRadiusM) {
      L.circle([za.latitude, za.longitude], {
        radius: alertRadiusM, color: "#1e88e5", weight: 2, dashArray: "8 6",
        fillColor: "#1e88e5", fillOpacity: 0.06,
      }).bindPopup(`Zona de aviso: ${Math.round(alertRadiusM / 1000)} km`).addTo(this._layer);
      bounds.push([za.latitude, za.longitude]);
    }
    for (const e of eventos) {
      const lat = e.latitud ?? e.latitude;
      const lon = e.longitud ?? e.longitude;
      if (lat == null || lon == null) continue;
      const m = Number(e.magnitude) || 0;
      const color = colorFor(m);
      const radius = 6000 + m * 9000;
      L.circle([lat, lon], {
        radius, color, weight: 2, fillColor: color, fillOpacity: 0.45,
      })
        .bindPopup(
          `<b>M ${m.toFixed(1)}</b><br>${e.place || ""}<br>${e.occurred_at || ""}${e.source ? `<br>Fuente: ${e.source.toUpperCase()}` : ""}` +
            (e.url ? `<br><a href="${e.url}" target="_blank" rel="noopener">Ficha IGN</a>` : "")
        )
        .addTo(this._layer);
      L.marker([lat, lon], {
        icon: L.divIcon({
          className: "mag",
          html: m.toFixed(1),
          iconSize: [30, 16],
          iconAnchor: [15, 8],
        }),
        interactive: false,
      }).addTo(this._layer);
      bounds.push([lat, lon]);
    }
    if (bounds.length) {
      const fit = () => {
        this._map.invalidateSize();
        this._map.fitBounds(bounds, { padding: [40, 40], maxZoom: 9 });
      };
      requestAnimationFrame(fit);
      setTimeout(fit, 300);
    }
  }

  getCardSize() {
    return 12;
  }
}

customElements.define("terremotos-espana-map-card", TerremotosEspanaMapCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "terremotos-espana-map-card",
  name: "Terremotos España Mapa",
  description: "Terremotos del IGN estilo web IGN: color y tamaño por magnitud.",
});
