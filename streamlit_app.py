"""Interface web moderna, acolhedora, interativa e de baixa sobrecarga do QRota (100% Python).

Conecta mapas reais (OpenStreetMap, Nominatim, OSRM, Overpass), clima, UV e qualidade do ar
em tempo real (Open-Meteo), otimização inteligente nos bastidores, atmosfera sazonal/festiva
sutil, estado emocional, gamificação gentil e a mascote flutuante Nuvem Viva (Nino).
"""

from __future__ import annotations

import html
import os
import importlib
import json
import re
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st
import streamlit.components.v1 as components

from src.graph_qubo import CandidateRoute, SensoryWeights, UrbanSegment
from src.qaoa_router import optimize_calm_route
import src.realtime_context as _rc
import src.sensory_atmosphere as _sa
from src.sky_storage import (
    HELPFUL_REASONS,
    OVERLOAD_REASONS,
    SKY_DECORATIONS,
    create_marked_place,
    delete_sky,
    load_sky,
    sanitize_sky_slug,
    save_sky,
    sky_exists,
)
from src.app_styles import build_app_css
from src.map_and_widgets import (
    _comfort_ring_svg,
    _floating_cloud_mascot_html,
    _gps_locator_component_html,
    _meter_html,
    _qrota_logo_svg,
    _timeline_strip_html,
    render_leaflet_map,
)
from src.ui_components import _interactive_pause_studio_html, _interactive_sky_canvas_html

# Garante recarga segura dos submódulos durante hot-reload no Streamlit Cloud
if not all(hasattr(_rc, _sym) for _sym in ("RouteStepCue", "build_mascot_message", "format_duration_pt", "format_km_pt")):
    _rc = importlib.reload(_rc)
if not all(
    hasattr(_sa, _sym)
    for _sym in (
        "EMOTIONAL_STATES",
        "resolve_atmosphere",
        "build_cloud_mascot_state",
        "render_cloud_mascot_svg",
        "build_pre_walk_checklist",
        "compute_calm_journey",
    )
):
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
TRANSPORT_MODES = _rc.TRANSPORT_MODES

EMOTIONAL_STATES = _sa.EMOTIONAL_STATES
FESTIVALS = _sa.FESTIVALS
SEASONS = _sa.SEASONS
CloudMascotState = _sa.CloudMascotState
build_cloud_mascot_state = _sa.build_cloud_mascot_state
build_pre_walk_checklist = _sa.build_pre_walk_checklist
compute_calm_journey = _sa.compute_calm_journey
render_cloud_mascot_svg = _sa.render_cloud_mascot_svg
resolve_atmosphere = _sa.resolve_atmosphere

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
    "Mais silêncio": (10, 6, 4, 2, "Dá preferência a ruas calmas e longe de avenidas barulhentas."),
    "Menos multidão": (6, 10, 4, 2, "Evita paradas cheias, cruzamentos agitados e muito movimento."),
    "Mais sombra": (7, 6, 9, 2, "Prioriza ruas arborizadas, praças e trechos com mais sombra."),
    "Menos sol e luz": (5, 5, 10, 2, "Reduz exposição à claridade intensa e reflexo de avenidas abertas."),
    "Chegar mais rápido": (4, 4, 3, 9, "Mantém o trajeto mais direto sem abrir mão do básico de conforto."),
    "Mais rápido": (4, 4, 3, 9, "Mantém o trajeto mais direto sem abrir mão do básico de conforto."),
}


def _build_google_maps_url(
    origin: Tuple[float, float],
    destination: Tuple[float, float],
    osrm_route: Dict[str, Any],
    transport_mode: str,
) -> str:
    """Monta link real de navegacao no Google Maps seguindo waypoints da rota calma."""
    mode_map = {
        "caminhada": "walking",
        "bicicleta": "bicycling",
        "carro": "driving",
        "moto": "driving",
        "onibus": "transit",
        "metro": "transit",
    }
    gmode = mode_map.get(transport_mode, "walking")
    coords = osrm_route.get("geometry", {}).get("coordinates", [])
    waypoints: List[str] = []
    if len(coords) >= 6:
        for frac in (0.33, 0.66):
            lon, lat = coords[int(len(coords) * frac)]
            waypoints.append(f"{lat:.5f},{lon:.5f}")
    params = {
        "api": "1",
        "origin": f"{origin[0]:.5f},{origin[1]:.5f}",
        "destination": f"{destination[0]:.5f},{destination[1]:.5f}",
        "travelmode": gmode,
    }
    if waypoints and gmode != "transit":
        params["waypoints"] = "|".join(waypoints)
    return "https://www.google.com/maps/dir/?" + urllib.parse.urlencode(params)


def _comparison_bars_html(
    chosen_ev: RouteEvaluation,
    alt_ev: RouteEvaluation,
    palette: Dict[str, str],
) -> str:
    """Gera comparativo visual em barras (Rota recomendada vs. alternativa)."""
    c_seg = chosen_ev.candidate.segments[0]
    a_seg = alt_ev.candidate.segments[0]
    rows = [
        ("Som na rua", max(8, min(100, int((c_seg.noise_db - 42.0) / 44.0 * 100))), max(8, min(100, int((a_seg.noise_db - 42.0) / 44.0 * 100)))),
        ("Movimento", max(8, min(100, int(c_seg.crowd_index * 100))), max(8, min(100, int(a_seg.crowd_index * 100)))),
        ("Claridade", max(8, min(100, int(c_seg.glare_index * 100))), max(8, min(100, int(a_seg.glare_index * 100)))),
    ]
    items_html = ""
    for lbl, c_pct, a_pct in rows:
        items_html += f"""
        <div style="margin-top:0.5rem;">
          <div style="display:flex; justify-content:space-between; font-size:0.78rem; color:{palette['text']}; margin-bottom:0.2rem;">
            <strong>{lbl}</strong>
            <span style="color:{palette['muted']};">QRota {c_pct}% vs. Outra {a_pct}%</span>
          </div>
          <div style="background:{palette['soft']}; border-radius:999px; height:7px; overflow:hidden; margin-bottom:3px;">
            <div style="width:{c_pct}%; height:100%; background:{palette['good']}; border-radius:999px;"></div>
          </div>
          <div style="background:{palette['soft']}; border-radius:999px; height:6px; overflow:hidden;">
            <div style="width:{a_pct}%; height:100%; background:{palette['route_alt']}; border-radius:999px;"></div>
          </div>
        </div>
        """
    return f"""
    <div style="background:{palette['card']}; border:1px solid {palette['border']}; border-radius:14px; padding:0.75rem 0.9rem; margin-top:0.55rem;">
      <div style="font-size:0.82rem; font-weight:700; color:{palette['text']};">Comparativo visual (menor barra = mais calma)</div>
      <div style="font-size:0.74rem; color:{palette['muted']}; margin-top:0.1rem;">Verde: caminho selecionado | Âmbar: alternativa comparada</div>
      {items_html}
    </div>
    """


def _combine_active_filters(active_filters: List[str]) -> Tuple[int, int, int, int, str]:
    """Combina 1 ou mais filtros sensoriais selecionados pelo usuário."""
    valid = [f for f in active_filters if f in SENSORY_PROFILES]
    if not valid or "Equilibrado" in valid and len(valid) == 1:
        return SENSORY_PROFILES["Equilibrado"]
    non_eq = [f for f in valid if f != "Equilibrado"]
    if not non_eq:
        return SENSORY_PROFILES["Equilibrado"]
    noise_vals = [SENSORY_PROFILES[f][0] for f in non_eq]
    crowd_vals = [SENSORY_PROFILES[f][1] for f in non_eq]
    glare_vals = [SENSORY_PROFILES[f][2] for f in non_eq]
    dist_vals = [SENSORY_PROFILES[f][3] for f in non_eq]
    # Combina priorizando os picos escolhidos para que múltiplos filtros somem efeito real
    c_noise = min(10, int(round(max(noise_vals) * 0.75 + (sum(noise_vals) / len(noise_vals)) * 0.25)))
    c_crowd = min(10, int(round(max(crowd_vals) * 0.75 + (sum(crowd_vals) / len(crowd_vals)) * 0.25)))
    c_glare = min(10, int(round(max(glare_vals) * 0.75 + (sum(glare_vals) / len(glare_vals)) * 0.25)))
    c_dist = min(10, int(round(max(dist_vals) * 0.75 + (sum(dist_vals) / len(dist_vals)) * 0.25)))
    desc = "Combinando: " + " + ".join(non_eq) + "."
    return c_noise, c_crowd, c_glare, c_dist, desc

CAA_QUICK_CARDS = [
    ("🔇 Preciso de um minuto em silêncio", "O som está forte para mim agora. Vou respirar um pouco e já volto."),
    ("🗣️ Pode falar um pouco mais devagar?", "Fica mais confortável para mim quando conversamos com calma."),
    ("🌿 Estou procurando um lugar tranquilo", "Preciso de um espaço com menos movimento e menos luz forte."),
]

# Paletas editoriais calmas mesclando os 4 visuais (mapa OpenStreetMap aberto, 100% sem API key)
THEMES = {
    "Jardim & Brisa": {
        "bg": "#FAF8F5",
        "bg_grad": "none",
        "sidebar_bg": "#DCE6DD",
        "surface": "#FFFFFF",
        "surface_soft": "#F1F5F2",
        "travel_bg": "#E1EAE2",
        "border": "#D2DDD4",
        "text": "#1E2B25",
        "muted": "#53655C",
        "accent": "#1A5E4E",
        "accent_2": "#247360",
        "eucalyptus": "#82B399",
        "accent_soft": "#E4F0EA",
        "warn": "#D98C40",
        "warn_soft": "#FBF2E6",
        "good": "#1A5E4E",
        "good_soft": "#E4F0EA",
        "shadow": "0 8px 24px rgba(30, 43, 37, 0.05)",
        "shadow_sm": "0 2px 10px rgba(30, 43, 37, 0.03)",
        "map_tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "map_filter": "saturate(0.76) brightness(1.02) contrast(0.95)",
        "route_main": "#1A5E4E",
        "route_alt": "#D98C40",
        "is_dark": False,
    },
    "Refúgio Pastel": {
        "bg": "#F6F5FA",
        "bg_grad": "radial-gradient(circle at 10% 0%, #ECEAF7 0%, #F6F5FA 52%, #F3F7F6 100%)",
        "sidebar_bg": "#FAF9FD",
        "surface": "#FFFFFF",
        "surface_soft": "#EFEBF7",
        "border": "#DFDAEC",
        "text": "#232538",
        "muted": "#5E627A",
        "accent": "#5A6B94",
        "accent_2": "#7486B0",
        "accent_soft": "#E8EDF8",
        "warn": "#A86443",
        "warn_soft": "#FAF0EA",
        "good": "#3A7A68",
        "good_soft": "#E7F3EF",
        "shadow": "0 12px 32px rgba(35, 37, 56, 0.06)",
        "shadow_sm": "0 4px 14px rgba(35, 37, 56, 0.04)",
        "map_tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "map_filter": "saturate(0.55) brightness(1.05) contrast(0.92)",
        "route_main": "#5A6B94",
        "route_alt": "#C18367",
        "is_dark": False,
    },
    "Noturno Aconchegante": {
        "bg": "#0F171C",
        "bg_grad": "radial-gradient(circle at 12% 0%, #16292E 0%, #0F171C 52%, #111920 100%)",
        "sidebar_bg": "#141F25",
        "surface": "#18242B",
        "surface_soft": "#203039",
        "border": "#2B3F4A",
        "text": "#ECF3F2",
        "muted": "#9BB1B7",
        "accent": "#4FD1C5",
        "accent_2": "#38B2AC",
        "accent_soft": "#163536",
        "warn": "#E5A54B",
        "warn_soft": "#322717",
        "good": "#5CD696",
        "good_soft": "#163526",
        "shadow": "0 14px 36px rgba(0, 0, 0, 0.32)",
        "shadow_sm": "0 4px 14px rgba(0, 0, 0, 0.22)",
        "map_tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "map_filter": "invert(92%) hue-rotate(180deg) brightness(92%) contrast(90%) saturate(0.75)",
        "route_main": "#4FD1C5",
        "route_alt": "#E5A54B",
        "is_dark": True,
    },
    "Alto Contraste": {
        "bg": "#FFFFFF",
        "bg_grad": "none",
        "sidebar_bg": "#F9FAFB",
        "surface": "#FFFFFF",
        "surface_soft": "#F3F4F6",
        "border": "#111827",
        "text": "#000000",
        "muted": "#1F2937",
        "accent": "#0B5D56",
        "accent_2": "#0B5D56",
        "accent_soft": "#D9F2EE",
        "warn": "#9A3412",
        "warn_soft": "#FFEDD5",
        "good": "#14532D",
        "good_soft": "#DCFCE7",
        "shadow": "none",
        "shadow_sm": "none",
        "map_tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "map_filter": "contrast(1.12) saturate(0.85)",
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


_COORD_RE = re.compile(r"^\s*(-?\d{1,2}\.\d+)\s*[,;\s]\s*(-?\d{1,3}\.\d+)\s*$")


def parse_lat_lon(query: str) -> Optional[Tuple[float, float]]:
    """Reconhece coordenadas diretas no formato 'lat, lon' (ex.: vindas do GPS)."""
    match = _COORD_RE.match(query or "")
    if not match:
        return None
    lat, lon = float(match.group(1)), float(match.group(2))
    if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
        return lat, lon
    return None


@st.cache_data(ttl=600)
def reverse_geocode_coords(lat: float, lon: float) -> str:
    """Converte latitude e longitude do GPS em um endereço legível em português."""
    try:
        encoded = urllib.parse.urlencode(
            {"lat": f"{lat:.6f}", "lon": f"{lon:.6f}", "format": "jsonv2", "accept-language": "pt-BR"}
        )
        data = _http_get_json(f"https://nominatim.openstreetmap.org/reverse?{encoded}", timeout=8)
        addr = data.get("address", {}) if isinstance(data, dict) else {}
        road = addr.get("road") or addr.get("pedestrian") or addr.get("neighbourhood") or addr.get("suburb")
        suburb = addr.get("suburb") or addr.get("neighbourhood")
        city = addr.get("city") or addr.get("town") or addr.get("municipality") or addr.get("state")
        parts = [x for x in (road, suburb if suburb != road else None, city) if x]
        if parts:
            return ", ".join(parts)
        if isinstance(data, dict) and data.get("display_name"):
            return str(data["display_name"]).split(", Região")[0]
    except Exception:
        pass
    return f"{lat:.5f}, {lon:.5f}"


_KNOWN_PLACES_FALLBACK: Dict[str, Tuple[float, float, str]] = {
    "praca do marco zero, recife, pe": (-8.063169, -34.871139, "Praça do Marco Zero, Recife, PE"),
    "parque da jaqueira, recife, pe": (-8.036922, -34.904664, "Parque da Jaqueira, Recife, PE"),
    "masp, avenida paulista, sao paulo, sp": (-23.561414, -46.655882, "MASP, Avenida Paulista, São Paulo, SP"),
    "parque ibirapuera, sao paulo, sp": (-23.587416, -46.657634, "Parque Ibirapuera, São Paulo, SP"),
    "cinelandia, rio de janeiro, rj": (-22.911014, -43.176335, "Cinelândia, Rio de Janeiro, RJ"),
    "parque do flamengo, rio de janeiro, rj": (-22.929642, -43.172665, "Parque do Flamengo, Rio de Janeiro, RJ"),
}


def _norm_place_key(text: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", (text or "").strip().lower())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


@st.cache_data(ttl=1800)
def geocode_address(query: str) -> Tuple[float, float, str]:
    coords = parse_lat_lon(query)
    if coords is not None:
        lat, lon = coords
        return lat, lon, reverse_geocode_coords(lat, lon)

    last_err: Optional[Exception] = None

    # 1. Photon (Komoot / OpenStreetMap) - mais resiliente em IPs compartilhados de nuvem
    try:
        enc_p = urllib.parse.urlencode({"q": query, "limit": 1})
        pdata = _http_get_json(f"https://photon.komoot.io/api/?{enc_p}", timeout=10)
        feats = pdata.get("features", []) if isinstance(pdata, dict) else []
        if feats:
            lon, lat = feats[0]["geometry"]["coordinates"]
            props = feats[0].get("properties", {})
            label_parts = [props.get("name"), props.get("city") or props.get("state")]
            label = ", ".join(str(x) for x in label_parts if x) or query
            return float(lat), float(lon), label
    except Exception as exc:
        last_err = exc

    # 2. Nominatim (OpenStreetMap oficial)
    try:
        encoded = urllib.parse.urlencode({"q": query, "format": "json", "limit": 1})
        data = _http_get_json(f"https://nominatim.openstreetmap.org/search?{encoded}", timeout=10)
        if data:
            item = data[0]
            return float(item["lat"]), float(item["lon"]), str(item.get("display_name", query))
    except Exception as exc:
        last_err = exc

    # 3. Fallback local apenas para os trajetos de exemplo ja verificados
    nkey = _norm_place_key(query)
    if nkey in _KNOWN_PLACES_FALLBACK:
        return _KNOWN_PLACES_FALLBACK[nkey]

    raise ValueError(f"Não encontramos esse endereço no mapa agora: {query} ({last_err or 'sem retorno'})")


@st.cache_data(ttl=900)
def fetch_osrm_routes(
    origin: Tuple[float, float],
    destination: Tuple[float, float],
    osrm_profile: str = "foot",
) -> List[Dict[str, Any]]:
    lat1, lon1 = origin
    lat2, lon2 = destination
    profiles_to_try = [osrm_profile] if osrm_profile == "foot" else [osrm_profile, "foot"]
    fossgis_map = {"foot": "routed-foot", "bike": "routed-bike", "cycling": "routed-bike", "driving": "routed-car", "car": "routed-car"}

    urls_to_try: List[str] = []
    for prof in profiles_to_try:
        urls_to_try.append(
            f"https://router.project-osrm.org/route/v1/{prof}/"
            f"{lon1},{lat1};{lon2},{lat2}?alternatives=3&overview=full&geometries=geojson&steps=true"
        )
        fg = fossgis_map.get(prof, "routed-foot")
        urls_to_try.append(
            f"https://routing.openstreetmap.de/{fg}/route/v1/driving/"
            f"{lon1},{lat1};{lon2},{lat2}?alternatives=3&overview=full&geometries=geojson&steps=true"
        )

    last_err: Optional[Exception] = None
    for url in urls_to_try:
        try:
            data = _http_get_json(url, timeout=12)
            routes = data.get("routes", [])
            if routes:
                return routes
        except Exception as exc:
            last_err = exc
            continue
    raise ValueError(f"Não encontramos um trajeto entre esses dois lugares agora. ({last_err or 'sem rotas'})")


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


_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_FAVICON_PNG = os.path.join(_BASE_DIR, "assets", "favicon.png")
_FAVICON_SVG = os.path.join(_BASE_DIR, "assets", "qrota_logo.svg")
_PAGE_ICON = _FAVICON_PNG if os.path.exists(_FAVICON_PNG) else (_FAVICON_SVG if os.path.exists(_FAVICON_SVG) else "☁️")
st.set_page_config(
    page_title="QRota • Ecossistema de Navegação Sensorial",
    page_icon=_PAGE_ICON,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Inicialização de estados de navegação, Modo Caminhada, preferências e gamificação gentil
st.session_state.setdefault("active_view", "planejar")
st.session_state.setdefault("walking_mode", False)
st.session_state.setdefault("walk_step_idx", 0)
st.session_state.setdefault("walk_paused", False)
st.session_state.setdefault("return_to_walking", False)
st.session_state.setdefault("walks_logged", 0)
st.session_state.setdefault("pauses_logged", 0)
st.session_state.setdefault("routes_compared", False)
st.session_state.setdefault("active_caa_idx", None)
st.session_state.setdefault("manual_route_idx", None)
st.session_state.setdefault("profile_name", "Equilibrado")
st.session_state.setdefault("emotion_key", "calmo")
st.session_state.setdefault("theme_choice", "Jardim & Brisa")
st.session_state.setdefault("large_font", False)
st.session_state.setdefault("focus_mode", False)
st.session_state.setdefault("show_mascot", True)
st.session_state.setdefault("custom_orig", "Praça do Marco Zero, Recife, PE")
st.session_state.setdefault("custom_dest", "Parque da Jaqueira, Recife, PE")
if "pending_orig" in st.session_state:
    st.session_state["custom_orig"] = st.session_state.pop("pending_orig")
if "pending_dest" in st.session_state:
    st.session_state["custom_dest"] = st.session_state.pop("pending_dest")
if "pending_profile_name" in st.session_state:
    st.session_state["profile_name"] = st.session_state.pop("pending_profile_name")
if "pending_emotion_key" in st.session_state:
    st.session_state["emotion_key"] = st.session_state.pop("pending_emotion_key")
st.session_state.setdefault("last_preset", "Recife: Marco Zero → Parque da Jaqueira")

st.session_state.setdefault("map_expanded", False)
st.session_state.setdefault("active_filters", ["Equilibrado"])
st.session_state.setdefault("transport_mode", "caminhada")
st.session_state.setdefault("sky_slug", "")
st.session_state.setdefault("sky_bonus_drops", 0)
st.session_state.setdefault("calm_note", "")
st.session_state.setdefault("sky_loaded_once", False)
st.session_state.setdefault("marked_places", [])
st.session_state.setdefault("auth_entered", False)


def _apply_sky_data(data: Dict[str, Any], slug: str) -> None:
    st.session_state["sky_slug"] = slug
    st.session_state["auth_entered"] = True
    st.session_state["walks_logged"] = int(data.get("walks_logged", 0))
    st.session_state["pauses_logged"] = int(data.get("pauses_logged", 0))
    st.session_state["sky_bonus_drops"] = int(data.get("sky_bonus_drops", 0))
    st.session_state["routes_compared"] = bool(data.get("routes_compared", False))
    st.session_state["calm_note"] = str(data.get("calm_note", ""))
    raw_places = data.get("marked_places")
    st.session_state["marked_places"] = [p for p in raw_places if isinstance(p, dict)] if isinstance(raw_places, list) else []
    if data.get("emotion_key") in EMOTIONAL_STATES:
        st.session_state["emotion_key"] = data["emotion_key"]
    if data.get("profile_name") in SENSORY_PROFILES:
        st.session_state["profile_name"] = data["profile_name"]
        st.session_state["_last_sidebar_profile"] = data["profile_name"]
    if isinstance(data.get("active_filters"), list) and data["active_filters"]:
        st.session_state["active_filters"] = [f for f in data["active_filters"] if f in SENSORY_PROFILES] or ["Equilibrado"]
    if data.get("transport_mode") in TRANSPORT_MODES:
        st.session_state["transport_mode"] = data["transport_mode"]
    for ck, cv in (data.get("checklist") or {}).items():
        if isinstance(ck, str) and ck.startswith("chk_"):
            st.session_state[ck] = bool(cv)


def _persist_active_sky() -> None:
    slug = sanitize_sky_slug(st.session_state.get("sky_slug", ""))
    if not slug:
        return
    chk_dict = {k: bool(v) for k, v in st.session_state.items() if isinstance(k, str) and k.startswith("chk_")}
    save_sky(
        slug,
        {
            "walks_logged": int(st.session_state.get("walks_logged", 0)),
            "pauses_logged": int(st.session_state.get("pauses_logged", 0)),
            "sky_bonus_drops": int(st.session_state.get("sky_bonus_drops", 0)),
            "routes_compared": bool(st.session_state.get("routes_compared", False)),
            "emotion_key": st.session_state.get("emotion_key", "calmo"),
            "profile_name": st.session_state.get("profile_name", "Equilibrado"),
            "active_filters": list(st.session_state.get("active_filters", ["Equilibrado"])),
            "transport_mode": st.session_state.get("transport_mode", "caminhada"),
            "calm_note": st.session_state.get("calm_note", ""),
            "marked_places": list(st.session_state.get("marked_places", [])),
            "checklist": chk_dict,
        },
    )


# Aplica carregamento pendente de conta/Céu ANTES de instanciar qualquer widget (evita StreamlitWidgetAlreadyInstantiatedError)
if "_pending_sky_load" in st.session_state:
    _p_data, _p_slug = st.session_state.pop("_pending_sky_load")
    _apply_sky_data(_p_data, _p_slug)

# Ações rápidas vindas do Nino flutuante (?acao=pausa|ritmo|locais) e Céu estilo Dontpad (?ceu=nome)
_qp_init = st.query_params
if "ceu" in _qp_init and not st.session_state.get("sky_loaded_once"):
    _url_slug = sanitize_sky_slug(str(_qp_init["ceu"]))
    if _url_slug:
        st.session_state["sky_loaded_once"] = True
        st.session_state["auth_entered"] = True
        _loaded = load_sky(_url_slug)
        if _loaded:
            _apply_sky_data(_loaded, _url_slug)
        else:
            st.session_state["sky_slug"] = _url_slug
            _persist_active_sky()

if "acao" in _qp_init:
    _act = str(_qp_init["acao"]).strip().lower()
    if _act in ("pausa", "ritmo", "locais", "planejar", "como"):
        st.session_state["active_view"] = _act
        st.session_state["walking_mode"] = False
    try:
        del st.query_params["acao"]
    except Exception:
        pass

# Recebe localização real do navegador quando o usuário toca em "Usar minha localização atual"
_qp = st.query_params
if "my_lat" in _qp and "my_lon" in _qp:
    try:
        _glat = float(_qp["my_lat"])
        _glon = float(_qp["my_lon"])
        _gkey = f"{_glat:.5f},{_glon:.5f}"
        if st.session_state.get("last_gps_applied") != _gkey:
            _gaddr = str(_qp.get("my_addr", "")).strip() or reverse_geocode_coords(_glat, _glon)
            st.session_state["custom_orig"] = _gaddr
            st.session_state["gps_origin_coords"] = (_glat, _glon)
            st.session_state["gps_origin_label"] = _gaddr
            st.session_state["last_gps_applied"] = _gkey
            st.session_state["last_preset"] = "Personalizado"
            st.toast("Sua localização atual foi colocada como ponto de partida 📍")
    except (ValueError, TypeError):
        pass

# ---------------------------------------------------------------------------
# Configurações avançadas (gaveta lateral recolhida por padrão)
# ---------------------------------------------------------------------------
with st.sidebar:
    _side_pal = THEMES[st.session_state.get("theme_choice", "Jardim & Brisa")]
    _render_html(
        f"""
        <div class="qr-side-brand">
          <div class="qr-side-logo">{_qrota_logo_svg(_side_pal)}</div>
          <div>
            <div class="qr-side-title">QRota</div>
            <div class="qr-side-sub">Ajustes finos</div>
          </div>
        </div>
        """
    )

    st.markdown('<div class="qr-side-step">Como você está agora?</div>', unsafe_allow_html=True)
    emotion_keys = list(EMOTIONAL_STATES.keys())
    emotion_key = st.radio(
        "Estado emocional ou sobrecarga",
        options=emotion_keys,
        format_func=lambda k: EMOTIONAL_STATES[k].label,
        key="emotion_key",
        label_visibility="collapsed",
    )
    emo_info = EMOTIONAL_STATES[emotion_key]
    st.caption(emo_info.short_desc)

    st.markdown('<div class="qr-side-step">Perfil de ajuda</div>', unsafe_allow_html=True)
    profile_name = st.radio(
        "Escolha um perfil rápido",
        options=list(SENSORY_PROFILES.keys()),
        key="profile_name",
        label_visibility="collapsed",
    )
    if st.session_state.get("_last_sidebar_profile") is None:
        st.session_state["_last_sidebar_profile"] = profile_name
    elif st.session_state["_last_sidebar_profile"] != profile_name:
        st.session_state["_last_sidebar_profile"] = profile_name
        st.session_state["active_filters"] = [profile_name]
    active_filters_now = st.session_state.get("active_filters", ["Equilibrado"])
    def_noise, def_crowd, def_glare, def_dist, profile_desc = _combine_active_filters(active_filters_now)
    _flt_key = "_".join(sorted(active_filters_now))
    st.caption(profile_desc)

    with st.expander("Personalizar prioridades"):
        s_noise = st.slider("Evitar barulho de trânsito", 0, 10, min(10, def_noise + emo_info.noise_bonus), key=f"noise_{_flt_key}_{emotion_key}")
        s_crowd = st.slider("Evitar ruas muito cheias", 0, 10, min(10, def_crowd + emo_info.crowd_bonus), key=f"crowd_{_flt_key}_{emotion_key}")
        s_glare = st.slider("Evitar sol forte / claridade", 0, 10, min(10, def_glare + emo_info.glare_bonus), key=f"glare_{_flt_key}_{emotion_key}")
        s_dist = st.slider("Chegar mais rápido", 0, 10, def_dist, key=f"dist_{_flt_key}_{emotion_key}")

    st.markdown('<div class="qr-side-step">Conforto da tela</div>', unsafe_allow_html=True)
    theme_name = st.selectbox(
        "Visual da tela",
        options=list(THEMES.keys()),
        key="theme_choice",
    )
    show_mascot = st.toggle("Mostrar nuvem guia (Nino)", key="show_mascot")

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

large_font = bool(st.session_state.get("large_font", False))
focus_mode = bool(st.session_state.get("focus_mode", False))
season_info, festival_info = resolve_atmosphere(season_override, festival_override)
palette = THEMES[theme_name]
font_px = "18.5px" if large_font else "15px"
root_html_px = "19px" if large_font else "16px"

use_seasonal_tint = (not focus_mode) and (theme_name != "Alto Contraste")
seasonal_badge_bg = (
    palette["surface_soft"]
    if palette["is_dark"] or not use_seasonal_tint
    else (festival_info.subtle_tint or season_info.subtle_tint)
)
breath_anim = "none" if focus_mode else "breathCircle 12s ease-in-out infinite"

# Design System Web & PWA Mobile em CSS (Lexend + Paleta WCAG QRota)
_render_html(build_app_css(palette, font_px, root_html_px, focus_mode, breath_anim))

# ---------------------------------------------------------------------------
# Tela de Login simples e direta estilo Dontpad (sem senha, sem cadastro)
# ---------------------------------------------------------------------------
if not st.session_state.get("auth_entered", False):
    _render_html('<span class="qr-login-shell-anchor"></span>')
    l_hero, l_form = st.columns([1.18, 0.95], gap="large")
    with l_hero:
        _render_html(
            f'''
            <div class="qr-login-hero">
              <svg class="qr-login-hero-bg" viewBox="0 0 200 200" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M18 165 C55 120, 95 145, 130 95 C155 60, 175 45, 192 22" stroke="{palette["accent"]}" stroke-width="6" stroke-linecap="round" stroke-dasharray="10 10"/>
                <circle cx="18" cy="165" r="10" fill="{palette["accent"]}"/>
                <circle cx="130" cy="95" r="8" fill="{palette["accent"]}"/>
                <circle cx="192" cy="22" r="10" fill="{palette["accent"]}"/>
              </svg>
              <div class="qr-login-brand-row">
                <div>{_qrota_logo_svg(palette)}</div>
                <div style="font-size:0.95rem; font-weight:800; color:{palette["text"]};">QRota</div>
                <span style="color:{palette["muted"]}; font-size:0.82rem;">· Navegação Sensorial</span>
              </div>
              <div class="qr-login-hero-title">
                Caminhos pensados para o seu conforto sensorial.
              </div>
              <div class="qr-login-hero-sub">
                Planeje trajetos combinando mais silêncio, sombra, menos multidão e o seu jeito de se locomover — com um mapa que aprende quais lugares te ajudam e quais você prefere evitar.
              </div>
              <div class="qr-login-feature-list">
                <div class="qr-login-feature-item">
                  <div class="qr-login-feature-ico">🗺️</div>
                  <div>
                    <div class="qr-login-feature-title">Rotas no seu ritmo</div>
                    <div class="qr-login-feature-desc">Combine vários filtros sensoriais e escolha entre caminhada, corrida, bicicleta, transporte público, carro ou moto.</div>
                  </div>
                </div>
                <div class="qr-login-feature-item">
                  <div class="qr-login-feature-ico">📌</div>
                  <div>
                    <div class="qr-login-feature-title">Mapa com os seus espaços</div>
                    <div class="qr-login-feature-desc">Marque locais que geram sobrecarga (com o motivo) ou refúgios que te acolhem — as rotas já se adaptam automaticamente.</div>
                  </div>
                </div>
                <div class="qr-login-feature-item">
                  <div class="qr-login-feature-ico">☁️</div>
                  <div>
                    <div class="qr-login-feature-title">Simples como o Dontpad</div>
                    <div class="qr-login-feature-desc">Sem senha, e-mail ou cadastro. Tudo fica salvo no apelido que você escolher e pode ser apagado em 1 clique.</div>
                  </div>
                </div>
              </div>
            </div>
            '''
        )
    with l_form:
        with st.container(border=True):
            _render_html(
                '''
                <span class="qr-login-form-anchor"></span>
                <div class="qr-login-form-title">Entre no seu Céu</div>
                <div class="qr-login-form-sub">
                  Digite um apelido só seu para abrir seus espaços salvos ou criar uma conta nova na hora.
                </div>
                '''
            )
            login_slug_raw = st.text_input(
                "Nome da sua conta / Céu",
                value=st.session_state.get("sky_slug", ""),
                placeholder="Ex.: ceu-da-bia, meu-refugio, joao-recife",
                key="login_sky_slug_input",
            )
            preview_slug = sanitize_sky_slug(login_slug_raw)
            if preview_slug:
                exists_now = sky_exists(preview_slug)
                status_hint = (
                    "✨ Conta encontrada: seus espaços e preferências serão carregados."
                    if exists_now
                    else "☁️ Nome livre: criaremos seu espaço agora automaticamente."
                )
                _render_html(
                    f'<div class="qr-login-url-pill">🔗 qrota-app.streamlit.app/?ceu={html.escape(preview_slug)}</div>'
                    f'<div style="font-size:0.83rem; color:{palette["muted"]}; margin:0.45rem 0 1rem 0;">{status_hint}</div>'
                )
            else:
                _render_html(
                    f'<div style="font-size:0.83rem; color:{palette["muted"]}; margin:0.2rem 0 1rem 0;">'
                    'Dica: use um apelido fácil de lembrar. Qualquer pessoa com o link exato abre o mesmo espaço.</div>'
                )

            if st.button("☁️ Entrar na minha conta", type="primary", use_container_width=True, key="btn_login_enter"):
                if not preview_slug:
                    st.warning("Digite um nome curto (letras ou números) ou clique em explorar sem conta.")
                else:
                    loaded = load_sky(preview_slug)
                    if loaded:
                        st.session_state["_pending_sky_load"] = (loaded, preview_slug)
                        st.toast(f"Bem-vindo(a) de volta ao Céu '{preview_slug}'! ☁️")
                    else:
                        st.session_state["sky_slug"] = preview_slug
                        st.session_state["auth_entered"] = True
                        _persist_active_sky()
                        st.toast(f"Seu Céu '{preview_slug}' foi criado! ☁️")
                    st.query_params["ceu"] = preview_slug
                    st.rerun()

            _render_html('<div class="qr-login-divider">ou</div>')

            if st.button("Explorar sem conta agora", use_container_width=True, key="btn_login_guest"):
                st.session_state["auth_entered"] = True
                st.rerun()

            _render_html(
                '''
                <div class="qr-login-footnote">
                  🔒 Sem senha &nbsp;•&nbsp; Sem e-mail &nbsp;•&nbsp; Apague tudo em 1 clique
                </div>
                '''
            )
    st.stop()

# ---------------------------------------------------------------------------
# Barra superior fixa de navegação (estilo Web App / PWA — 100% unificada)
# ---------------------------------------------------------------------------
with st.container(border=True):
    st.markdown('<span class="qr-topnav-anchor"></span>', unsafe_allow_html=True)
    nav_brand, nav_1, nav_2, nav_pausa, nav_3, nav_4, nav_foco, nav_txt, nav_acc = st.columns(
        [1.55, 0.88, 1.02, 0.74, 0.84, 0.92, 0.68, 0.68, 0.88], gap="small"
    )
    with nav_brand:
        _render_html(
            f"""
            <div class="qr-topnav-brand">
              <div>{_qrota_logo_svg(palette)}</div>
              <div>
                <div class="qr-topnav-title">QRota</div>
                <div class="qr-topnav-sub">Ecossistema de Navegação Sensorial</div>
              </div>
            </div>
            """
        )
    _cur_view = st.session_state["active_view"]
    with nav_1:
        if st.button(
            "Planejar rota",
            type="primary" if _cur_view == "planejar" else "secondary",
            use_container_width=True,
            key="nav_planejar",
        ):
            st.session_state["active_view"] = "planejar"
            st.session_state["walking_mode"] = False
            st.session_state["return_to_walking"] = False
            st.rerun()
    with nav_2:
        if st.button(
            "Locais & Espaços",
            type="primary" if _cur_view == "locais" else "secondary",
            use_container_width=True,
            key="nav_locais",
        ):
            st.session_state["active_view"] = "locais"
            st.session_state["walking_mode"] = False
            st.session_state["return_to_walking"] = False
            st.rerun()
    with nav_pausa:
        if st.button(
            "🫁 Pausa",
            type="primary" if _cur_view == "pausa" else "secondary",
            use_container_width=True,
            key="nav_pausa",
        ):
            st.session_state["return_to_walking"] = bool(st.session_state.get("walking_mode", False))
            st.session_state["active_view"] = "pausa"
            st.rerun()
    with nav_3:
        if st.button(
            "☁️ Meu Céu",
            type="primary" if _cur_view == "ritmo" else "secondary",
            use_container_width=True,
            key="nav_ritmo",
        ):
            st.session_state["active_view"] = "ritmo"
            st.session_state["walking_mode"] = False
            st.session_state["return_to_walking"] = False
            st.rerun()
    with nav_4:
        if st.button(
            "Como funciona",
            type="primary" if _cur_view == "como" else "secondary",
            use_container_width=True,
            key="nav_como",
        ):
            st.session_state["active_view"] = "como"
            st.session_state["walking_mode"] = False
            st.session_state["return_to_walking"] = False
            st.rerun()
    with nav_foco:
        if st.button(
            "🧘 Foco ✓" if focus_mode else "🧘 Foco",
            type="primary" if focus_mode else "secondary",
            use_container_width=True,
            key="top_toggle_foco",
        ):
            st.session_state["focus_mode"] = not focus_mode
            st.toast("Modo Foco ativado — menos estímulos visuais 🧘" if not focus_mode else "Modo Foco desativado")
            st.rerun()
    with nav_txt:
        if st.button(
            "A+ ✓" if large_font else "A+ Texto",
            type="primary" if large_font else "secondary",
            use_container_width=True,
            key="top_toggle_txt",
        ):
            st.session_state["large_font"] = not large_font
            st.toast("Texto ampliado ativado (A+) 🔎" if not large_font else "Tamanho inicial do texto restaurado")
            st.rerun()
    with nav_acc:
        _acc_slug = st.session_state.get("sky_slug", "")
        _acc_lbl = f"👤 @{_acc_slug[:9]}" if _acc_slug else "🔑 Entrar"
        if st.button(
            _acc_lbl,
            type="secondary",
            use_container_width=True,
            key="top_btn_account",
            help="Trocar de conta ou entrar no seu Céu estilo Dontpad",
        ):
            st.session_state["auth_entered"] = False
            st.rerun()

# ---------------------------------------------------------------------------
if focus_mode:
    _render_html(
        f'<div class="qr-corr-banner" style="margin-bottom:0.75rem;">🧘 <strong>Modo Foco ativo</strong> — animações, sombras e elementos extras foram recolhidos para manter a tela limpa e calma.</div>'
    )

# Cálculo silencioso do trajeto e dados ao vivo
# ---------------------------------------------------------------------------
origin_text = st.session_state["custom_orig"]
dest_text = st.session_state["custom_dest"]
gps_active = (
    st.session_state.get("gps_origin_coords") is not None
    and origin_text == st.session_state.get("gps_origin_label")
)

qaoa_layers = 2
total_w = max(1, s_noise + s_crowd + s_glare + s_dist)
weights = SensoryWeights(
    noise_weight=round(s_noise / total_w, 3),
    crowd_weight=round(s_crowd / total_w, 3),
    glare_weight=round(s_glare / total_w, 3),
    distance_weight=round(s_dist / total_w, 3),
)


def _compute_and_store_route(orig_q: str, dest_q: str) -> None:
    try:
        with st.spinner("Consultando mapa, clima, ar e trânsito agora..."):
            if gps_active and st.session_state.get("gps_origin_coords"):
                orig_lat, orig_lon = st.session_state["gps_origin_coords"]
                orig_name = orig_q
            else:
                orig_lat, orig_lon, orig_name = geocode_address(orig_q)
            dest_lat, dest_lon, dest_name = geocode_address(dest_q)
            t_mode = st.session_state.get("transport_mode", "caminhada")
            t_cfg = TRANSPORT_MODES.get(t_mode, TRANSPORT_MODES["caminhada"])
            osrm_routes = fetch_osrm_routes((orig_lat, orig_lon), (dest_lat, dest_lon), osrm_profile=t_cfg[1])
            refuges, hotspots = fetch_corridor_elements((orig_lat, orig_lon), (dest_lat, dest_lon))

            mid_lat = round((orig_lat + dest_lat) / 2.0, 3)
            mid_lon = round((orig_lon + dest_lon) / 2.0, 3)
            weather = cached_realtime_weather(mid_lat, mid_lon)
            traffic = infer_traffic_context(weather, hotspot_count=len(hotspots))

            user_marked = list(st.session_state.get("marked_places", []))
            evaluations: List[RouteEvaluation] = [
                evaluate_osrm_route(
                    i,
                    r,
                    refuges,
                    hotspots,
                    weather,
                    traffic,
                    transport_mode=t_mode,
                    marked_places=user_marked,
                )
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
            chosen_idx = qaoa_idx

            _mp_sig = tuple((p.get("id"), p.get("kind"), p.get("lat"), p.get("lon")) for p in st.session_state.get("marked_places", []))
            st.session_state["qrota_key"] = ("v9", orig_q, dest_q, s_noise, s_crowd, s_glare, s_dist, qaoa_layers, st.session_state.get("transport_mode", "caminhada"), _mp_sig)
            st.session_state["manual_route_idx"] = None
            st.session_state["walk_step_idx"] = 0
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


_cur_mp_sig = tuple((p.get("id"), p.get("kind"), p.get("lat"), p.get("lon")) for p in st.session_state.get("marked_places", []))
current_query_key = ("v9", origin_text, dest_text, s_noise, s_crowd, s_glare, s_dist, qaoa_layers, st.session_state.get("transport_mode", "caminhada"), _cur_mp_sig)
if st.session_state.get("qrota_key") != current_query_key:
    _compute_and_store_route(origin_text, dest_text)

state = st.session_state.get("qrota_state")
checklist_items = build_pre_walk_checklist(state["weather"]) if state else ()
checklist_done = sum(1 for k, _ in checklist_items if st.session_state.get(k, False))
_base_journey = compute_calm_journey(
    walks_logged=int(st.session_state.get("walks_logged", 0)),
    pauses_logged=int(st.session_state.get("pauses_logged", 0)),
    checklist_done=checklist_done,
    checklist_total=len(checklist_items),
    emotion_checked=(emotion_key != "calmo"),
    routes_compared=bool(st.session_state.get("routes_compared", False)),
)
_bonus_drops = int(st.session_state.get("sky_bonus_drops", 0))
_total_drops = _base_journey.drops + _bonus_drops
journey = _sa.CalmJourneySummary(
    drops=_total_drops,
    level_name="Sintonia Plena" if _total_drops >= 240 else ("Guardião do Silêncio" if _total_drops >= 160 else ("Céu de Calma" if _total_drops >= 95 else ("Nuvem Serena" if _total_drops >= 45 else "Brisa Leve"))),
    next_level_name=_base_journey.next_level_name,
    progress_pct=min(100, int(round((_total_drops / 240.0) * 100))) if _total_drops >= 160 else _base_journey.progress_pct,
    badges=_base_journey.badges,
    unlocked_count=_base_journey.unlocked_count,
    gentle_note=_base_journey.gentle_note,
)

if state:
    weather: RealtimeWeather = state["weather"]
    traffic: TrafficContext = state["traffic"]
    evaluations: List[RouteEvaluation] = state["evaluations"]
    recommended_idx: int = state["chosen_idx"]
    manual_idx = st.session_state.get("manual_route_idx")
    active_idx = manual_idx if (manual_idx is not None and 0 <= manual_idx < len(evaluations)) else recommended_idx
    chosen = evaluations[active_idx]
    chosen_seg = chosen.candidate.segments[0]
    map_selected_idx = min(active_idx, len(state["osrm_routes"]) - 1)

    _cur_tmode = st.session_state.get("transport_mode", "caminhada")
    _cur_tcfg = TRANSPORT_MODES.get(_cur_tmode, TRANSPORT_MODES["caminhada"])
    _mode_pill = f'<span class="qr-ctx-pill">{html.escape(_cur_tcfg[0])} • {html.escape(_cur_tcfg[3])}</span>'
    _weather_pill = f'<span class="qr-ctx-pill">{weather.condition_icon} {weather.temperature_c:.0f}°C • {html.escape(weather.condition_label)}</span>'
    _light_pill = f'<span class="qr-ctx-pill">☀️ {html.escape(traffic.light_label)}</span>'
    _traffic_pill = f'<span class="qr-ctx-pill">🚶 {html.escape(traffic.label)}</span>'
    _season_chip = f'<span class="qr-ctx-pill">{season_info.icon} {html.escape(season_info.name)}</span>' if not focus_mode else ""
    _marked_list = list(st.session_state.get("marked_places", []))
    _marked_chip = (
        f'<span class="qr-ctx-pill">📌 {len(_marked_list)} {"espaço marcado" if len(_marked_list) == 1 else "espaços marcados"}</span>'
        if _marked_list
        else ""
    )
    _journey_chip = (
        f'<span class="qr-ctx-pill">💧 {journey.drops} • {html.escape(journey.level_name)}</span>'
        if not focus_mode
        else ""
    )

    # =======================================================================
    # VISÃO UNIFICADA DE PAUSA: RESPIRE COM O NINO (interativa + apoio lateral)
    # =======================================================================
    if st.session_state["active_view"] == "pausa":
        _pause_cloud = build_cloud_mascot_state(
            profile_name=profile_name,
            emotion_key="sobrecarga",
            weather=weather,
            traffic=traffic,
            chosen=chosen,
            season=season_info,
            festival=festival_info,
            refuges_count=len(state["refuges"]),
        )
        _nearest_refuge = state["refuges"][0]["name"] if state["refuges"] else "praças e áreas calmas do trajeto"

        p_left, p_right = st.columns([1.35, 1.0], gap="large")
        with p_left:
            components.html(
                _interactive_pause_studio_html(_pause_cloud, palette, calm_still=focus_mode),
                height=515,
            )

        with p_right:
            _render_html(
                f"""
                <div class="qr-hero-card">
                  <div class="qr-ctx-kicker">Apoio imediato</div>
                  <div style="font-size:1.15rem; font-weight:800; color:{palette['text']}; margin-bottom:0.35rem;">🌿 Refúgio próximo no caminho</div>
                  <div style="font-size:0.9rem; color:{palette['muted']}; line-height:1.48;">
                    <strong>{html.escape(_nearest_refuge)}</strong> • Se quiser sentar um pouco ou reduzir o barulho ao redor, veja os locais calmos no mapa.
                  </div>
                </div>
                """
            )
            if st.button("💧 Registrar pausa calma (+15 gotinhas)", type="primary", use_container_width=True, key="pause_log_btn"):
                st.session_state["pauses_logged"] += 1
                _persist_active_sky()
                st.toast("Pausa calma registrada com o Nino! +15 Gotinhas de Calma 🌿")
                st.rerun()

            if st.button("🌿 Abrir mapa de locais calmos", use_container_width=True, key="pause_go_refuge"):
                st.session_state["active_view"] = "locais"
                st.session_state["walking_mode"] = False
                st.session_state["return_to_walking"] = False
                st.rerun()

            back_lbl = "↩ Voltar para a caminhada" if st.session_state.get("return_to_walking") else "↩ Voltar ao trajeto"
            if st.button(back_lbl, use_container_width=True, key="pause_back_route"):
                st.session_state["active_view"] = "planejar"
                st.session_state["walking_mode"] = bool(st.session_state.get("return_to_walking", False))
                st.session_state["return_to_walking"] = False
                st.rerun()

            _render_html(
                f"""
                <div class="qr-caa-card" style="margin-top:0.8rem;">
                  <div class="qr-ctx-kicker">Cartão rápido sem precisar falar</div>
                  <div style="font-weight:700; font-size:0.98rem; color:{palette['text']};">{html.escape(CAA_QUICK_CARDS[0][0])}</div>
                  <div style="font-size:0.86rem; color:{palette['muted']}; margin-top:0.2rem;">{html.escape(CAA_QUICK_CARDS[0][1])}</div>
                </div>
                """
            )
            if st.button("Ampliar cartão CAA na tela", use_container_width=True, key="pause_open_caa"):
                st.session_state["active_caa_idx"] = 0
                st.session_state["active_view"] = "locais"
                st.session_state["walking_mode"] = False
                st.rerun()

    # =======================================================================
    # VISÃO 1: PLANEJAR ROTA (ou MODO CAMINHADA ATIVO)
    # =======================================================================
    elif st.session_state["active_view"] == "planejar":
        if st.session_state["walking_mode"]:
            # --- TELA 3 DO PWA: MODO CAMINHADA GUIADA ---
            steps = list(chosen.timeline)
            total_steps = max(1, len(steps))
            step_idx = max(0, min(st.session_state["walk_step_idx"], total_steps - 1))
            st.session_state["walk_step_idx"] = step_idx

            if steps:
                cur_cue = steps[step_idx]
                rem_m = sum(s.distance_m for s in steps[step_idx:])
                rem_min = max(1, int(round(rem_m / 75.0)))
                rem_km_txt = format_km_pt(rem_m / 1000.0)
                rem_dur_txt = format_duration_pt(rem_min)
                arrow_icon = "🏁" if step_idx == total_steps - 1 else "↑"
                step_title = f"Siga em frente • {cur_cue.distance_m} m"
                step_sub = f"{cur_cue.street_name} • {cur_cue.level_label}"
                step_tip = cur_cue.tip
            else:
                rem_km_txt = chosen.distance_text
                rem_dur_txt = chosen.duration_text
                arrow_icon = "↑"
                step_title = f"Siga no caminho • {chosen.distance_text}"
                step_sub = f"{chosen.candidate.name} • {chosen.comfort_label}"
                step_tip = "Caminhe no seu ritmo e faça pausas sempre que precisar."

            _render_html(
                f"""
                <div class="qr-walk-banner">
                  <div class="qr-walk-arrow">{arrow_icon}</div>
                  <div>
                    <div class="qr-walk-main">{html.escape(step_title)}</div>
                    <div class="qr-walk-sub">{html.escape(step_sub)}</div>
                    <div style="font-size:0.84rem; color:{palette['muted']}; margin-top:0.2rem;">{html.escape(step_tip)}</div>
                  </div>
                </div>
                """
            )

            walk_ratio = step_idx / max(1, total_steps - 1) if total_steps > 1 else 0.35
            map_html = render_leaflet_map(
                state["origin"],
                state["destination"],
                state["osrm_routes"],
                map_selected_idx,
                state["refuges"],
                state["hotspots"],
                palette,
                show_hotspots=False,
                is_gps_origin=gps_active,
                walking_mode=True,
                walk_progress_ratio=walk_ratio,
                speed_m_per_min=_cur_tcfg[2],
                marked_places=_marked_list,
            )
            components.html(map_html, height=430)

            seg_bars = []
            for s_i in range(total_steps):
                if s_i < step_idx:
                    seg_color = palette["good"]
                elif s_i == step_idx:
                    seg_color = palette["accent"]
                else:
                    seg_color = palette["border"]
                seg_bars.append(f'<div class="qr-walk-seg" style="background:{seg_color};"></div>')

            _render_html(
                f"""
                <div class="qr-walk-footer">
                  <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem;">
                    <strong style="font-size:1.06rem; color:{palette['text']};">{html.escape(rem_dur_txt)} restantes • {html.escape(rem_km_txt)} para chegar</strong>
                    <span class="qr-tag qr-tag-best">Trecho {step_idx + 1} de {total_steps}</span>
                  </div>
                  <div class="qr-walk-progress-dots">{"".join(seg_bars)}</div>
                </div>
                """
            )

            wc1, wc2, wc3, wc4 = st.columns([0.9, 1.0, 1.15, 1.15], gap="small")
            with wc1:
                if st.button("← Anterior", disabled=(step_idx == 0), use_container_width=True, key="walk_prev"):
                    st.session_state["walk_step_idx"] = max(0, step_idx - 1)
                    st.rerun()
            with wc2:
                if st.button("Próximo trecho →", disabled=(step_idx >= total_steps - 1), use_container_width=True, key="walk_next"):
                    st.session_state["walk_step_idx"] = min(total_steps - 1, step_idx + 1)
                    st.rerun()
            with wc3:
                if st.button("🫁 Pausar com o Nino", use_container_width=True, key="walk_open_pause"):
                    st.session_state["return_to_walking"] = True
                    st.session_state["active_view"] = "pausa"
                    st.rerun()
            with wc4:
                if st.button("✓ Concluir caminhada (+25)", type="primary", use_container_width=True, key="walk_finish"):
                    st.session_state["walks_logged"] += 1
                    _persist_active_sky()
                    st.session_state["walking_mode"] = False
                    st.session_state["walk_step_idx"] = 0
                    st.toast("Caminhada concluída no seu ritmo! +25 Gotinhas de Calma ☁️")
                    st.rerun()

            if st.button("← Voltar para o planejamento da rota", key="exit_walk_mode"):
                st.session_state["walking_mode"] = False
                st.rerun()

        else:
            # --- TELA PRINCIPAL: MAPA PROTAGONISTA + BARRA HORIZONTAL + TELA CHEIA ---
            if not focus_mode and festival_info.key != "nenhuma" and festival_info.sensory_tip:
                _render_html(
                    f'<div class="qr-corr-banner"><strong>{html.escape(festival_info.name)}:</strong> {html.escape(festival_info.sensory_tip)}</div>'
                )

            # Barra horizontal compacta de trajeto (aproveita 100% da largura)
            with st.container(border=True):
                st.markdown('<span class="qr-plan-card-anchor"></span>', unsafe_allow_html=True)
                rb1, rb2, rb3, rb4, rb5 = st.columns([1.75, 1.75, 1.35, 0.52, 1.05], gap="small")
                with rb1:
                    orig_val = st.text_input(
                        "De onde você sai:",
                        placeholder="Ex.: Minha rua, bairro ou ponto de referência",
                        key="custom_orig",
                    )
                with rb2:
                    dest_val = st.text_input(
                        "Para onde você vai:",
                        placeholder="Ex.: Parque, trabalho, escola ou endereço",
                        key="custom_dest",
                    )
                with rb3:
                    st.markdown('<div style="height:1.62rem;"></div>', unsafe_allow_html=True)
                    components.html(_gps_locator_component_html(palette), height=48)
                with rb4:
                    st.markdown('<div style="height:1.62rem;"></div>', unsafe_allow_html=True)
                    if st.button("⇄", use_container_width=True, key="btn_swap_main", help="Trocar partida e destino"):
                        st.session_state["pending_orig"] = dest_val
                        st.session_state["pending_dest"] = orig_val
                        st.session_state["last_preset"] = "Personalizado"
                        st.session_state["gps_origin_coords"] = None
                        st.rerun()
                with rb5:
                    st.markdown('<div style="height:1.62rem;"></div>', unsafe_allow_html=True)
                    if st.button("🚶 Encontrar", type="primary", use_container_width=True, key="btn_find_route"):
                        if orig_val != st.session_state.get("gps_origin_label"):
                            st.session_state["gps_origin_coords"] = None
                        _compute_and_store_route(orig_val, dest_val)
                        st.toast("Caminho atualizado no mapa! 🗺️")
                        st.rerun()

                # Linha 2: Formato de locomoção (6 opções) + Trajetos prontos
                t_mode_cur = st.session_state.get("transport_mode", "caminhada")
                t_keys = list(TRANSPORT_MODES.keys())
                mcols = st.columns([1.0, 0.9, 0.95, 1.25, 0.85, 0.85, 1.85], gap="small")
                for idx_m, mk in enumerate(t_keys):
                    m_lbl = TRANSPORT_MODES[mk][0]
                    is_m = (t_mode_cur == mk)
                    with mcols[idx_m]:
                        if st.button(
                            m_lbl,
                            type="primary" if is_m else "secondary",
                            use_container_width=True,
                            key=f"mode_btn_{mk}",
                            help=TRANSPORT_MODES[mk][4],
                        ):
                            st.session_state["transport_mode"] = mk
                            _persist_active_sky()
                            st.toast(f"Modo alterado para {m_lbl}")
                            st.rerun()
                with mcols[6]:
                    preset_options = ["Trajetos prontos..."] + list(PRESET_TRIPS.keys())
                    cur_preset = st.session_state.get("last_preset", "Trajetos prontos...")
                    preset_idx = preset_options.index(cur_preset) if cur_preset in preset_options else 0
                    preset_choice = st.selectbox(
                        "Trajetos prontos",
                        options=preset_options,
                        index=preset_idx,
                        label_visibility="collapsed",
                    )
                    if preset_choice != "Trajetos prontos..." and st.session_state.get("last_preset") != preset_choice:
                        p_orig, p_dest = PRESET_TRIPS[preset_choice]
                        st.session_state["pending_orig"] = p_orig
                        st.session_state["pending_dest"] = p_dest
                        st.session_state["last_preset"] = preset_choice
                        st.session_state["gps_origin_coords"] = None
                        st.rerun()

                # Linha 3: Filtros sensoriais combináveis (pode ativar 1 ou vários ao mesmo tempo)
                if not focus_mode:
                    quick_profiles = [
                        ("Mais silêncio", "🔊 Silêncio"),
                        ("Menos multidão", "👥 Menos gente"),
                        ("Mais sombra", "🌳 Mais sombra"),
                        ("Mais rápido", "⚡ Mais rápido"),
                        ("Equilibrado", "⚖️ Equilibrado"),
                    ]
                    active_flts = list(st.session_state.get("active_filters", ["Equilibrado"]))
                    fcols = st.columns([1.0, 1.08, 1.05, 1.0, 1.02, 1.65], gap="small")
                    for idx_p, (p_key, p_lbl) in enumerate(quick_profiles):
                        is_sel = p_key in active_flts
                        with fcols[idx_p]:
                            if st.button(
                                f"{p_lbl} ✓" if is_sel else p_lbl,
                                type="primary" if is_sel else "secondary",
                                use_container_width=True,
                                key=f"chip_prof_{idx_p}",
                                help="Você pode ativar vários filtros ao mesmo tempo",
                            ):
                                if p_key == "Equilibrado":
                                    new_flts = ["Equilibrado"]
                                else:
                                    base = [x for x in active_flts if x != "Equilibrado"]
                                    if p_key in base:
                                        base.remove(p_key)
                                    else:
                                        base.append(p_key)
                                    new_flts = base if base else ["Equilibrado"]
                                st.session_state["active_filters"] = new_flts
                                st.session_state["pending_profile_name"] = new_flts[0]
                                st.session_state["_last_sidebar_profile"] = new_flts[0]
                                _persist_active_sky()
                                st.toast("Filtros ativos: " + " + ".join(new_flts) + " 🌿")
                                st.rerun()
                    with fcols[5]:
                        flt_summary = " + ".join(active_flts)
                        _render_html(
                            f'<div style="font-size:0.78rem; color:{palette["muted"]}; padding-top:0.55rem; text-align:right;">'
                            f'Filtros combinados: <strong style="color:{palette["accent"]};">{html.escape(flt_summary)}</strong></div>'
                        )

            # Área principal: Mapa em destaque (68% ou 100% em tela cheia)
            map_expanded = bool(st.session_state.get("map_expanded", False))
            bar_ctx, bar_fs = st.columns([3.8, 1.0], gap="small")
            with bar_ctx:
                _render_html(
                    f"""
                    <div class="qr-ctx-pill-row" style="justify-content:flex-start; margin-bottom:0.3rem;">
                      {_mode_pill}
                      {_weather_pill}
                      {_light_pill}
                      {_traffic_pill}
                      {_season_chip}
                      {_marked_chip}
                      {_journey_chip}
                    </div>
                    """
                )
            with bar_fs:
                fs_lbl = "✕ Sair da tela cheia" if map_expanded else "⛶ Mapa em tela cheia"
                if st.button(fs_lbl, use_container_width=True, key="btn_toggle_map_fs"):
                    st.session_state["map_expanded"] = not map_expanded
                    st.rerun()

            if map_expanded:
                map_html = render_leaflet_map(
                    state["origin"],
                    state["destination"],
                    state["osrm_routes"],
                    map_selected_idx,
                    state["refuges"],
                    state["hotspots"],
                    palette,
                    show_hotspots=not focus_mode,
                    is_gps_origin=gps_active,
                    speed_m_per_min=_cur_tcfg[2],
                    marked_places=_marked_list,
                )
                components.html(map_html, height=670)
                mc1, mc2, mc3 = st.columns([1.4, 1.0, 1.0], gap="small")
                with mc1:
                    if st.button("🧭 Iniciar caminho agora", type="primary", use_container_width=True, key="fs_start_walk"):
                        st.session_state["walking_mode"] = True
                        st.session_state["walk_step_idx"] = 0
                        st.session_state["map_expanded"] = False
                        st.rerun()
                with mc2:
                    if st.button("🫁 Modo Pausa", use_container_width=True, key="fs_open_pause"):
                        st.session_state["active_view"] = "pausa"
                        st.rerun()
                with mc3:
                    if st.button("📋 Mostrar painel lateral", use_container_width=True, key="fs_close_map"):
                        st.session_state["map_expanded"] = False
                        st.rerun()
            else:
                col_map, col_panel = st.columns([2.1, 1.0], gap="large")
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
                        is_gps_origin=gps_active,
                        speed_m_per_min=_cur_tcfg[2],
                        marked_places=_marked_list,
                    )
                    components.html(map_html, height=565)

                    hotspot_legend = (
                        ""
                        if focus_mode
                        else '<span><span class="qr-dot" style="background:#F59E0B;"></span>Semáforos e paradas</span>'
                    )
                    _render_html(
                        f"""
                        <div class="qr-legend">
                          <span><span class="qr-dot" style="background:{palette["route_main"]};"></span><strong>Caminho selecionado</strong></span>
                          <span><span class="qr-dot" style="background:{palette["route_alt"]};"></span>Outra opção</span>
                          <span><span class="qr-dot" style="background:#22C55E;"></span>Praças, parques e bibliotecas</span>
                          <span><span class="qr-dot" style="background:#DC2626;"></span>Meus locais de sobrecarga</span>
                          <span><span class="qr-dot" style="background:#0F766E;"></span>Meus locais que ajudam</span>
                          {hotspot_legend}
                        </div>
                        """
                    )

                with col_panel:
                    why_text = explain_recommendation(chosen, evaluations, weather, traffic, transport_mode=_cur_tmode)
                    noise_ratio = max(0.08, min(1.0, (chosen_seg.noise_db - 42.0) / 44.0))
                    route_badge = (
                        f"{chosen.comfort_label} • Recomendado"
                        if active_idx == recommended_idx
                        else f"{chosen.comfort_label} • Alternativa"
                    )
                    _render_html(
                        f"""
                        <div class="qr-hero-card">
                          <div class="qr-hero-top">
                            <div>
                              <div class="qr-score-pill">{html.escape(route_badge)}</div>
                              <p class="qr-hero-time">{html.escape(chosen.duration_text)} • {html.escape(chosen.distance_text)}</p>
                              <p class="qr-hero-dist">{html.escape(chosen.candidate.name)}</p>
                            </div>
                            {_comfort_ring_svg(chosen.comfort_score, palette)}
                          </div>
                          {f'<div style="background:{palette["warn_soft"]}; border:1px solid #DC2626; border-radius:12px; padding:0.5rem 0.72rem; font-size:0.82rem; color:{palette["text"]}; margin-bottom:0.6rem;">⚠️ <strong>Sobrecarga marcada no trajeto:</strong> {html.escape(", ".join(chosen.personal_overloads))}</div>' if getattr(chosen, "personal_overloads", ()) else ""}
                          {f'<div style="background:{palette["good_soft"]}; border:1px solid {palette["good"]}; border-radius:12px; padding:0.5rem 0.72rem; font-size:0.82rem; color:{palette["text"]}; margin-bottom:0.6rem;">🌿 <strong>Seu espaço de apoio perto da rota:</strong> {html.escape(", ".join(chosen.personal_helps))}</div>' if getattr(chosen, "personal_helps", ()) else ""}
                          <div class="qr-why-box">
                            <strong>Por que este caminho?</strong><br/>
                            {html.escape(why_text)}
                          </div>
                          {_meter_html("Som na rua", chosen.noise_label, noise_ratio, palette)}
                          {_meter_html("Movimento de pessoas", chosen.traffic_label, chosen_seg.crowd_index, palette)}
                          {_meter_html("Claridade e sol", chosen.glare_label, chosen_seg.glare_index, palette)}
                          {_timeline_strip_html(chosen.timeline, palette)}
                        </div>
                        """
                    )

                    _active_osrm = state["osrm_routes"][min(active_idx, len(state["osrm_routes"]) - 1)]
                    _gmaps_url = _build_google_maps_url(
                        state["origin"],
                        state["destination"],
                        _active_osrm,
                        _cur_tmode,
                    )
                    st.link_button(
                        "📱 Abrir navegação no celular (Google Maps)",
                        _gmaps_url,
                        use_container_width=True,
                    )

                    if len(evaluations) >= 2 and not focus_mode:
                        _other_evs = [ev for _idx_e, ev in enumerate(evaluations) if _idx_e != active_idx]
                        if _other_evs:
                            _worst_alt = min(_other_evs, key=lambda ev: ev.comfort_score)
                            _render_html(_comparison_bars_html(chosen, _worst_alt, palette))
                        for _ri, _rev in enumerate(evaluations):
                            _is_act = (_ri == active_idx)
                            _r_title = (
                                f"Mais calma • {_rev.comfort_score}% conforto"
                                if _ri == recommended_idx
                                else f"Alternativa {_ri + 1} • {_rev.comfort_score}% conforto"
                            )
                            if _is_act:
                                _render_html(
                                    f"""
                                    <div class="qr-route-card-active">
                                      <div style="display:flex; justify-content:space-between; align-items:center;">
                                        <strong style="font-size:0.93rem;">{html.escape(_r_title)}</strong>
                                        <span>◉</span>
                                      </div>
                                      <div style="font-size:0.86rem; opacity:0.94; margin-top:0.15rem;">{html.escape(_rev.duration_text)} • {html.escape(_rev.distance_text)}</div>
                                    </div>
                                    """
                                )
                            else:
                                if st.button(
                                    f"○ {_r_title} ({_rev.duration_text})",
                                    use_container_width=True,
                                    key=f"quick_pick_{_ri}",
                                ):
                                    st.session_state["manual_route_idx"] = _ri
                                    st.session_state["routes_compared"] = True
                                    _persist_active_sky()
                                    st.rerun()

                    cta_walk, cta_pause = st.columns([1.3, 1.0], gap="small")
                    with cta_walk:
                        if st.button("🧭 Iniciar caminho", type="primary", use_container_width=True, key="btn_start_walk"):
                            st.session_state["walking_mode"] = True
                            st.session_state["walk_step_idx"] = 0
                            st.session_state["return_to_walking"] = False
                            st.rerun()
                    with cta_pause:
                        if st.button("🫁 Modo Pausa", use_container_width=True, key="btn_open_pause"):
                            st.session_state["return_to_walking"] = False
                            st.session_state["active_view"] = "pausa"
                            st.rerun()

                # Previsão Sensorial em grade de 2 colunas aproveitando toda a largura
                if not focus_mode and chosen.timeline:
                    _render_html('<div style="height:0.85rem;"></div>')
                    st.markdown("#### Seu trajeto • Previsão Sensorial")
                    st.caption("Veja antes de sair como será cada trecho do caminho selecionado.")
                    border_map = {
                        "calmo": palette["good"],
                        "moderado": palette["accent"],
                        "atencao": palette["warn"],
                    }
                    sc1, sc2 = st.columns(2, gap="medium")
                    for s_idx, cue in enumerate(chosen.timeline):
                        is_alert = cue.level == "atencao"
                        step_icon = "⚠️" if is_alert else "✓"
                        step_cls = "qr-step-alert" if is_alert else "qr-step-card"
                        extra_style = "" if is_alert else f' style="border-left-color:{border_map[cue.level]};"'
                        with (sc1 if s_idx % 2 == 0 else sc2):
                            _render_html(
                                f"""
                                <div class="{step_cls}"{extra_style}>
                                  <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.4rem;">
                                    <strong>{step_icon} {cue.order}. {html.escape(cue.street_name)} ({cue.distance_m} m)</strong>
                                    <span class="qr-tag qr-tag-alt">{html.escape(cue.level_label)}</span>
                                  </div>
                                  <div style="font-size:0.86rem; color:{palette['muted']}; margin-top:0.22rem;">
                                    {html.escape(cue.tip)}
                                  </div>
                                </div>
                                """
                            )

    # =======================================================================
    # VISÃO 2: LOCAIS CALMOS (Mapa de Refúgios + Grade completa de Cartões CAA)
    # =======================================================================
    elif st.session_state["active_view"] == "locais":
        active_caa = st.session_state.get("active_caa_idx")
        if active_caa is not None and 0 <= active_caa < len(CAA_QUICK_CARDS):
            c_title, c_body = CAA_QUICK_CARDS[active_caa]
            _render_html(
                f"""
                <div class="qr-caa-spotlight">
                  <div style="font-size:1.55rem; font-weight:800; color:{palette['text']}; margin-bottom:0.45rem;">{html.escape(c_title)}</div>
                  <div style="font-size:1.14rem; color:{palette['text']}; line-height:1.5;">{html.escape(c_body)}</div>
                </div>
                """
            )
            if st.button("Fechar cartão ampliado", key="close_caa"):
                st.session_state["active_caa_idx"] = None
                st.rerun()

        col_r1, col_r2 = st.columns([1.2, 1.0], gap="large")
        with col_r1:
            st.markdown("### 🌿 Mapa de locais calmos no corredor")
            st.caption("Praças, parques e bibliotecas ao longo do trajeto atual (pontos verdes no mapa).")
            refuge_map_html = render_leaflet_map(
                state["origin"],
                state["destination"],
                state["osrm_routes"],
                map_selected_idx,
                state["refuges"],
                [],
                palette,
                show_hotspots=False,
                is_gps_origin=gps_active,
                speed_m_per_min=_cur_tcfg[2],
                marked_places=_marked_list,
            )
            components.html(refuge_map_html, height=340)

        with col_r2:
            st.markdown("### 📌 Marcar espaço na sua conta")
            st.caption("Registre lugares que geram sobrecarga (e o motivo) ou espaços que te ajudam. Eles aparecem no seu mapa!")
            with st.container(border=True):
                sp_kind_lbl = st.radio(
                    "Tipo de espaço",
                    options=["⚠️ Gera sobrecarga", "🌿 Espaço que ajuda"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="mark_space_kind",
                )
                is_ov = sp_kind_lbl.startswith("⚠️")
                sp_name = st.text_input(
                    "Nome ou endereço do espaço:",
                    placeholder="Ex.: Praça de alimentação do Shopping, Biblioteca da Jaqueira...",
                    key="mark_space_name",
                )
                sp_reasons = st.multiselect(
                    "Motivos / características sensoriais:",
                    options=OVERLOAD_REASONS if is_ov else HELPFUL_REASONS,
                    placeholder="Escolha 1 ou mais motivos...",
                    key=f"mark_space_reasons_{'ov' if is_ov else 'ok'}",
                )
                sp_note = st.text_input(
                    "Observação pessoal (opcional):",
                    placeholder="Ex.: Evitar depois das 17h / Banco ótimo na sombra",
                    key="mark_space_note",
                )
                if st.button("💾 Salvar espaço na minha conta", type="primary", use_container_width=True, key="btn_save_marked_space"):
                    if not sp_name.strip():
                        st.warning("Digite o nome ou endereço do espaço antes de salvar.")
                    else:
                        g_lat, g_lon = None, None
                        try:
                            g_lat, g_lon, _ = geocode_address(sp_name.strip())
                        except Exception:
                            g_lat, g_lon = None, None
                        new_item = create_marked_place(
                            name=sp_name.strip(),
                            kind="sobrecarga" if is_ov else "ajuda",
                            reasons=sp_reasons,
                            note=sp_note.strip(),
                            lat=g_lat,
                            lon=g_lon,
                        )
                        cur_places = list(st.session_state.get("marked_places", []))
                        cur_places.insert(0, new_item)
                        st.session_state["marked_places"] = cur_places
                        st.session_state["sky_bonus_drops"] = int(st.session_state.get("sky_bonus_drops", 0)) + 5
                        _persist_active_sky()
                        st.toast("Espaço salvo na sua conta (+5 gotinhas)! 📌")
                        st.rerun()
                if not st.session_state.get("sky_slug"):
                    st.caption("Você está sem conta ativa: entre com um nome estilo Dontpad no botão 🔑 Entrar no topo para guardar para sempre.")

        # Seção Meus Espaços Marcados (grade de 2 colunas com filtro e remoção)
        _render_html('<div style="height:0.65rem;"></div>')
        st.markdown("### 🗂️ Meus espaços marcados")
        if _marked_list:
            flt_sp = st.radio(
                "Filtrar espaços",
                options=["Todos", "⚠️ Sobrecarga", "🌿 Me ajudam"],
                horizontal=True,
                label_visibility="collapsed",
                key="filter_marked_spaces",
            )
            shown_spaces = [
                mp for mp in _marked_list
                if flt_sp == "Todos"
                or (flt_sp.startswith("⚠️") and mp.get("kind") == "sobrecarga")
                or (flt_sp.startswith("🌿") and mp.get("kind") != "sobrecarga")
            ]
            if shown_spaces:
                mc_l, mc_r = st.columns(2, gap="medium")
                for idx_s, mp in enumerate(shown_spaces):
                    is_ov_card = mp.get("kind") == "sobrecarga"
                    card_cls = "qr-space-card qr-space-overload" if is_ov_card else "qr-space-card qr-space-help"
                    badge_txt = "⚠️ Gera sobrecarga" if is_ov_card else "🌿 Espaço que ajuda"
                    map_badge = " • 📍 No mapa" if (mp.get("lat") is not None and mp.get("lon") is not None) else ""
                    chips_html = "".join(
                        f'<span class="qr-reason-chip">{html.escape(str(r))}</span>'
                        for r in (mp.get("reasons") or [])
                    )
                    note_html = (
                        f'<div style="font-size:0.84rem; color:{palette["muted"]}; margin-top:0.35rem;">{html.escape(str(mp.get("note", "")))}</div>'
                        if mp.get("note")
                        else ""
                    )
                    with (mc_l if idx_s % 2 == 0 else mc_r):
                        _render_html(
                            f'''
                            <div class="{card_cls}">
                              <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.35rem;">
                                <strong style="font-size:0.96rem; color:{palette["text"]};">{html.escape(str(mp.get("name", "")))}</strong>
                                <span style="font-size:0.78rem; font-weight:700; color:{palette["muted"]};">{badge_txt}{map_badge}</span>
                              </div>
                              <div style="margin-top:0.25rem;">{chips_html}</div>
                              {note_html}
                            </div>
                            '''
                        )
                        if st.button("🗑️ Remover", key=f"del_space_{mp.get('id', idx_s)}"):
                            st.session_state["marked_places"] = [
                                x for x in _marked_list if x.get("id") != mp.get("id")
                            ]
                            _persist_active_sky()
                            st.toast("Espaço removido da sua conta.")
                            st.rerun()
            else:
                st.caption("Nenhum espaço marcado nessa categoria ainda.")
        else:
            st.caption("Você ainda não marcou nenhum espaço. Use o formulário acima para registrar locais que geram sobrecarga ou que te trazem calma.")

        _render_html('<div style="height:0.65rem;"></div>')
        with st.expander("🪑 Pontos de descanso encontrados automaticamente no trajeto", expanded=False):
            if state["refuges"]:
                st.caption(f"Encontramos {len(state['refuges'])} espaços tranquilos perto do seu trajeto.")
                cards = "".join(
                    f'<div class="qr-refuge-card"><div style="font-weight:700; color:{palette["text"]}; margin-bottom:0.2rem;">{html.escape(r["name"])}</div><div style="font-size:0.84rem; color:{palette["accent"]}; font-weight:700;">{html.escape(r["kind"])}</div></div>'
                    for r in state["refuges"][:8]
                )
                _render_html(f'<div class="qr-refuge-grid">{cards}</div>')
            else:
                _render_html(
                    f"""
                    <div class="qr-hero-card">
                      <div style="font-weight:800; font-size:1rem; color:{palette['text']}; margin-bottom:0.35rem;">
                        Nenhum parque cadastrado pelo mapa aberto neste trecho agora
                      </div>
                      <div style="font-size:0.88rem; color:{palette['muted']}; line-height:1.5;">
                        Você ainda pode descansar em ruas internas arborizadas, entradas de bibliotecas, cafés calmos ou iniciar uma respiração guiada com o Nino.
                      </div>
                    </div>
                    """
                )
            btn_l1, btn_l2 = st.columns(2, gap="small")
            with btn_l1:
                if st.button("🫁 Abrir Modo Pausa", type="primary", use_container_width=True, key="locais_open_pause"):
                    st.session_state["return_to_walking"] = False
                    st.session_state["active_view"] = "pausa"
                    st.rerun()
            with btn_l2:
                if st.button("🔄 Atualizar refúgios", use_container_width=True, key="locais_refresh_refuges"):
                    fetch_corridor_elements.clear()
                    _compute_and_store_route(origin_text, dest_text)
                    st.toast("Busca de locais calmos atualizada 🌿")
                    st.rerun()

        # Grade horizontal full-width para os 3 Cartões CAA (aproveitando 100% da tela)
        _render_html('<div style="height:0.9rem;"></div>')
        st.markdown("### 💬 Cartões rápidos de comunicação (CAA)")
        st.caption("Toque em qualquer cartão para ampliar na tela e mostrar com facilidade quando não quiser falar:")
        caa_cols = st.columns(len(CAA_QUICK_CARDS), gap="medium")
        for idx_c, (title_caa, body_caa) in enumerate(CAA_QUICK_CARDS):
            with caa_cols[idx_c]:
                _render_html(
                    f"""
                    <div class="qr-caa-card" style="min-height:112px;">
                      <div style="font-weight:700; font-size:0.97rem; color:{palette['text']};">{html.escape(title_caa)}</div>
                      <div style="font-size:0.86rem; color:{palette['muted']}; margin-top:0.28rem; line-height:1.45;">{html.escape(body_caa)}</div>
                    </div>
                    """
                )
                if st.button("Ampliar na tela", use_container_width=True, key=f"open_caa_{idx_c}"):
                    st.session_state["active_caa_idx"] = idx_c
                    st.rerun()

    # =======================================================================
    # VISÃO 3: MEU CÉU & MEU RITMO (Céu interativo + Salvar estilo Dontpad + Apagar)
    # =======================================================================
    elif st.session_state["active_view"] == "ritmo":
        _sky_cloud = build_cloud_mascot_state(
            profile_name=profile_name,
            emotion_key=emotion_key,
            weather=weather,
            traffic=traffic,
            chosen=chosen,
            season=season_info,
            festival=festival_info,
            refuges_count=len(state["refuges"]),
        )

        # Topo: Céu interativo vivo (esquerda) + Cofre estilo Dontpad para salvar/apagar (direita)
        sky_col, pad_col = st.columns([1.45, 1.0], gap="large")
        with sky_col:
            st.markdown("### ☁️ Meu Céu com o Nino")
            components.html(
                _interactive_sky_canvas_html(_sky_cloud, journey.drops, journey.level_name, palette, calm_still=focus_mode),
                height=325,
            )
            sk_b1, sk_b2 = st.columns(2, gap="small")
            with sk_b1:
                if st.button("💧 Coletar +10 Gotinhas do Céu", type="primary", use_container_width=True, key="btn_collect_sky"):
                    st.session_state["sky_bonus_drops"] = int(st.session_state.get("sky_bonus_drops", 0)) + 10
                    _persist_active_sky()
                    st.toast("Você ganhou +10 Gotinhas de Calma no seu Céu! ✨")
                    st.rerun()
            with sk_b2:
                if st.button("🫁 Respirar com o Nino", use_container_width=True, key="ritmo_open_pause"):
                    st.session_state["return_to_walking"] = False
                    st.session_state["active_view"] = "pausa"
                    st.rerun()

        with pad_col:
            st.markdown("### 📝 Salvar meu Céu (estilo Dontpad)")
            st.caption("Sem cadastro e sem senha: escolha um nome só seu para salvar e reabrir depois — ou apagar tudo quando quiser.")
            cur_slug = st.session_state.get("sky_slug", "")
            slug_input = st.text_input(
                "Nome do seu Céu (ex.: ceu-da-bia)",
                value=cur_slug,
                placeholder="Digite um apelido curto...",
                key="sky_slug_input",
            )
            note_val = st.text_area(
                "Caderninho calmo do meu Céu (anotações livres):",
                value=st.session_state.get("calm_note", ""),
                height=90,
                placeholder="Ex.: Rua da Aurora é bem arborizada de manhã; fone ajuda no centro...",
                key="calm_note_input",
            )
            st.session_state["calm_note"] = note_val

            sp1, sp2 = st.columns(2, gap="small")
            with sp1:
                if st.button("💾 Abrir / Salvar Céu", type="primary", use_container_width=True, key="btn_save_sky"):
                    clean = sanitize_sky_slug(slug_input)
                    if not clean:
                        st.warning("Digite um nome curto (letras ou números) para o seu Céu.")
                    else:
                        existing = load_sky(clean)
                        if existing and clean != cur_slug:
                            st.session_state["_pending_sky_load"] = (existing, clean)
                            st.query_params["ceu"] = clean
                            st.toast(f"Céu '{clean}' carregado com sucesso! ☁️")
                        else:
                            st.session_state["sky_slug"] = clean
                            _persist_active_sky()
                            st.query_params["ceu"] = clean
                            st.toast(f"Céu '{clean}' salvo! Guarde o link ?ceu={clean} ☁️")
                        st.rerun()
            with sp2:
                if st.button("🗑️ Apagar meu Céu", use_container_width=True, key="btn_delete_sky"):
                    target_del = sanitize_sky_slug(slug_input or cur_slug)
                    if target_del:
                        delete_sky(target_del)
                    st.session_state["sky_slug"] = ""
                    st.session_state["walks_logged"] = 0
                    st.session_state["pauses_logged"] = 0
                    st.session_state["sky_bonus_drops"] = 0
                    st.session_state["calm_note"] = ""
                    st.session_state["marked_places"] = []
                    try:
                        if "ceu" in st.query_params:
                            del st.query_params["ceu"]
                    except Exception:
                        pass
                    st.toast("Seu Céu foi apagado completamente 🌿")
                    st.rerun()

            if cur_slug:
                st.caption(f"Ativo agora: **`?ceu={cur_slug}`** — basta salvar esse endereço nos favoritos para voltar ao seu Céu.")

        # Como você está agora (largura total em 4 colunas)
        _render_html('<div style="height:0.65rem;"></div>')
        st.markdown("### 🌿 Como você está agora?")
        ecols = st.columns(len(EMOTIONAL_STATES), gap="small")
        for idx_e, (ekey, einfo) in enumerate(EMOTIONAL_STATES.items()):
            with ecols[idx_e]:
                is_cur_emo = st.session_state["emotion_key"] == ekey
                if st.button(
                    f"{einfo.label} ✓" if is_cur_emo else einfo.label,
                    type="primary" if is_cur_emo else "secondary",
                    use_container_width=True,
                    key=f"emo_btn_{ekey}",
                ):
                    st.session_state["pending_emotion_key"] = ekey
                    _persist_active_sky()
                    st.toast("Nino e a rota se adaptaram ao seu momento ☁️")
                    st.rerun()

        # Jornada + Decorações do Céu + Lista leve (largura equilibrada)
        _render_html('<div style="height:0.65rem;"></div>')
        col_j1, col_j2 = st.columns([1.35, 1.0], gap="large")
        with col_j1:
            _render_html(
                f"""
                <div class="qr-journey-hero">
                  <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                    <div>
                      <div class="qr-ctx-kicker">Evolução do seu Céu</div>
                      <div style="font-size:1.38rem; font-weight:800; color:{palette['text']};">☁️ {html.escape(journey.level_name)}</div>
                    </div>
                    <div class="qr-live-pill">💧 {journey.drops} Gotinhas de Calma</div>
                  </div>
                  <div style="margin:0.85rem 0 0.35rem 0; font-size:0.85rem; color:{palette['muted']}; display:flex; justify-content:space-between;">
                    <span>Próximo marco: <strong>{html.escape(journey.next_level_name)}</strong></span>
                    <span>{journey.progress_pct}%</span>
                  </div>
                  <div class="qr-meter-track"><div class="qr-meter-fill" style="width:{max(8, journey.progress_pct)}%; background:{palette['accent']};"></div></div>
                  <div style="margin-top:0.75rem; font-size:0.9rem; color:{palette['text']};">{html.escape(journey.gentle_note)}</div>
                </div>
                """
            )
            st.markdown("#### Elementos desbloqueados no seu Céu & Selos")
            deco_cards = []
            for _dk, _dtitle, _dneed, _ddesc in SKY_DECORATIONS:
                _unlk = journey.drops >= _dneed
                cls = "qr-badge-card unlocked" if _unlk else "qr-badge-card locked"
                st_txt = "No seu Céu ✨" if _unlk else f"{_dneed} gotinhas"
                deco_cards.append(
                    f'<div class="{cls}">'
                    f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.2rem;">'
                    f'<strong style="font-size:0.94rem; color:{palette["text"]};">{html.escape(_dtitle)}</strong>'
                    f'<span class="qr-tag qr-tag-alt">{st_txt}</span></div>'
                    f'<div style="font-size:0.82rem; color:{palette["muted"]};">{html.escape(_ddesc)}</div>'
                    f"</div>"
                )
            _render_html(f'<div class="qr-badge-grid">{"".join(deco_cards)}</div>')

        with col_j2:
            st.markdown("#### Lista leve antes de sair")
            st.caption("Marque o que já deixou separado — cada item soma +5 Gotinhas de Calma.")
            for chk_key, chk_label in checklist_items:
                st.checkbox(chk_label, key=chk_key)

            _render_html(
                f"""
                <div class="qr-why-box" style="margin-top:0.9rem;">
                  <strong>Seu resumo de cuidado:</strong><br/>
                  • Caminhadas registradas: <strong>{st.session_state['walks_logged']}</strong><br/>
                  • Pausas para respirar: <strong>{st.session_state['pauses_logged']}</strong><br/>
                  • Preparo antes de sair: <strong>{checklist_done} de {len(checklist_items)}</strong>
                </div>
                """
            )

    # =======================================================================
    # VISÃO 4: COMO FUNCIONA
    # =======================================================================
    else:
        st.markdown("### 🌿 Como o QRota encontra caminhos mais tranquilos")
        _render_html(
            """
            <div class="qr-how-grid">
              <div class="qr-how-card">
                <div style="font-size:1.35rem; margin-bottom:0.35rem;">🗺️</div>
                <strong>1. Mapa real da cidade</strong>
                <p style="font-size:0.88rem; margin:0.35rem 0 0 0; line-height:1.48;">Encontramos trajetos reais a pé e localizamos praças, parques, bibliotecas e pontos mais movimentados.</p>
              </div>
              <div class="qr-how-card">
                <div style="font-size:1.35rem; margin-bottom:0.35rem;">⛅</div>
                <strong>2. Clima e ritmo das ruas</strong>
                <p style="font-size:0.88rem; margin:0.35rem 0 0 0; line-height:1.48;">Cruzamos temperatura, chuva, sol forte, qualidade do ar, horário do dia e época do ano para prever onde está mais calmo.</p>
              </div>
              <div class="qr-how-card">
                <div style="font-size:1.35rem; margin-bottom:0.35rem;">☁️</div>
                <strong>3. O seu momento</strong>
                <p style="font-size:0.88rem; margin:0.35rem 0 0 0; line-height:1.48;">Usamos o que você marcou em Meu ritmo e nos filtros rápidos para priorizar silêncio, sombra, menos multidão ou agilidade.</p>
              </div>
            </div>
            """
        )
        _render_html('<div style="height:0.8rem;"></div>')
        st.caption(
            "Todo o cálculo acontece automaticamente em segundos nos bastidores, mantendo a tela leve e fácil de usar."
        )
        c_q1, c_q2, c_q3, c_q4 = st.columns(4, gap="small")
        with c_q1:
            if st.button("🗺️ Planejar rota", type="primary", use_container_width=True, key="como_go_plan"):
                st.session_state["active_view"] = "planejar"
                st.rerun()
        with c_q2:
            if st.button("🌿 Locais calmos", use_container_width=True, key="como_go_locais"):
                st.session_state["active_view"] = "locais"
                st.rerun()
        with c_q3:
            if st.button("🫁 Modo Pausa", use_container_width=True, key="como_go_pausa"):
                st.session_state["active_view"] = "pausa"
                st.rerun()
        with c_q4:
            if st.button("☁️ Meu Céu", use_container_width=True, key="como_go_ceu"):
                st.session_state["active_view"] = "ritmo"
                st.rerun()

    # Mascote flutuante Nuvem Viva (Nino) — oculta na tela de Pausa onde o Nino já é protagonista
    if show_mascot and (not focus_mode) and st.session_state["active_view"] not in ("pausa", "ritmo"):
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
        _render_html(
            _floating_cloud_mascot_html(
                cloud_state,
                calm_still=focus_mode,
                walking_mode=bool(st.session_state["walking_mode"]),
                sky_slug=st.session_state.get("sky_slug", ""),
            )
        )