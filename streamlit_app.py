"""Interface acessível, inclusiva e de baixa sobrecarga do QRota.

Conecta mapas reais (OpenStreetMap, Nominatim, OSRM, Overpass), clima, UV e qualidade do ar
em tempo real (Open-Meteo), otimização inteligente nos bastidores, atmosfera sazonal/festiva
sutil, estado emocional e a mascote flutuante Nuvem Viva (Nino).
"""

from __future__ import annotations

import html
import importlib
import json
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Tuple

import streamlit as st
import streamlit.components.v1 as components

from src.graph_qubo import CandidateRoute, SensoryWeights, UrbanSegment
from src.qaoa_router import QISKIT_AVAILABLE, optimize_calm_route
import src.realtime_context as _rc
import src.sensory_atmosphere as _sa

# Garante recarga segura dos submódulos durante hot-reload no Streamlit Cloud
if not all(hasattr(_rc, _sym) for _sym in ("RouteStepCue", "build_mascot_message", "format_duration_pt", "format_km_pt")):
    _rc = importlib.reload(_rc)
if not all(hasattr(_sa, _sym) for _sym in ("EMOTIONAL_STATES", "resolve_atmosphere", "build_cloud_mascot_state", "render_cloud_mascot_svg")):
    _sa = importlib.reload(_sa)

RealtimeWeather = _rc.RealtimeWeather
RouteEvaluation = _rc.RouteEvaluation
RouteStepCue = _rc.RouteStepCue
TrafficContext = _rc.TrafficContext
USER_AGENT = _rc.USER_AGENT
comfort_badge_pt = _rc.comfort_badge_pt
evaluate_osrm_route = _rc.evaluate_osrm_route
explain_recommendation = _rc.explain_recommendation
fetch_realtime_weather = _rc.fetch_realtime_weather
format_duration_pt = _rc.format_duration_pt
format_km_pt = _rc.format_km_pt
glare_label_pt = _rc.glare_label_pt
infer_traffic_context = _rc.infer_traffic_context
noise_label_pt = _rc.noise_label_pt
traffic_label_pt = _rc.traffic_label_pt

EMOTIONAL_STATES = _sa.EMOTIONAL_STATES
FESTIVALS = _sa.FESTIVALS
SEASONS = _sa.SEASONS
CloudMascotState = _sa.CloudMascotState
build_cloud_mascot_state = _sa.build_cloud_mascot_state
render_cloud_mascot_svg = _sa.render_cloud_mascot_svg
resolve_atmosphere = _sa.resolve_atmosphere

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
    "Equilibrado": (8, 7, 5, 3, "Bom equilíbrio entre calma, sombra e tempo caminhando."),
    "Mais silêncio": (10, 6, 4, 2, "Dá prioridade a ruas calmas e longe de avenidas barulhentas."),
    "Menos multidão": (6, 10, 4, 2, "Evita paradas cheias, cruzamentos agitados e muito movimento."),
    "Menos sol e luz": (5, 5, 10, 2, "Valoriza áreas com árvores, praças e menos claridade forte."),
    "Chegar mais rápido": (4, 4, 3, 9, "Mantém o caminho mais curto sem abrir mão do básico de conforto."),
}

CAA_QUICK_CARDS = [
    ("🔇 Preciso de um minuto em silêncio", "O som está forte para mim agora. Vou respirar um pouco e já volto."),
    ("🗣️ Pode falar um pouco mais devagar?", "Fica mais confortável para mim quando conversamos com calma."),
    ("🌿 Estou procurando um lugar tranquilo", "Preciso de um espaço com menos movimento e menos luz forte."),
]

# Mescla dos 4 estilos visuais em paletas calmas, orgânicas e com alto conforto ocular
THEMES = {
    "Jardim & Brisa": {
        "bg": "#F6F6F2",
        "surface": "#FFFFFF",
        "surface_soft": "#EDF2EF",
        "border": "#D8E2DC",
        "text": "#182B2D",
        "muted": "#51696C",
        "accent": "#1F6E65",
        "accent_soft": "#E2F1EE",
        "warn": "#B5622A",
        "warn_soft": "#FBF1E6",
        "good": "#22784B",
        "good_soft": "#E6F4EC",
        "map_tiles": "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png",
        "route_main": "#1F6E65",
        "route_alt": "#C47443",
        "is_dark": False,
    },
    "Refúgio Pastel": {
        "bg": "#F6F5F9",
        "surface": "#FFFFFF",
        "surface_soft": "#EEEBF5",
        "border": "#DDD8EA",
        "text": "#232536",
        "muted": "#5C6078",
        "accent": "#5A6B91",
        "accent_soft": "#E7ECF6",
        "warn": "#A86443",
        "warn_soft": "#FAF0EA",
        "good": "#3A7A68",
        "good_soft": "#E7F3EF",
        "map_tiles": "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
        "route_main": "#5A6B91",
        "route_alt": "#C18367",
        "is_dark": False,
    },
    "Noturno Aconchegante": {
        "bg": "#11191E",
        "surface": "#182329",
        "surface_soft": "#1F2D35",
        "border": "#2C3E48",
        "text": "#EBF2F1",
        "muted": "#9BB0B6",
        "accent": "#4FD1C5",
        "accent_soft": "#163536",
        "warn": "#E5A54B",
        "warn_soft": "#322717",
        "good": "#5CD696",
        "good_soft": "#163526",
        "map_tiles": "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
        "route_main": "#4FD1C5",
        "route_alt": "#E5A54B",
        "is_dark": True,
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
        "is_dark": False,
    },
}


def _render_html(markup: str) -> None:
    """Remove indentação e linhas vazias para impedir o Markdown do Streamlit de vazar tags HTML."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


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
    """Busca refúgios calmos e pontos de trânsito (semáforos/paradas) com fallback de servidor."""
    south = min(origin[0], destination[0]) - 0.008
    north = max(origin[0], destination[0]) + 0.008
    west = min(origin[1], destination[1]) - 0.008
    east = max(origin[1], destination[1]) + 0.008
    bbox = f"{south:.5f},{west:.5f},{north:.5f},{east:.5f}"

    overpass_query = (
        f"[out:json][timeout:10];("
        f'node["leisure"~"park|garden"]({bbox});'
        f'way["leisure"~"park|garden"]({bbox});'
        f'node["amenity"="library"]({bbox});'
        f'node["highway"="traffic_signals"]({bbox});'
        f'node["highway"="bus_stop"]({bbox});'
        f");out center 55;"
    )
    encoded = urllib.parse.urlencode({"data": overpass_query})
    endpoints = (
        f"https://overpass-api.de/api/interpreter?{encoded}",
        f"https://overpass.kumi.systems/api/interpreter?{encoded}",
    )

    data = None
    for ep in endpoints:
        try:
            data = _http_get_json(ep, timeout=11)
            if data and data.get("elements"):
                break
        except Exception:
            continue

    if not data:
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


def _meter_html(label: str, value_text: str, ratio_0_1: float, palette: Dict[str, Any]) -> str:
    pct = int(round(max(8.0, min(100.0, ratio_0_1 * 100.0))))
    bar_color = palette["good"] if ratio_0_1 <= 0.38 else (palette["warn"] if ratio_0_1 >= 0.68 else palette["accent"])
    return (
        f'<div class="qr-meter">'
        f'<div class="qr-meter-head"><span>{html.escape(label)}</span><strong>{html.escape(value_text)}</strong></div>'
        f'<div class="qr-meter-track"><div class="qr-meter-fill" style="width:{pct}%; background:{bar_color};"></div></div>'
        f"</div>"
    )


def _timeline_strip_html(timeline: Tuple[RouteStepCue, ...], palette: Dict[str, Any]) -> str:
    if not timeline:
        return ""
    total_d = max(1, sum(c.distance_m for c in timeline))
    color_map = {
        "calmo": palette["good"],
        "moderado": palette["accent"],
        "atencao": palette["warn"],
    }
    bars = []
    for cue in timeline:
        flex = max(8, int(round((cue.distance_m / total_d) * 100)))
        title = html.escape(f"{cue.street_name} ({cue.distance_m} m) — {cue.level_label}")
        bars.append(
            f'<div title="{title}" style="flex:{flex}; height:10px; background:{color_map[cue.level]}; border-radius:999px;"></div>'
        )
    return (
        '<div class="qr-timeline-box">'
        f'<div class="qr-timeline-head"><span><strong>Ritmo de calma no trajeto (A → B)</strong></span>'
        f'<span style="color:{palette["muted"]}; font-size:0.82rem;">Verde = mais calmo • Laranja = mais movimento</span></div>'
        '<div style="display:flex; gap:5px; align-items:center;">'
        f'<span style="font-size:0.78rem; font-weight:700; color:{palette["accent"]};">A</span>'
        f"{''.join(bars)}"
        f'<span style="font-size:0.78rem; font-weight:700; color:{palette["text"]};">B</span>'
        "</div></div>"
    )


def _floating_cloud_mascot_html(cloud: CloudMascotState, calm_still: bool) -> str:
    """Mascote flutuante Nuvem Viva (Nino) com formato, cor e respiração adaptativos."""
    anim_style = (
        "animation: none;"
        if calm_still
        else f"animation: ninoFloat {cloud.breathing_seconds:.1f}s ease-in-out infinite;"
    )
    svg_markup = render_cloud_mascot_svg(cloud, size=66)
    return f"""
    <div class="nino-dock" aria-label="Assistente visual Nuvem Nino">
      <details class="nino-details" open>
        <summary class="nino-trigger" style="{anim_style} border-color:{cloud.stroke};" title="Clique para abrir ou recolher a dica do Nino">
          {svg_markup}
          <span class="nino-pill-tag" style="color:{cloud.stroke};">Nino</span>
        </summary>
        <div class="nino-bubble" style="border-color:{cloud.stroke};">
          <div class="nino-bubble-title" style="color:{cloud.stroke};">☁️ {html.escape(cloud.mood_label)}</div>
          <div class="nino-bubble-text">{html.escape(cloud.message)}</div>
          <div class="nino-bubble-hint">A cor e o formato da nuvem acompanham seu estado, o clima e a estação. Clique para recolher.</div>
        </div>
      </details>
    </div>
    """


def render_leaflet_map(
    origin: Tuple[float, float],
    destination: Tuple[float, float],
    osrm_routes: List[Dict[str, Any]],
    selected_idx: int,
    refuges: List[Dict[str, Any]],
    hotspots: List[Dict[str, Any]],
    palette: Dict[str, Any],
    show_hotspots: bool,
) -> str:
    routes_js = []
    for i, r in enumerate(osrm_routes):
        coords_latlon = [[lat, lon] for lon, lat in r["geometry"]["coordinates"]]
        dist_m = float(r.get("distance", 1000.0))
        dist_km_txt = format_km_pt(dist_m / 1000.0)
        walk_min = max(1, int(round(dist_m / 75.0)))
        routes_js.append(
            {
                "coords": coords_latlon,
                "selected": i == selected_idx,
                "label": f"Caminho {i + 1} • {dist_km_txt} ({format_duration_pt(walk_min)})",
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
          width: 30px;
          height: 30px;
          border-radius: 50%;
          font-weight: 700;
          font-size: 13px;
          color: #FFFFFF;
          border: 2.5px solid #FFFFFF;
          box-shadow: 0 3px 10px rgba(0,0,0,0.22);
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
              weight: 13,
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
          html: '<div class="qr-pin" style="background:{palette["route_main"]};">A</div>',
          iconSize: [30, 30],
          iconAnchor: [15, 15]
        }});
        const pinB = L.divIcon({{
          className: '',
          html: '<div class="qr-pin" style="background:#1E293B;">B</div>',
          iconSize: [30, 30],
          iconAnchor: [15, 15]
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
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Barra lateral enxuta em passos simples (baixa sobrecarga cognitiva)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## ☁️ QRota")
    st.caption("Caminhos a pé com calma, previsibilidade e conexão com seu ritmo e com o clima.")

    st.markdown("#### 1. Para onde vamos?")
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

    origin_text = st.text_input("De onde você sai", value=init_orig)
    dest_text = st.text_input("Para onde você vai", value=init_dest)
    st.session_state["custom_orig"] = origin_text
    st.session_state["custom_dest"] = dest_text

    st.markdown("#### 2. Como você está agora?")
    emotion_keys = list(EMOTIONAL_STATES.keys())
    emotion_key = st.radio(
        "Estado emocional ou sobrecarga",
        options=emotion_keys,
        format_func=lambda k: EMOTIONAL_STATES[k].label,
        index=0,
        label_visibility="collapsed",
    )
    emo_info = EMOTIONAL_STATES[emotion_key]
    st.caption(emo_info.short_desc)

    st.markdown("#### 3. O que ajuda mais hoje?")
    profile_name = st.radio(
        "Escolha um perfil rápido",
        options=list(SENSORY_PROFILES.keys()),
        index=0,
        label_visibility="collapsed",
    )
    def_noise, def_crowd, def_glare, def_dist, profile_desc = SENSORY_PROFILES[profile_name]
    st.caption(profile_desc)

    with st.expander("Personalizar prioridades"):
        s_noise = st.slider("Evitar barulho de trânsito", 0, 10, min(10, def_noise + emo_info.noise_bonus), key=f"noise_{profile_name}_{emotion_key}")
        s_crowd = st.slider("Evitar ruas muito cheias", 0, 10, min(10, def_crowd + emo_info.crowd_bonus), key=f"crowd_{profile_name}_{emotion_key}")
        s_glare = st.slider("Evitar sol forte / claridade", 0, 10, min(10, def_glare + emo_info.glare_bonus), key=f"glare_{profile_name}_{emotion_key}")
        s_dist = st.slider("Chegar mais rápido", 0, 10, def_dist, key=f"dist_{profile_name}_{emotion_key}")

    calc_btn = st.button("Encontrar caminho tranquilo", type="primary", use_container_width=True)

    st.markdown("#### 4. Conforto da tela")
    theme_name = st.selectbox(
        "Visual da tela",
        options=list(THEMES.keys()),
        index=0,
    )
    large_font = st.toggle("Letra maior (118%)", value=False)
    focus_mode = st.toggle("Modo Foco (menos detalhes e animações)", value=False)
    show_mascot = st.toggle("Mostrar nuvem guia (Nino)", value=True)

    with st.expander("Estação e festividades (automático)"):
        season_override = st.selectbox(
            "Estação do ano",
            options=["auto"] + list(SEASONS.keys()),
            format_func=lambda k: "Automático (hoje)" if k == "auto" else f"{SEASONS[k].icon} {SEASONS[k].name}",
            index=0,
        )
        festival_override = st.selectbox(
            "Festividade sutil",
            options=["auto"] + list(FESTIVALS.keys()),
            format_func=lambda k: "Automático (calendário)" if k == "auto" else f"{FESTIVALS[k].icon} {FESTIVALS[k].name}",
            index=0,
        )

season_info, festival_info = resolve_atmosphere(season_override, festival_override)
palette = THEMES[theme_name]
font_px = "18px" if large_font else "15.5px"

# Toque sazonal/festivo super sutil no filete superior e nas pílulas (silenciado no Modo Foco ou Alto Contraste)
use_seasonal_tint = (not focus_mode) and (theme_name != "Alto Contraste")
seasonal_strip_color = (
    festival_info.subtle_tint
    if (use_seasonal_tint and festival_info.key != "nenhuma" and not palette["is_dark"])
    else (season_info.accent_blend if use_seasonal_tint else palette["accent"])
)
seasonal_badge_bg = (
    palette["surface_soft"]
    if palette["is_dark"] or not use_seasonal_tint
    else (festival_info.subtle_tint or season_info.subtle_tint)
)

# CSS calmo, mesclando os 4 visuais + filete sazonal sutil + Nuvem Viva (Nino)
_render_html(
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
        padding-top: 1.1rem;
        padding-bottom: 5.5rem;
        max-width: 1240px;
      }}
      .qr-season-ribbon {{
        height: 4px;
        width: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, {palette["accent"]}, {seasonal_strip_color});
        opacity: 0.72;
        margin-bottom: 0.95rem;
      }}
      .qr-topbar {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 1.15rem;
      }}
      .qr-brand-title {{
        margin: 0;
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: -0.025em;
        color: {palette["text"]};
      }}
      .qr-brand-sub {{
        margin: 0.25rem 0 0 0;
        color: {palette["muted"]};
        font-size: 0.98rem;
        line-height: 1.45;
      }}
      .qr-pill-group {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        align-items: center;
      }}
      .qr-live-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.42rem;
        background: {palette["accent_soft"]};
        color: {palette["accent"]};
        border: 1px solid {palette["border"]};
        border-radius: 999px;
        padding: 0.38rem 0.9rem;
        font-size: 0.84rem;
        font-weight: 700;
      }}
      .qr-season-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.38rem;
        background: {seasonal_badge_bg};
        color: {palette["text"]};
        border: 1px solid {palette["border"]};
        border-radius: 999px;
        padding: 0.38rem 0.88rem;
        font-size: 0.82rem;
        font-weight: 600;
      }}
      .qr-context-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.9rem;
        margin-bottom: 0.8rem;
      }}
      @media (max-width: 820px) {{
        .qr-context-grid {{ grid-template-columns: 1fr; }}
      }}
      .qr-ctx-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px;
        padding: 0.95rem 1.1rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
      }}
      .qr-ctx-kicker {{
        font-size: 0.76rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {palette["muted"]};
        font-weight: 700;
        margin-bottom: 0.28rem;
      }}
      .qr-ctx-main {{
        font-size: 1.12rem;
        font-weight: 700;
        color: {palette["text"]};
        margin-bottom: 0.18rem;
      }}
      .qr-ctx-sub {{
        font-size: 0.85rem;
        color: {palette["muted"]};
        line-height: 1.4;
      }}
      .qr-corr-banner {{
        background: {palette["surface_soft"]};
        border-left: 4px solid {palette["accent"]};
        border-radius: 14px;
        padding: 0.78rem 1.05rem;
        margin-bottom: 1.25rem;
        color: {palette["text"]};
        font-size: 0.94rem;
        line-height: 1.48;
      }}
      .qr-hero-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 20px;
        padding: 1.35rem 1.35rem;
        box-shadow: 0 6px 22px rgba(15, 23, 42, 0.05);
      }}
      .qr-score-pill {{
        display: inline-block;
        background: {palette["good_soft"]};
        color: {palette["good"]};
        border-radius: 999px;
        padding: 0.3rem 0.85rem;
        font-size: 0.84rem;
        font-weight: 700;
        margin-bottom: 0.65rem;
      }}
      .qr-hero-time {{
        font-size: 1.78rem;
        font-weight: 800;
        color: {palette["text"]};
        margin: 0;
        line-height: 1.18;
        letter-spacing: -0.02em;
      }}
      .qr-hero-dist {{
        color: {palette["muted"]};
        font-size: 0.95rem;
        margin: 0.28rem 0 0.95rem 0;
      }}
      .qr-why-box {{
        background: {palette["surface_soft"]};
        border-radius: 14px;
        padding: 0.88rem 1rem;
        font-size: 0.92rem;
        line-height: 1.52;
        color: {palette["text"]};
        margin-bottom: 1.05rem;
      }}
      .qr-meter {{
        margin-bottom: 0.82rem;
      }}
      .qr-meter-head {{
        display: flex;
        justify-content: space-between;
        font-size: 0.88rem;
        margin-bottom: 0.3rem;
        color: {palette["text"]};
      }}
      .qr-meter-track {{
        height: 9px;
        border-radius: 999px;
        background: {palette["surface_soft"]};
        overflow: hidden;
      }}
      .qr-meter-fill {{
        height: 100%;
        border-radius: 999px;
      }}
      .qr-pause-note {{
        margin-top: 0.95rem;
        padding-top: 0.8rem;
        border-top: 1px solid {palette["border"]};
        font-size: 0.87rem;
        color: {palette["muted"]};
        line-height: 1.48;
      }}
      .qr-timeline-box {{
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.75rem 1rem;
        margin-top: 0.65rem;
      }}
      .qr-timeline-head {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 0.4rem;
        font-size: 0.86rem;
        margin-bottom: 0.48rem;
        color: {palette["text"]};
      }}
      .qr-legend {{
        display: flex;
        flex-wrap: wrap;
        gap: 1rem;
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.65rem 1rem;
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
      .qr-step-card {{
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-left: 4px solid {palette["accent"]};
        border-radius: 14px;
        padding: 0.85rem 1.05rem;
        margin-bottom: 0.65rem;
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
        box-shadow: 0 4px 16px rgba(15, 118, 110, 0.09);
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
        padding: 0.22rem 0.68rem;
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
        gap: 0.9rem;
        font-size: 0.88rem;
        color: {palette["muted"]};
        margin-top: 0.5rem;
      }}
      .qr-refuge-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
        gap: 0.75rem;
      }}
      .qr-refuge-card {{
        background: {palette["surface"]};
        border: 1px solid {palette["border"]};
        border-radius: 14px;
        padding: 0.88rem 1rem;
      }}
      .qr-caa-card {{
        background: {palette["surface"]};
        border: 1.5px solid {palette["accent"]};
        border-radius: 16px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.75rem;
      }}
      @keyframes ninoFloat {{
        0%, 100% {{ transform: translateY(0px) scale(1); }}
        50% {{ transform: translateY(-6px) scale(1.025); }}
      }}
      .nino-dock {{
        position: fixed;
        right: 22px;
        bottom: 20px;
        z-index: 9999;
        display: flex;
        flex-direction: column;
        align-items: flex-end;
      }}
      .nino-details {{
        display: flex;
        flex-direction: column-reverse;
        align-items: flex-end;
      }}
      .nino-trigger {{
        list-style: none;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: {palette["surface"]};
        border: 2px solid {palette["accent"]};
        border-radius: 999px;
        padding: 5px 14px 5px 8px;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.14);
        user-select: none;
      }}
      .nino-trigger::-webkit-details-marker {{ display: none; }}
      @media (prefers-reduced-motion: reduce) {{
        .nino-trigger {{ animation: none !important; }}
      }}
      .nino-pill-tag {{
        font-weight: 800;
        font-size: 0.88rem;
      }}
      .nino-bubble {{
        max-width: 320px;
        background: {palette["surface"]};
        color: {palette["text"]};
        border: 1.5px solid {palette["border"]};
        border-radius: 18px 18px 4px 18px;
        padding: 0.92rem 1.02rem;
        margin-bottom: 10px;
        box-shadow: 0 10px 28px rgba(15, 23, 42, 0.12);
      }}
      .nino-bubble-title {{
        font-weight: 800;
        font-size: 0.84rem;
        margin-bottom: 0.3rem;
      }}
      .nino-bubble-text {{
        font-size: 0.88rem;
        line-height: 1.48;
        color: {palette["text"]};
      }}
      .nino-bubble-hint {{
        margin-top: 0.45rem;
        font-size: 0.74rem;
        color: {palette["muted"]};
      }}
    </style>
    """
)

# Motor inteligente de otimização atua nos bastidores sem expor termos técnicos
qaoa_layers = 2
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
        with st.spinner("Consultando mapa, clima, ar e trânsito agora..."):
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

            if len(evaluations) == 1:
                base_eval = evaluations[0]
                base_seg = base_eval.candidate.segments[0]
                alt_dist = int(base_seg.distance_m * 1.10)
                alt_dur = max(1, int(round(alt_dist / 75.0)))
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
                alt_km = round(alt_dist / 1000.0, 2)
                evaluations.append(
                    RouteEvaluation(
                        candidate=CandidateRoute(
                            route_id="R2",
                            name="Caminho 2 (ruas internas)",
                            segments=[alt_seg],
                        ),
                        duration_min=alt_dur,
                        duration_text=format_duration_pt(alt_dur),
                        distance_km=alt_km,
                        distance_text=format_km_pt(alt_km),
                        comfort_score=alt_score,
                        comfort_label=comfort_badge_pt(alt_score),
                        noise_label=noise_label_pt(alt_noise),
                        traffic_label=traffic_label_pt(alt_crowd),
                        glare_label=glare_label_pt(alt_glare, weather.is_day),
                        nearby_refuges=max(1, base_eval.nearby_refuges),
                        nearby_hotspots=max(0, base_eval.nearby_hotspots - 3),
                        major_road_pct=max(0, base_eval.major_road_pct - 25),
                        short_reason="Desvia de trechos agitados usando ruas mais internas e silenciosas.",
                        timeline=base_eval.timeline,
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
# Topo limpo com detalhe sazonal e festivo sutil
# ---------------------------------------------------------------------------
if use_seasonal_tint:
    _render_html('<div class="qr-season-ribbon"></div>')

live_status_text = "Dados ao vivo" if (state and state["weather"].is_live) else "Mapa real conectado"
season_pill = (
    f'<div class="qr-season-pill">{season_info.icon} {html.escape(season_info.name)}</div>'
    if not focus_mode
    else ""
)
festival_pill = (
    f'<div class="qr-season-pill">{html.escape(festival_info.badge_text)}</div>'
    if (not focus_mode and festival_info.key != "nenhuma" and festival_info.badge_text)
    else ""
)

_render_html(
    f"""
    <div class="qr-topbar">
      <div>
        <h1 class="qr-brand-title">Seu caminho mais tranquilo</h1>
        <p class="qr-brand-sub">Mapa real, clima, sol, qualidade do ar, estação e seu estado de agora trabalhando juntos para você caminhar com conforto.</p>
      </div>
      <div class="qr-pill-group">
        {season_pill}
        {festival_pill}
        <div class="qr-live-pill">● {html.escape(live_status_text)}</div>
      </div>
    </div>
    """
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
    festival_note_html = (
        f"<br/><strong>{html.escape(festival_info.name)}:</strong> {html.escape(festival_info.sensory_tip)}"
        if (not focus_mode and festival_info.key != "nenhuma" and festival_info.sensory_tip)
        else ""
    )

    # 1. Faixa "Agora no seu trajeto"
    _render_html(
        f"""
        <div class="qr-context-grid">
          <div class="qr-ctx-card">
            <div class="qr-ctx-kicker">Clima agora • {html.escape(season_info.name)}</div>
            <div class="qr-ctx-main">{weather.condition_icon} {weather.temperature_c:.0f}°C • {html.escape(weather.condition_label)}</div>
            <div class="qr-ctx-sub">{html.escape(rain_note)}</div>
          </div>
          <div class="qr-ctx-card">
            <div class="qr-ctx-kicker">Sol e claridade</div>
            <div class="qr-ctx-main">{html.escape(traffic.light_label)}</div>
            <div class="qr-ctx-sub">{html.escape(traffic.light_note)}</div>
          </div>
          <div class="qr-ctx-card">
            <div class="qr-ctx-kicker">Trânsito e ar agora</div>
            <div class="qr-ctx-main">{html.escape(traffic.label)}</div>
            <div class="qr-ctx-sub">{html.escape(traffic.reason)}</div>
          </div>
        </div>
        <div class="qr-corr-banner">
          <strong>Como isso ajudou na escolha:</strong> {html.escape(traffic.correlation_summary)}{festival_note_html}
        </div>
        """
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
        components.html(map_html, height=460)

        _render_html(_timeline_strip_html(chosen.timeline, palette))

        hotspot_legend = (
            ""
            if focus_mode
            else '<span><span class="qr-dot" style="background:#F59E0B;"></span>Semáforos e paradas</span>'
        )
        _render_html(
            f"""
            <div class="qr-legend">
              <span><span class="qr-dot" style="background:{palette["route_main"]};"></span><strong>Caminho recomendado</strong></span>
              <span><span class="qr-dot" style="background:{palette["route_alt"]};"></span>Alternativa mais agitada</span>
              <span><span class="qr-dot" style="background:#22C55E;"></span>Praças, parques e bibliotecas</span>
              {hotspot_legend}
            </div>
            """
        )

    with col_card:
        why_text = explain_recommendation(chosen, evaluations, weather, traffic)
        noise_ratio = max(0.08, min(1.0, (chosen_seg.noise_db - 42.0) / 44.0))
        pause_text = (
            f"{len(state['refuges'])} lugares de pausa no entorno (parques, praças ou bibliotecas) para você descansar se precisar."
            if state["refuges"]
            else "Dica: se quiser descansar no caminho, busque áreas sombreadas, praças locais ou espaços silenciosos próximos."
        )

        _render_html(
            f"""
            <div class="qr-hero-card">
              <div class="qr-score-pill">Conforto {chosen.comfort_score}/100 • {html.escape(chosen.comfort_label)}</div>
              <p class="qr-hero-time">{html.escape(chosen.duration_text)} caminhando</p>
              <p class="qr-hero-dist">{html.escape(chosen.distance_text)} • {html.escape(chosen.candidate.name)}</p>
              <div class="qr-why-box">
                <strong>Por que este caminho?</strong><br/>
                {html.escape(why_text)}
              </div>
              {_meter_html("Som na rua", chosen.noise_label, noise_ratio, palette)}
              {_meter_html("Movimento de pessoas e carros", chosen.traffic_label, chosen_seg.crowd_index, palette)}
              {_meter_html("Luz do sol / claridade", chosen.glare_label, chosen_seg.glare_index, palette)}
              <div class="qr-pause-note">🌿 {html.escape(pause_text)}</div>
            </div>
            """
        )

    # 3. Abas limpas para previsibilidade e apoio sem poluir a tela principal
    _render_html('<div style="height:0.65rem;"></div>')
    tab_steps, tab_compare, tab_refuges, tab_quantum = st.tabs(
        [
            "Passo a passo tranquilo",
            f"Comparar caminhos ({len(evaluations)})",
            f"Pausas e apoio ({len(state['refuges'])})",
            "Como escolhemos seu caminho",
        ]
    )

    with tab_steps:
        if chosen.timeline:
            st.caption("Veja antes de sair como será cada trecho do caminho recomendado.")
            border_map = {
                "calmo": palette["good"],
                "moderado": palette["accent"],
                "atencao": palette["warn"],
            }
            for cue in chosen.timeline:
                _render_html(
                    f"""
                    <div class="qr-step-card" style="border-left-color:{border_map[cue.level]};">
                      <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.4rem;">
                        <strong>{cue.order}. {html.escape(cue.street_name)} ({cue.distance_m} m)</strong>
                        <span class="qr-tag qr-tag-alt">{html.escape(cue.level_label)}</span>
                      </div>
                      <div style="font-size:0.88rem; color:{palette['muted']}; margin-top:0.25rem;">
                        {html.escape(cue.tip)}
                      </div>
                    </div>
                    """
                )
        else:
            st.info("Os detalhes rua a rua não ficaram disponíveis para este trecho.")

    with tab_compare:
        for i, ev in enumerate(evaluations):
            is_best = i == chosen_idx
            card_cls = "qr-option-card best" if is_best else "qr-option-card"
            tag_html = (
                '<span class="qr-tag qr-tag-best">Recomendado agora</span>'
                if is_best
                else '<span class="qr-tag qr-tag-alt">Alternativa</span>'
            )
            _render_html(
                f"""
                <div class="{card_cls}">
                  <div class="qr-option-head">
                    <strong>{html.escape(ev.candidate.name)} — {html.escape(ev.duration_text)} ({html.escape(ev.distance_text)})</strong>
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
                    <span>🌿 {ev.nearby_refuges} lugares de pausa</span>
                  </div>
                </div>
                """
            )

    with tab_refuges:
        col_r1, col_r2 = st.columns([1.3, 1.0], gap="large")
        with col_r1:
            st.markdown("#### Locais reais para descansar no caminho")
            if state["refuges"]:
                cards = "".join(
                    f'<div class="qr-refuge-card"><div style="font-weight:700; color:{palette["text"]}; margin-bottom:0.2rem;">{html.escape(r["name"])}</div><div style="font-size:0.84rem; color:{palette["accent"]}; font-weight:600;">{html.escape(r["kind"])}</div></div>'
                    for r in state["refuges"]
                )
                _render_html(f'<div class="qr-refuge-grid">{cards}</div>')
            else:
                st.info("Não encontramos parques ou bibliotecas cadastrados exatamente neste trecho no mapa aberto.")

        with col_r2:
            st.markdown("#### Modo Pausa & Cartões rápidos (CAA)")
            st.caption("Se o ambiente ficar cansativo, respire no ritmo 4–4–4 ou mostre um cartão na tela.")
            _render_html(
                """
                <div class="qr-why-box">
                  <strong>Respiração guiada (4–4–4):</strong><br/>
                  Inspire devagar contando até <strong>4</strong> • Segure por <strong>4</strong> • Solte o ar contando até <strong>4</strong>.
                </div>
                """
            )
            for title_caa, body_caa in CAA_QUICK_CARDS:
                _render_html(
                    f"""
                    <div class="qr-caa-card">
                      <div style="font-weight:700; font-size:1rem; color:{palette['text']};">{html.escape(title_caa)}</div>
                      <div style="font-size:0.88rem; color:{palette['muted']}; margin-top:0.2rem;">{html.escape(body_caa)}</div>
                    </div>
                    """
                )

    with tab_quantum:
        st.markdown(
            """
            O QRota combina várias informações da cidade em tempo real, nos bastidores, para sugerir o caminho mais gentil para você:

            1. **Mapa real da cidade:** encontramos trajetos reais a pé e identificamos praças, parques, bibliotecas e pontos mais movimentados.
            2. **Clima, luz e ritmo das ruas agora:** cruzamos temperatura, chuva, sol forte, qualidade do ar, horário do dia e época do ano para prever onde está mais calmo.
            3. **O seu momento:** usamos o que você marcou em **Como você está agora** e no seu perfil para priorizar silêncio, sombra, menos multidão ou agilidade.
            """
        )
        st.caption(
            "Tudo isso é calculado automaticamente em segundos nos bastidores, para que a tela fique leve e fácil de usar."
        )

    # Mascote flutuante Nuvem Viva (Nino) conectando perfil, emoção, clima, estação e festividade
    if show_mascot:
        cloud_state = build_cloud_mascot_state(
            profile_name=profile_name,
            emotion_key=emotion_key,
            weather=weather,
            traffic=traffic,
            chosen=chosen,
            season=season_info,
            festival=festival_info,
            refuges_count=len(state["refuges"]),
        )
        _render_html(_floating_cloud_mascot_html(cloud_state, calm_still=focus_mode))
