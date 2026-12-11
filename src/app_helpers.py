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
from src.open_apis_br import (
    HolidayContext,
    fetch_brazil_holiday_context,
    fetch_ibge_state_summary,
    geocode_brazil_cep,
    geocode_open_meteo,
    parse_brazil_cep,
)
from src.sensory_ml import (
    AIRouteInsight,
    MLRoutePrediction,
    SensoryMLPredictor,
    SensoryZoneCluster,
    adapt_user_weights,
    build_ai_route_insight,
    cluster_sensory_zones,
)
from src.city_presets import (
    CHECKIN_CROWD_OPTIONS,
    CHECKIN_LIGHT_OPTIONS,
    CHECKIN_NOISE_OPTIONS,
    CHECKIN_TEMP_OPTIONS,
    CHECKIN_TRANSIT_CROWD_OPTIONS,
    detect_nearest_city,
    get_all_live_checkins,
    get_city_suggestions,
    list_supported_cities,
    record_sensory_checkin,
)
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
        "bg": "#F7F6F2",
        "bg_grad": "none",
        "sidebar_bg": "#EEF3F0",
        "surface": "#FFFFFF",
        "surface_soft": "#F1F5F3",
        "travel_bg": "#E5EFEA",
        "border": "#DDE6E1",
        "text": "#172622",
        "muted": "#566862",
        "accent": "#0F766E",
        "on_accent": "#FFFFFF",
        "accent_2": "#148F84",
        "eucalyptus": "#78B29A",
        "accent_soft": "#E6F4F1",
        "lavender_soft": "#EFEAF8",
        "lavender_text": "#4C3F6B",
        "warn": "#D97706",
        "warn_soft": "#FEF3E2",
        "good": "#0F766E",
        "good_soft": "#E6F4F1",
        "shadow": "0 10px 28px rgba(15, 42, 36, 0.07)",
        "shadow_sm": "0 2px 10px rgba(15, 42, 36, 0.04)",
        "map_tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
        "map_ref_tiles": "",
        "map_attribution": "&copy; Esri &copy; OpenStreetMap",
        "map_filter": "saturate(0.84) brightness(1.01) contrast(0.97)",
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
        "on_accent": "#FFFFFF",
        "accent_2": "#7486B0",
        "accent_soft": "#E8EDF8",
        "warn": "#A86443",
        "warn_soft": "#FAF0EA",
        "good": "#3A7A68",
        "good_soft": "#E7F3EF",
        "shadow": "0 12px 32px rgba(35, 37, 56, 0.06)",
        "shadow_sm": "0 4px 14px rgba(35, 37, 56, 0.04)",
        "map_tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        "map_ref_tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
        "map_attribution": "&copy; Esri &copy; OpenStreetMap",
        "map_filter": "saturate(0.94) contrast(0.98)",
        "route_main": "#5A6B94",
        "route_alt": "#C18367",
        "is_dark": False,
    },
    "Noturno Aconchegante": {
        "bg": "#0D1B1A",
        "bg_grad": "radial-gradient(circle at 12% 0%, #122826 0%, #0D1B1A 55%, #0B1716 100%)",
        "sidebar_bg": "#102120",
        "surface": "#132625",
        "surface_soft": "#1A3230",
        "border": "#23403E",
        "text": "#ECF5F3",
        "muted": "#94B0AC",
        "accent": "#2DD4BF",
        "on_accent": "#06201E",
        "accent_2": "#14B8A6",
        "accent_soft": "#133633",
        "lavender_soft": "#241E36",
        "lavender_text": "#D6CCF0",
        "warn": "#E58A17",
        "warn_soft": "#332410",
        "good": "#34D399",
        "good_soft": "#123429",
        "shadow": "0 14px 36px rgba(0, 0, 0, 0.38)",
        "shadow_sm": "0 4px 14px rgba(0, 0, 0, 0.24)",
        "map_tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        "map_ref_tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
        "map_attribution": "&copy; Esri &copy; OpenStreetMap",
        "map_filter": "none",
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
        "on_accent": "#FFFFFF",
        "accent_2": "#0B5D56",
        "accent_soft": "#D9F2EE",
        "warn": "#9A3412",
        "warn_soft": "#FFEDD5",
        "good": "#14532D",
        "good_soft": "#DCFCE7",
        "shadow": "none",
        "shadow_sm": "none",
        "map_tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "map_ref_tiles": "",
        "map_attribution": "&copy; OpenStreetMap",
        "map_filter": "contrast(1.14) saturate(0.88)",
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

    # 0. BrasilAPI CEP v2 (API nacional aberta e gratuita para CEPs brasileiros)
    cep_direct, cep_addr = geocode_brazil_cep(query)
    if cep_direct is not None:
        return cep_direct
    if cep_addr:
        query = cep_addr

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

    # 2.5. Open-Meteo Geocoding API (fallback internacional sem chave)
    om_res = geocode_open_meteo(query)
    if om_res is not None:
        return om_res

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
        f'node["tourism"="museum"]({bbox});'
        f'node["amenity"="bus_station"]({bbox});'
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
        "museum": "Museu / espaço cultural",
    }

    for el in data.get("elements", []):
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue
        tags = el.get("tags", {})
        hw = tags.get("highway")
        if hw in ("traffic_signals", "bus_stop") or tags.get("amenity") == "bus_station":
            h_kind = (
                "Terminal / estação de ônibus"
                if tags.get("amenity") == "bus_station"
                else ("Semáforo / cruzamento" if hw == "traffic_signals" else "Parada de ônibus")
            )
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


@st.cache_data(ttl=3600)
def cached_holiday_context() -> HolidayContext:
    return fetch_brazil_holiday_context()




__all__ = [
    "Any",
    "CAA_QUICK_CARDS",
    "CHECKIN_CROWD_OPTIONS",
    "CHECKIN_LIGHT_OPTIONS",
    "CHECKIN_NOISE_OPTIONS",
    "CHECKIN_TEMP_OPTIONS",
    "CHECKIN_TRANSIT_CROWD_OPTIONS",
    "CandidateRoute",
    "CloudMascotState",
    "Dict",
    "EMOTIONAL_STATES",
    "FESTIVALS",
    "HELPFUL_REASONS",
    "List",
    "OVERLOAD_REASONS",
    "Optional",
    "PRESET_TRIPS",
    "RealtimeWeather",
    "RouteEvaluation",
    "RouteStepCue",
    "SEASONS",
    "SENSORY_PROFILES",
    "SKY_DECORATIONS",
    "SensoryWeights",
    "THEMES",
    "TRANSPORT_MODES",
    "TrafficContext",
    "Tuple",
    "USER_AGENT",
    "UrbanSegment",
    "_COORD_RE",
    "_KNOWN_PLACES_FALLBACK",
    "_build_google_maps_url",
    "_combine_active_filters",
    "_comfort_ring_svg",
    "_comparison_bars_html",
    "_floating_cloud_mascot_html",
    "_gps_locator_component_html",
    "_http_get_json",
    "_interactive_pause_studio_html",
    "_interactive_sky_canvas_html",
    "_meter_html",
    "_norm_place_key",
    "_qrota_logo_svg",
    "_rc",
    "_render_html",
    "_sa",
    "_timeline_strip_html",
    "annotations",
    "build_app_css",
    "build_cloud_mascot_state",
    "build_pre_walk_checklist",
    "cached_realtime_weather",
    "comfort_badge_pt",
    "components",
    "compute_calm_journey",
    "create_marked_place",
    "delete_sky",
    "detect_nearest_city",
    "evaluate_osrm_route",
    "explain_recommendation",
    "fetch_corridor_elements",
    "fetch_osrm_routes",
    "fetch_realtime_weather",
    "format_duration_pt",
    "format_km_pt",
    "geocode_address",
    "get_all_live_checkins",
    "get_city_suggestions",
    "glare_label_pt",
    "html",
    "importlib",
    "infer_traffic_context",
    "json",
    "list_supported_cities",
    "load_sky",
    "noise_label_pt",
    "optimize_calm_route",
    "os",
    "parse_lat_lon",
    "re",
    "record_sensory_checkin",
    "render_cloud_mascot_svg",
    "render_leaflet_map",
    "resolve_atmosphere",
    "reverse_geocode_coords",
    "sanitize_sky_slug",
    "save_sky",
    "sky_exists",
    "st",
    "traffic_label_pt",
    "urllib",
    "HolidayContext",
    "fetch_brazil_holiday_context",
    "fetch_ibge_state_summary",
    "geocode_brazil_cep",
    "geocode_open_meteo",
    "parse_brazil_cep",
    "cached_holiday_context",
    "AIRouteInsight",
    "MLRoutePrediction",
    "SensoryMLPredictor",
    "SensoryZoneCluster",
    "adapt_user_weights",
    "build_ai_route_insight",
    "cluster_sensory_zones",
]
