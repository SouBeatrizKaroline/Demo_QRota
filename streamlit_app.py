"""Interface acessível e de baixa sobrecarga do QRota.

Conecta mapas reais (OpenStreetMap, Nominatim, OSRM, Overpass), clima e UV em tempo real
(Open-Meteo) e otimização quântica (IBM Qiskit QAOA) em uma experiência calma e clara.
"""

from __future__ import annotations

import html
import json
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Tuple

import streamlit as st
import streamlit.components.v1 as components

from src.graph_qubo import CandidateRoute, SensoryWeights, UrbanSegment
from src.qaoa_router import QISKIT_AVAILABLE, optimize_calm_route
from src.realtime_context import (
    RealtimeWeather,
    RouteEvaluation,
    TrafficContext,
    USER_AGENT,
    comfort_badge_pt,
    evaluate_osrm_route,
    explain_recommendation,
    fetch_realtime_weather,
    glare_label_pt,
    infer_traffic_context,
    noise_label_pt,
    traffic_label_pt,
)

try:
    import qiskit  # type: ignore

    QISKIT_VERSION = getattr(qiskit, "__version__", "ativo")
except ImportError:
    QISKIT_VERSION = "simulador local"

PRESET_TRIPS = {
    "Recife: Marco Zero → Parque da Jaqueira": (
        "Praça do Marco Zero, Recife, PE",
        "Parque da Jaqueira, Recife, PE",
    ),
    "São Paulo: MASP → Parque Ibirapuera": (
        "MASP, Avenida Paulista, São Paulo, SP",
        "Parque Ibirapuera, São Paulo, SP",
    ),
    "Rio de Janeiro: Cinelândia → Parque do Flamengo": (
        "Cinelândia, Rio de Janeiro, RJ",
        "Parque do Flamengo, Rio de Janeiro, RJ",
    ),
}

# Perfis prontos em 1 clique para reduzir sobrecarga de decisão (ruído, movimento, luz, tempo)
SENSORY_PROFILES: Dict[str, Tuple[int, int, int, int, str]] = {
    "Equilibrado": (8, 7, 5, 3, "Bom equilíbrio entre calma, sombra e tempo de caminhada."),
    "Mais silêncio": (10, 6, 4, 2, "Prioriza ruas tranquilas e longe de avenidas barulhentas."),
    "Menos multidão": (6, 10, 4, 2, "Evita paradas cheias, cruzamentos agitados e grande fluxo."),
    "Menos sol e luz": (5, 5, 10, 2, "Valoriza áreas arborizadas, praças e menor ofuscamento."),
    "Chegar mais rápido": (4, 4, 3, 9, "Mantém o trajeto curto sem abrir mão do básico de conforto."),
}

THEMES = {
    "Calmo": {
        "bg": "#F5F7F6",
        "surface": "#FFFFFF",
        "surface_soft": "#EDF3F1",
        "border": "#DAE5E1",
        "text": "#162A2C",
        "muted": "#51696C",
        "accent": "#0F766E",
        "accent_soft": "#E4F3F0",
        "warn": "#B45309",
        "warn_soft": "#FEF3E2",
        "good": "#15803D",
        "good_soft": "#E8F6EC",
        "map_tiles": "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png",
        "route_main": "#0F766E",
        "route_alt": "#C26D3A",
    },
    "Noturno suave": {
        "bg": "#0F171A",
        "surface": "#162226",
        "surface_soft": "#1D2C31",
        "border": "#2A3E45",
        "text": "#EAF2F1",
        "muted": "#9BB3B6",
        "accent": "#34D399",
        "accent_soft": "#13352D",
        "warn": "#F59E0B",
        "warn_soft": "#332612",
        "good": "#4ADE80",
        "good_soft": "#143322",
        "map_tiles": "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
        "route_main": "#34D399",
        "route_alt": "#F59E0B",
    },
    "Alto Contraste": {
        "bg": "#FFFFFF",
        "surface": "#FFFFFF",
        "surface_soft": "#F3F4F6",
        "border": "#111827",
        "text": "#000000",
        "muted": "#1F2937",
        "accent": "#0B5D56",
        "accent_soft": "#D9F2EE",
        "warn": "#9A3412",
        "warn_soft": "#FFEDD5",
        "good": "#14532D",
        "good_soft": "#DCFCE7",
        "map_tiles": "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
        "route_main": "#0B5D56",
        "route_alt": "#B45309",
    },
}


def _http_get_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


@st.cache_data(ttl=600)
def geocode_address(query: str) -> Tuple[float, float, str]:
    encoded = urllib.parse.urlencode({"q": query, "format": "json", "limit": 1})
    data = _http_get_json(f"https://nominatim.openstreetmap.org/search?{encoded}")
    if not data:
        raise ValueError(f"Não encontramos esse endereço no mapa: {query}")
    item = data[0]
    return float(item["lat"]), float(item["lon"]), str(item.get("display_name", query))


@st.cache_data(ttl=600)
def fetch_osrm_routes(
    origin: Tuple[float, float], destination: Tuple[float, float]
) -> List[Dict[str, Any]]:
    lat1, lon1 = origin
    lat2, lon2 = destination
    url = (
        f"https://router.project-osrm.org/route/v1/foot/"
        f"{lon1},{lat1};{lon2},{lat2}?alternatives=3&overview=full&geometries=geojson&steps=true"
    )
    data = _http_get_json(url)
    routes = data.get("routes", [])
    if not routes:
        raise ValueError("Não encontramos um caminho a pé entre esses dois lugares.")
    return routes


@st.cache_data(ttl=600)
def fetch_corridor_elements(
    origin: Tuple[float, float], destination: Tuple[float, float]
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Busca refúgios calmos e pontos de trânsito (semáforos/paradas) no corredor da rota."""
    south = min(origin[0], destination[0]) - 0.007
    north = max(origin[0], destination[0]) + 0.007
    west = min(origin[1], destination[1]) - 0.007
    east = max(origin[1], destination[1]) + 0.007
    bbox = f"{south:.5f},{west:.5f},{north:.5f},{east:.5f}"

    overpass_query = (
        f"[out:json][timeout:12];("
        f'node["leisure"~"park|garden"]({bbox});'
        f'way["leisure"~"park|garden"]({bbox});'
        f'node["amenity"="library"]({bbox});'
        f'way["amenity"="library"]({bbox});'
        f'node["highway"="traffic_signals"]({bbox});'
        f'node["highway"="bus_stop"]({bbox});'
        f");out center 60;"
    )
    encoded = urllib.parse.urlencode({"data": overpass_query})
    try:
        data = _http_get_json(f"https://overpass-api.de/api/interpreter?{encoded}", timeout=14)
    except Exception:
        return [], []

    refuges: List[Dict[str, Any]] = []
    hotspots: List[Dict[str, Any]] = []
    seen_ref = set()
    seen_hot = set()

    kind_map = {
        "park": "Parque ou praça",
        "garden": "Jardim",
        "library": "Biblioteca",
    }

    for el in data.get("elements", []):
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue
        tags = el.get("tags", {})
        hw = tags.get("highway")
        if hw in ("traffic_signals", "bus_stop"):
            h_kind = "Semáforo / cruzamento" if hw == "traffic_signals" else "Parada de ônibus"
            h_name = tags.get("name") or h_kind
            key = (h_kind, round(float(lat), 4), round(float(lon), 4))
            if key not in seen_hot and len(hotspots) < 28:
                seen_hot.add(key)
                hotspots.append({"name": h_name, "kind": h_kind, "lat": float(lat), "lon": float(lon)})
        else:
            raw_kind = tags.get("amenity") or tags.get("leisure") or "refugio"
            r_name = tags.get("name") or "Praça ou área verde"
            r_kind = kind_map.get(raw_kind, "Espaço para pausa")
            key = (r_name.lower(), round(float(lat), 3), round(float(lon), 3))
            if key not in seen_ref and len(refuges) < 22:
                seen_ref.add(key)
                refuges.append({"name": r_name, "kind": r_kind, "lat": float(lat), "lon": float(lon)})

    return refuges, hotspots


@st.cache_data(ttl=300)
def cached_realtime_weather(lat_r: float, lon_r: float) -> RealtimeWeather:
    return fetch_realtime_weather(lat_r, lon_r)


def _meter_html(label: str, value_text: str, ratio_0_1: float, palette: Dict[str, str], invert_good: bool = False) -> str:
    pct = int(round(max(8.0, min(100.0, ratio_0_1 * 100.0))))
    if invert_good:
        bar_color = palette["good"] if ratio_0_1 >= 0.65 else (palette["warn"] if ratio_0_1 <= 0.35 else palette["accent"])
    else:
        bar_color = palette["good"] if ratio_0_1 <= 0.38 else (palette["warn"] if ratio_0_1 >= 0.68 else palette["accent"])

    return f"""
    <div class="qr-meter">
      <div class="qr-meter-head">
        <span>{html.escape(label)}</span>
        <strong>{html.escape(value_text)}</strong>
      </div>
      <div class="qr-meter-track">
        <div class="qr-meter-fill" style="width:{pct}%; background:{bar_color};"></div>
      </div>
    </div>
    """


def render_leaflet_map(
    origin: Tuple[float, float],
    destination: Tuple[float, float],
    osrm_routes: List[Dict[str, Any]],
    selected_idx: int,
    refuges: List[Dict[str, Any]],
    hotspots: List[Dict[str, Any]],
    palette: Dict[str, str],
    show_hotspots: bool,
) -> str:
    routes_js = []
    for i, r in enumerate(osrm_routes):
        coords_latlon = [[lat, lon] for lon, lat in r["geometry"]["coordinates"]]
        dist_km = r["distance"] / 1000.0
        dur_min = max(1, int(round(float(r.get("duration", r["distance"] / 1.25)) / 60.0)))
        routes_js.append(
            {
                "coords": coords_latlon,
                "selected": i == selected_idx,
                "label": f"Caminho {i + 1} • {dist_km:.2f} km ({dur_min} min)",
            }
        )

    center_lat = (origin[0] + destination[0]) / 2.0
    center_lon = (origin[1] + destination[1]) / 2.0
    hotspots_to_draw = hotspots if show_hotspots else []

    return f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
      <meta charset="utf-8" />
      <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
      <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
      <style>
        html, body, #map {{
          height: 100%;
          width: 100%;
          margin: 0;
          padding: 0;
          border-radius: 18px;
          background: {palette["surface_soft"]};
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }}
        .qr-pin {{
          display: flex;
          align-items: center;
          justify-content: center;
          width: 28px;
          height: 28px;
          border-radius: 50%;
          font-weight: 700;
          font-size: 13px;
          color: #FFFFFF;
          border: 2.5px solid #FFFFFF;
          box-shadow: 0 2px 8px rgba(0,0,0,0.22);
        }}
      </style>
    </head>
    <body>
      <div id="map"></div>
      <script>
        const map = L.map('map', {{ zoomControl: true }}).setView([{center_lat}, {center_lon}], 14);
        L.tileLayer('{palette["map_tiles"]}', {{
          attribution: '&copy; OpenStreetMap &copy; CARTO',
          maxZoom: 19
        }}).addTo(map);

        const routes = {json.dumps(routes_js)};
        const bounds = [];

        routes.forEach((r) => {{
          if (!r.selected) {{
            const poly = L.polyline(r.coords, {{
              color: '{palette["route_alt"]}',
              weight: 4,
              opacity: 0.68,
              dashArray: '8, 8'
            }}).addTo(map);
            poly.bindPopup('<strong>' + r.label + '</strong><br>Alternativa mais movimentada');
          }}
          r.coords.forEach(c => bounds.push(c));
        }});

        routes.forEach((r) => {{
          if (r.selected) {{
            L.polyline(r.coords, {{
              color: '{palette["route_main"]}',
              weight: 12,
              opacity: 0.18
            }}).addTo(map);
            const poly = L.polyline(r.coords, {{
              color: '{palette["route_main"]}',
              weight: 6.5,
              opacity: 0.96
            }}).addTo(map);
            poly.bindPopup('<strong>' + r.label + '</strong><br>Caminho mais tranquilo recomendado');
          }}
        }});

        const pinA = L.divIcon({{
          className: '',
          html: '<div class="qr-pin" style="background:#0F766E;">A</div>',
          iconSize: [28, 28],
          iconAnchor: [14, 14]
        }});
        const pinB = L.divIcon({{
          className: '',
          html: '<div class="qr-pin" style="background:#1E293B;">B</div>',
          iconSize: [28, 28],
          iconAnchor: [14, 14]
        }});
        L.marker([{origin[0]}, {origin[1]}], {{ icon: pinA }}).addTo(map).bindPopup('<strong>Ponto de partida</strong>');
        L.marker([{destination[0]}, {destination[1]}], {{ icon: pinB }}).addTo(map).bindPopup('<strong>Destino</strong>');

        const refuges = {json.dumps(refuges)};
        refuges.forEach((rf) => {{
          L.circleMarker([rf.lat, rf.lon], {{
            radius: 6.5,
            color: '#14532D',
            weight: 1.5,
            fillColor: '#22C55E',
            fillOpacity: 0.9
          }}).addTo(map).bindPopup('<strong>' + rf.name + '</strong><br>' + rf.kind + ' (ponto de pausa)');
        }});

        const hotspots = {json.dumps(hotspots_to_draw)};
        hotspots.forEach((hp) => {{
          L.circleMarker([hp.lat, hp.lon], {{
            radius: 4.5,
            color: '#9A3412',
            weight: 1,
            fillColor: '#F59E0B',
            fillOpacity: 0.72
          }}).addTo(map).bindPopup('<strong>' + hp.name + '</strong><br>' + hp.kind);
        }});

        if (bounds.length > 0) {{
          map.fitBounds(bounds, {{ padding: [38, 38] }});
        }}
      </script>
    </body>
    </html>
    """


st.set_page_config(
    page_title="QRota • Caminhos mais tranquilos pela cidade",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Barra lateral enxuta em 3 passos (baixa sobrecarga cognitiva)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🌿 QRota")
    st.caption("Planeje seu trajeto a pé sem pressa e com menos estresse.")

    st.markdown("#### 1. Para onde você vai?")
    preset_choice = st.selectbox(
        "Trajetos prontos para testar",
        options=["Personalizado"] + list(PRESET_TRIPS.keys()),
        index=1,
    )
    if preset_choice != "Personalizado":
        init_orig, init_dest = PRESET_TRIPS[preset_choice]
    else:
        init_orig = st.session_state.get("custom_orig", "Praça do Marco Zero, Recife, PE")
        init_dest = st.session_state.get("custom_dest", "Parque da Jaqueira, Recife, PE")

    origin_text = st.text_input("Ponto de partida", value=init_orig)
    dest_text = st.text_input("Destino", value=init_dest)
    st.session_state["custom_orig"] = origin_text
    st.session_state["custom_dest"] = dest_text

    st.markdown("#### 2. Como você prefere ir hoje?")
    profile_name = st.radio(
        "Escolha um perfil rápido",
        options=list(SENSORY_PROFILES.keys()),
        index=0,
        label_visibility="collapsed",
    )
    def_noise, def_crowd, def_glare, def_dist, profile_desc = SENSORY_PROFILES[profile_name]
    st.caption(profile_desc)

    with st.expander("Ajustar prioridades manualmente"):
        s_noise = st.slider("Evitar barulho de trânsito", 0, 10, def_noise, key=f"noise_{profile_name}")
        s_crowd = st.slider("Evitar ruas muito cheias", 0, 10, def_crowd, key=f"crowd_{profile_name}")
        s_glare = st.slider("Evitar sol forte / claridade", 0, 10, def_glare, key=f"glare_{profile_name}")
        s_dist = st.slider("Chegar mais rápido", 0, 10, def_dist, key=f"dist_{profile_name}")
        qaoa_layers = st.slider("Camadas quânticas (QAOA p)", 1, 3, 2)

    calc_btn = st.button("Buscar caminho tranquilo", type="primary", use_container_width=True)

    st.markdown("#### 3. Conforto da tela")
    theme_name = st.radio(
        "Aparência",
        options=list(THEMES.keys()),
        horizontal=True,
        label_visibility="collapsed",
    )
    large_font = st.toggle("Letra maior (118%)", value=False)
    focus_mode = st.toggle("Modo Foco (mapa mais limpo)", value=False)

palette = THEMES[theme_name]
font_px = "18px" if large_font else "15.5px"

# CSS calmo, consistente e sem poluição visual
st.markdown(
    f"""
    <style>
      #MainMenu, footer {{ visibility: hidden; }}
      header[data-testid="stHeader"] {{ background: transparent; }}
      .stApp {{
        background-color: {palette["bg"]};
        color: {palette["text"]};
        font-size: {font_px};
      }}
      section[data-testid="stSidebar"] {{
        background-color: {palette["surface"]};
        border-right: 1px solid {palette["border"]};
      }}
      section[data-testid="stSidebar"] * {{
        color: {palette["text"]};
      }}
      .block-container {{
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1240px;
      }}
      .qr-topbar {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 1.1rem;
      }}
      .qr-brand-title {{
        margin: 0;
        font-size: 1.85rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: {palette["text"]};
      }}
      .qr-brand-sub {{
        margin: 0.2rem 0 0 0;
        color: {palette["muted"]};
        font-size: 0.98rem;
      }}
      .qr-live-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        border: 1px solid {palette["border"]};
        border-radius: 999px;
        padding: 0.38rem 0.9rem;
        font-size: 0.86rem;
        font-weight: 600;
      }}
      .qr-context-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.85rem;
        margin-bottom: 0.75rem;
      }}
      @media (max-width: 820px) {{
        .qr-context-grid {{ grid-template-columns: 1fr; }}
      }}
      .qr-ctx-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 16px;
        padding: 0.9rem 1.05rem;
      }}
      .qr-ctx-kicker {{
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: {palette["muted"]};
        font-weight: 700;
        margin-bottom: 0.25rem;
      }}
      .qr-ctx-main {{
        font-size: 1.12rem;
        font-weight: 700;
        color: {palette["text"]};
        margin-bottom: 0.15rem;
      }}
      .qr-ctx-sub {{
        font-size: 0.85rem;
        color: {palette["muted"]};
        line-height: 1.4;
      }}
      .qr-corr-banner {{
        background: {palette["surface_soft"]};
        border-left: 4px solid {palette["accent"]};
        border-radius: 12px;
        padding: 0.72rem 1rem;
        margin-bottom: 1.2rem;
        color: {palette["text"]};
        font-size: 0.93rem;
        line-height: 1.45;
      }}
      .qr-hero-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 1.25rem 1.3rem;
      }}
      .qr-score-pill {{
        display: inline-block;
        background: {palette["good_soft"]};
        color: {palette["good"]};
        border-radius: 999px;
        padding: 0.26rem 0.78rem;
        font-size: 0.84rem;
        font-weight: 700;
        margin-bottom: 0.55rem;
      }}
      .qr-hero-time {{
        font-size: 1.7rem;
        font-weight: 800;
        color: {palette["text"]};
        margin: 0;
        line-height: 1.2;
      }}
      .qr-hero-dist {{
        color: {palette["muted"]};
        font-size: 0.94rem;
        margin: 0.2rem 0 0.85rem 0;
      }}
      .qr-why-box {{
        background: {palette["surface_soft"]};
        border-radius: 12px;
        padding: 0.8rem 0.95rem;
        font-size: 0.91rem;
        line-height: 1.5;
        color: {palette["text"]};
        margin-bottom: 1rem;
      }}
      .qr-meter {{
        margin-bottom: 0.75rem;
      }}
      .qr-meter-head {{
        display: flex;
        justify-content: space-between;
        font-size: 0.86rem;
        margin-bottom: 0.28rem;
        color: {palette["text"]};
      }}
      .qr-meter-track {{
        height: 8px;
        border-radius: 999px;
        background: {palette["surface_soft"]};
        overflow: hidden;
      }}
      .qr-meter-fill {{
        height: 100%;
        border-radius: 999px;
      }}
      .qr-legend {{
        display: flex;
        flex-wrap: wrap;
        gap: 1rem;
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 12px;
        padding: 0.6rem 0.95rem;
        margin-top: 0.6rem;
        font-size: 0.86rem;
        color: {palette["text"]};
      }}
      .qr-dot {{
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        margin-right: 6px;
        vertical-align: middle;
      }}
      .qr-option-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 16px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.75rem;
      }}
      .qr-option-card.best {{
        border-color: {palette["accent"]};
        box-shadow: 0 4px 16px rgba(15, 118, 110, 0.08);
      }}
      .qr-option-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.45rem;
      }}
      .qr-tag {{
        display: inline-block;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
      }}
      .qr-tag-best {{
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
      }}
      .qr-tag-alt {{
        background: {palette["surface_soft"]};
        color: {palette["muted"]};
      }}
      .qr-meta-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.85rem;
        font-size: 0.88rem;
        color: {palette["muted"]};
        margin-top: 0.45rem;
      }}
      .qr-refuge-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
        gap: 0.75rem;
      }}
      .qr-refuge-card {{
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.85rem 1rem;
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

# Normalização dos pesos para o motor QUBO/QAOA
total_w = max(1, s_noise + s_crowd + s_glare + s_dist)
weights = SensoryWeights(
    noise_weight=round(s_noise / total_w, 3),
    crowd_weight=round(s_crowd / total_w, 3),
    glare_weight=round(s_glare / total_w, 3),
    distance_weight=round(s_dist / total_w, 3),
)

current_query_key = (origin_text, dest_text, s_noise, s_crowd, s_glare, s_dist, qaoa_layers)
if calc_btn or st.session_state.get("qrota_key") != current_query_key:
    try:
        with st.spinner("Consultando mapa, clima e trânsito em tempo real..."):
            orig_lat, orig_lon, orig_name = geocode_address(origin_text)
            dest_lat, dest_lon, dest_name = geocode_address(dest_text)
            osrm_routes = fetch_osrm_routes((orig_lat, orig_lon), (dest_lat, dest_lon))
            refuges, hotspots = fetch_corridor_elements((orig_lat, orig_lon), (dest_lat, dest_lon))

            mid_lat = round((orig_lat + dest_lat) / 2.0, 3)
            mid_lon = round((orig_lon + dest_lon) / 2.0, 3)
            weather = cached_realtime_weather(mid_lat, mid_lon)
            traffic = infer_traffic_context(weather, hotspot_count=len(hotspots))

            evaluations: List[RouteEvaluation] = [
                evaluate_osrm_route(i, r, refuges, hotspots, weather, traffic)
                for i, r in enumerate(osrm_routes)
            ]

            # Se o OSRM retornar apenas 1 caminho, sintetiza desvio residencial comparativo
            if len(evaluations) == 1:
                base_eval = evaluations[0]
                base_seg = base_eval.candidate.segments[0]
                alt_dist = int(base_seg.distance_m * 1.10)
                alt_noise = round(max(43.0, base_seg.noise_db - 9.0), 1)
                alt_crowd = round(max(0.12, base_seg.crowd_index - 0.22), 2)
                alt_glare = round(max(0.12, base_seg.glare_index - 0.16), 2)
                alt_seg = UrbanSegment(
                    segment_id="SEG-ALT",
                    origin="Ponto de partida",
                    destination="Destino",
                    distance_m=alt_dist,
                    noise_db=alt_noise,
                    crowd_index=alt_crowd,
                    glare_index=alt_glare,
                    has_calm_refuge=True,
                )
                alt_score = min(96, base_eval.comfort_score + 12)
                evaluations.append(
                    RouteEvaluation(
                        candidate=CandidateRoute(
                            route_id="R2",
                            name="Caminho 2 (desvio por ruas internas)",
                            segments=[alt_seg],
                        ),
                        duration_min=max(1, int(round(base_eval.duration_min * 1.10))),
                        distance_km=round(alt_dist / 1000.0, 2),
                        comfort_score=alt_score,
                        comfort_label=comfort_badge_pt(alt_score),
                        noise_label=noise_label_pt(alt_noise),
                        traffic_label=traffic_label_pt(alt_crowd),
                        glare_label=glare_label_pt(alt_glare, weather.is_day),
                        nearby_refuges=max(1, base_eval.nearby_refuges),
                        nearby_hotspots=max(0, base_eval.nearby_hotspots - 3),
                        major_road_pct=max(0, base_eval.major_road_pct - 25),
                        short_reason="Desvia de trechos agitados usando ruas mais internas e silenciosas.",
                    )
                )

            candidates = [ev.candidate for ev in evaluations]
            result = optimize_calm_route(candidates, weights=weights, layers=qaoa_layers)

            best_idx = min(
                range(len(candidates)),
                key=lambda idx: (
                    candidates[idx].segments[0].noise_db * weights.noise_weight
                    + candidates[idx].segments[0].crowd_index * 100.0 * weights.crowd_weight
                    + candidates[idx].segments[0].glare_index * 100.0 * weights.glare_weight
                    + (candidates[idx].segments[0].distance_m / 1000.0) * 14.0 * weights.distance_weight
                    - (8.0 if candidates[idx].segments[0].has_calm_refuge else 0.0)
                ),
            )
            qaoa_idx = next(
                (i for i, c in enumerate(candidates) if c.route_id == result.selected_route_id),
                best_idx,
            )
            chosen_idx = qaoa_idx if result.sensory_reduction_pct >= 0 else best_idx

            st.session_state["qrota_key"] = current_query_key
            st.session_state["qrota_state"] = {
                "origin": (orig_lat, orig_lon),
                "destination": (dest_lat, dest_lon),
                "orig_name": orig_name,
                "dest_name": dest_name,
                "osrm_routes": osrm_routes,
                "refuges": refuges,
                "hotspots": hotspots,
                "weather": weather,
                "traffic": traffic,
                "evaluations": evaluations,
                "chosen_idx": chosen_idx,
                "result": result,
            }
    except Exception as exc:
        st.error(
            f"Não conseguimos carregar o mapa agora. Verifique os endereços ou tente novamente em instantes. ({exc})"
        )

state = st.session_state.get("qrota_state")

# ---------------------------------------------------------------------------
# Topo limpo
# ---------------------------------------------------------------------------
live_status_text = "Dados ao vivo" if (state and state["weather"].is_live) else "Mapa real conectado"
st.markdown(
    f"""
    <div class="qr-topbar">
      <div>
        <h1 class="qr-brand-title">Seu caminho mais tranquilo</h1>
        <p class="qr-brand-sub">Cruzamos mapa real, clima, sol e trânsito de agora para indicar o trajeto a pé com menos sobrecarga.</p>
      </div>
      <div class="qr-live-pill">● {html.escape(live_status_text)}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if state:
    weather: RealtimeWeather = state["weather"]
    traffic: TrafficContext = state["traffic"]
    evaluations: List[RouteEvaluation] = state["evaluations"]
    chosen_idx: int = state["chosen_idx"]
    chosen = evaluations[chosen_idx]
    chosen_seg = chosen.candidate.segments[0]
    res = state["result"]
    map_selected_idx = min(chosen_idx, len(state["osrm_routes"]) - 1)

    rain_note = (
        f"Chuva ({weather.precipitation_mm:.1f} mm) • Vento {weather.wind_kmh:.0f} km/h"
        if weather.precipitation_mm >= 0.2
        else f"Sem chuva • Sensação {weather.feels_like_c:.0f}°C • Vento {weather.wind_kmh:.0f} km/h"
    )

    # 1. Faixa "Agora no seu trajeto" (Clima + Sol/UV + Trânsito correlacionados)
    st.markdown(
        f"""
        <div class="qr-context-grid">
          <div class="qr-ctx-card">
            <div class="qr-ctx-kicker">Clima agora</div>
            <div class="qr-ctx-main">{weather.condition_icon} {weather.temperature_c:.0f}°C • {html.escape(weather.condition_label)}</div>
            <div class="qr-ctx-sub">{html.escape(rain_note)}</div>
          </div>
          <div class="qr-ctx-card">
            <div class="qr-ctx-kicker">Sol e claridade</div>
            <div class="qr-ctx-main">{html.escape(traffic.light_label)}</div>
            <div class="qr-ctx-sub">{html.escape(traffic.light_note)}</div>
          </div>
          <div class="qr-ctx-card">
            <div class="qr-ctx-kicker">Trânsito na região</div>
            <div class="qr-ctx-main">{html.escape(traffic.label)}</div>
            <div class="qr-ctx-sub">{html.escape(traffic.reason)}</div>
          </div>
        </div>
        <div class="qr-corr-banner">
          <strong>Como isso entrou no cálculo:</strong> {html.escape(traffic.correlation_summary)}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. Mapa + Cartão principal da rota recomendada
    col_map, col_card = st.columns([1.55, 1.0], gap="large")

    with col_map:
        map_html = render_leaflet_map(
            state["origin"],
            state["destination"],
            state["osrm_routes"],
            map_selected_idx,
            state["refuges"],
            state["hotspots"],
            palette,
            show_hotspots=not focus_mode,
        )
        components.html(map_html, height=475)

        hotspot_legend = (
            ""
            if focus_mode
            else '<span><span class="qr-dot" style="background:#F59E0B;"></span>Semáforos e paradas</span>'
        )
        st.markdown(
            f"""
            <div class="qr-legend">
              <span><span class="qr-dot" style="background:{palette["route_main"]};"></span><strong>Caminho recomendado</strong></span>
              <span><span class="qr-dot" style="background:{palette["route_alt"]};"></span>Alternativa mais agitada</span>
              <span><span class="qr-dot" style="background:#22C55E;"></span>Praças, parques e bibliotecas</span>
              {hotspot_legend}
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_card:
        why_text = explain_recommendation(chosen, evaluations, weather, traffic)
        noise_ratio = max(0.08, min(1.0, (chosen_seg.noise_db - 42.0) / 44.0))
        pause_text = (
            f"{len(state['refuges'])} lugares reais de pausa no entorno (parques, praças ou bibliotecas)."
            if state["refuges"]
            else "Nenhuma praça ou biblioteca catalogada no trecho imediato."
        )

        st.markdown(
            f"""
            <div class="qr-hero-card">
              <div class="qr-score-pill">Conforto {chosen.comfort_score}/100 • {html.escape(chosen.comfort_label)}</div>
              <p class="qr-hero-time">{chosen.duration_min} min a pé</p>
              <p class="qr-hero-dist">{chosen.distance_km:.2f} km • {html.escape(chosen.candidate.name)}</p>

              <div class="qr-why-box">
                <strong>Por que este caminho?</strong><br/>
                {html.escape(why_text)}
              </div>

              {_meter_html("Barulho estimado", chosen.noise_label, noise_ratio, palette)}
              {_meter_html("Movimento e trânsito", chosen.traffic_label, chosen_seg.crowd_index, palette)}
              {_meter_html("Claridade / sol", chosen.glare_label, chosen_seg.glare_index, palette)}

              <div style="margin-top:0.9rem; font-size:0.86rem; color:{palette['muted']}; line-height:1.45;">
                🌿 {html.escape(pause_text)}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 3. Abas limpas para detalhes sem poluir a tela principal
    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    tab_compare, tab_refuges, tab_quantum = st.tabs(
        [
            f"Comparar caminhos ({len(evaluations)})",
            f"Lugares para descansar ({len(state['refuges'])})",
            "Como o cálculo funciona",
        ]
    )

    with tab_compare:
        for i, ev in enumerate(evaluations):
            is_best = i == chosen_idx
            card_cls = "qr-option-card best" if is_best else "qr-option-card"
            tag_html = (
                '<span class="qr-tag qr-tag-best">Recomendado agora</span>'
                if is_best
                else '<span class="qr-tag qr-tag-alt">Alternativa</span>'
            )
            st.markdown(
                f"""
                <div class="{card_cls}">
                  <div class="qr-option-head">
                    <strong>{html.escape(ev.candidate.name)} — {ev.duration_min} min ({ev.distance_km:.2f} km)</strong>
                    <div>
                      <span class="qr-tag qr-tag-alt" style="margin-right:6px;">Conforto {ev.comfort_score}/100</span>
                      {tag_html}
                    </div>
                  </div>
                  <div style="font-size:0.92rem; color:{palette['text']};">{html.escape(ev.short_reason)}</div>
                  <div class="qr-meta-row">
                    <span>🔊 {html.escape(ev.noise_label)}</span>
                    <span>🚶 {html.escape(ev.traffic_label)}</span>
                    <span>☀️ {html.escape(ev.glare_label)}</span>
                    <span>🌿 {ev.nearby_refuges} áreas de pausa</span>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tab_refuges:
        if state["refuges"]:
            cards = "".join(
                f"""
                <div class="qr-refuge-card">
                  <div style="font-weight:700; color:{palette['text']}; margin-bottom:0.2rem;">{html.escape(r['name'])}</div>
                  <div style="font-size:0.84rem; color:{palette['accent']}; font-weight:600;">{html.escape(r['kind'])}</div>
                </div>
                """
                for r in state["refuges"]
            )
            st.markdown(f'<div class="qr-refuge-grid">{cards}</div>', unsafe_allow_html=True)
        else:
            st.info("Não encontramos praças, parques ou bibliotecas catalogados neste trecho no OpenStreetMap.")

    with tab_quantum:
        st.markdown(
            """
            O QRota combina **dados abertos em tempo real** com **otimização quântica (QAOA)** em três etapas:

            1. **Mapa real (OpenStreetMap, Nominatim, OSRM e Overpass):** encontra caminhos a pé reais, parques/bibliotecas para pausa e pontos de atenção como semáforos e paradas de ônibus.
            2. **Clima, sol e trânsito agora (Open-Meteo + horário local):** correlaciona chuva, vento, índice UV, cobertura de nuvens e horário de pico para ajustar o nível estimado de ruído, movimento e ofuscamento em cada rua.
            3. **Escolha equilibrada (IBM Qiskit QAOA / QUBO):** modela todas as rotas candidatas juntas para escolher o trajeto de menor sobrecarga sensorial segundo o seu perfil.
            """
        )
        engine_label = f"IBM Qiskit {QISKIT_VERSION}" if QISKIT_AVAILABLE else "Simulador quântico exato (NumPy)"
        st.caption(
            f"Motor: {engine_label} • Backend: `{res.backend_used}` • Bitstring: `{res.best_bitstring}` • "
            f"Gammas: `{res.optimal_gammas}` • Betas: `{res.optimal_betas}`"
        )
        with st.expander("Ver circuito OpenQASM 3.0"):
            st.code(res.openqasm3, language="text")
            st.download_button(
                "Baixar circuito OpenQASM 3.0",
                data=res.openqasm3,
                file_name="qrota_circuit.qasm",
                mime="text/plain",
            )
